"""Version-bound plain-text inventory and reverse dependency checks."""
from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict, deque
from graphlib import CycleError, TopologicalSorter
from typing import Any

from .cross_references import DRAFT_FLAGS, _NAMED_REF_RE, _NUM_REF_RE

_HEADING = re.compile(
    r"^[ \t]*(?:(?:(?:clause|section|paragraph)[ \t]+)?(\d+(?:\.\d+)*)(?:[.):])?(?=[ \t]|\r?$)"
    r"|((?:schedule|annex|appendix)[ \t]+(?:[0-9]+[A-Za-z]?|[IVXLC]+))(?=[ \t]*(?:[-–—:.]|\r?$)))",
    re.I | re.M,
)
_REFERENCE = re.compile(f"(?:{_NUM_REF_RE.pattern})|(?:{_NAMED_REF_RE.pattern})", re.I)
# Stop before punctuation, but never silently truncate an ID such as MSA-2 or MSA/other.
_QUALIFIER = re.compile(r"[A-Za-z0-9._-]{1,64}(?<!\.)(?=\.?(?:\s|[,;:!?)\]]|$))")
_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")


def _of_end(text: str, pos: int) -> int | None:
    r"""Return the end of an `` of [the] `` qualifier at ``pos``, or None.

    Equivalent to ``\s+of\b(?:\s+the\b)?\s*`` anchored at ``pos`` but hand-written so
    long runs of whitespace are scanned once instead of backtracking (ReDoS-safe).
    """
    n = len(text)
    i = pos
    while i < n and text[i].isspace():
        i += 1
    if i == pos or text[i:i + 2].lower() != "of":
        return None
    if i + 2 < n and (text[i + 2].isalnum() or text[i + 2] == "_"):
        return None
    j = i + 2
    k = j
    while k < n and text[k].isspace():
        k += 1
    if k > j and text[k:k + 3].lower() == "the" and (
            k + 3 >= n or not (text[k + 3].isalnum() or text[k + 3] == "_")):
        k += 3
        while k < n and text[k].isspace():
            k += 1
    return k


def _list(value: Any, name: str, limit: int, allow_empty: bool = False) -> list[str]:
    if (not isinstance(value, list) or len(value) > limit or (not allow_empty and not value)
            or any(not isinstance(x, str) or not x.strip() or len(x) > 128 for x in value)
            or len(set(value)) != len(value)):
        raise ValueError(f"Invalid or duplicate {name}")
    return value


def _units(doc: dict[str, str]) -> list[dict[str, Any]]:
    text = doc["text"]
    starts = [(m.start(), " ".join((m[1] or m[2]).lower().split()), m.end())
              for m in _HEADING.finditer(text)
              if not (m[1] and m[0].lstrip()[0].isalpha() and _of_end(text, m.end()) is not None)]
    if not starts or starts[0][0]:
        starts.insert(0, (0, "preamble", 0))
    result = []
    attachment = None
    for i, (start, label, body_start) in enumerate(starts):
        end = starts[i+1][0] if i+1 < len(starts) else len(text)
        kind = "clause" if label[0].isdigit() else label.split()[0]
        prefix = doc["id"]
        if kind in {"schedule", "annex", "appendix"}:
            attachment = prefix + ":" + label
        elif kind == "clause" and attachment:
            prefix = attachment
        result.append({"id": prefix + ":" + label, "label": label, "kind": kind, "attachment": attachment,
                       "document_id": doc["id"], "version": doc["version"], "sha256": doc["sha256"],
                       "start": start, "end": end, "body_start": body_start})
    return result


def clause_impact(payload: Any) -> dict[str, Any]:
    """Return review candidates only. Never select between competing versions."""
    if not isinstance(payload, dict) or set(payload) != {"expected", "documents", "changed", "terms"}:
        raise ValueError("Supply expected, documents, changed and terms")
    expected = _list(payload["expected"], "expected IDs", 64)
    changed = _list(payload["changed"], "changed units", 128)
    terms = _list(payload["terms"], "terms", 64, allow_empty=True)
    docs = payload["documents"]
    if not all(_ID.fullmatch(x) for x in expected) or not isinstance(docs, list) or len(docs) > 64:
        raise ValueError("Invalid document inventory")
    sources: dict[str, str] = {}
    units: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []
    for doc in docs:
        if (not isinstance(doc, dict) or set(doc) != {"id", "version", "text", "sha256"}
                or not all(isinstance(v, str) for v in doc.values())
                or doc["id"] not in expected or doc["id"] in sources
                or not _ID.fullmatch(doc["version"]) or not re.fullmatch("[0-9a-f]{64}", doc["sha256"])):
            raise ValueError("Expected one version and digest per declared document")
        name, text = doc["id"], doc["text"]
        sources[name] = text
        if sum(map(len, sources.values())) > 2_000_000:
            raise ValueError("Text limit exceeded")
        if not text.strip() or hashlib.sha256(text.encode()).hexdigest() != doc["sha256"]:
            findings.append({"code": "hash_mismatch" if text.strip() else "unreadable", "document_id": name})
            continue
        found = _units(doc)
        if len(units) + len(found) > 10000:
            raise ValueError("Unit limit exceeded")
        if all(u["kind"] == "preamble" for u in found):
            findings.append({"code": "no_headings", "document_id": name})
        units.extend(found)
    for name in sorted(set(expected) - sources.keys()):
        findings.append({"code": "missing_document", "document_id": name})

    counts = Counter(u["id"] for u in units)
    for key, count in counts.items():
        if count != 1:
            findings.append({"code": "duplicate_unit", "unit": key})
    # A unique-looking child under duplicated headings is still ambiguous.
    for unit in units:
        if unit["kind"] == "clause" and unit["attachment"] and counts[unit["attachment"]] > 1:
            counts[unit["id"]] = 0
    names: dict[str, list[str]] = defaultdict(list)
    definitions: dict[tuple[str, str], list[str]] = defaultdict(list)
    patterns = {t: (re.compile(r'["“]' + re.escape(t) + r'["”]\s+(?:means|shall mean)\b'),
                    re.compile(r'(?<!\w)' + re.escape(t) + r'(?!\w)')) for t in terms}

    def body(unit: dict[str, Any]) -> str:
        return sources[unit["document_id"]][unit["body_start"]:unit["end"]]

    definition_count = 0
    for unit in units:
        if unit["kind"] in {"schedule", "annex", "appendix"}:
            names[unit["label"]].append(unit["id"])
        content = body(unit)
        for term, (definition, _) in patterns.items():
            for _match in definition.finditer(content):
                definition_count += 1
                if definition_count > 20000:
                    raise ValueError("Definition limit exceeded")
                definitions[unit["document_id"], term].append(unit["id"])
    for (name, term), ids in definitions.items():
        if len(ids) > 1:
            findings.append({"code": "ambiguous_term", "document_id": name, "term": term, "units": ids})

    edges: list[dict[str, Any]] = []
    reverse: dict[str, set[str]] = defaultdict(set)
    graph: TopologicalSorter[str] = TopologicalSorter()

    def link(source: str, targets: list[str], kind: str, token: str, offset: int) -> None:
        if len(edges) + len(findings) >= 20000:
            raise ValueError("Dependency limit exceeded")
        context = {"source": source, "token": token, "offset": offset}
        if len(targets) != 1 or counts[targets[0]] != 1:
            code = ("undefined_term" if kind == "uses_term" else "broken_reference") if not targets else "ambiguous_reference"
            findings.append(dict(context, code=code))
            return
        target = targets[0]
        edges.append(dict(context, target=target, kind=kind))
        reverse[target].add(source)
        graph.add(source, target)

    for unit in units:
        key, name = unit["id"], unit["document_id"]
        if counts[key] != 1:
            continue
        content = body(unit)
        start = unit["body_start"]
        for term, (definition, usage) in patterns.items():
            declared = {m.start()+1 for m in definition.finditer(content)}
            for match in usage.finditer(content):
                if match.start() not in declared:
                    link(key, definitions[name, term], "uses_term", term, start + match.start())
        # A qualified reference is one token. Consume its suffix exactly once.
        consumed = 0
        for match in _REFERENCE.finditer(content):
            if match.start() < consumed:
                continue
            number = _NUM_REF_RE.match(content, match.start())
            named = None if number else _NAMED_REF_RE.match(content, match.start())
            end = match.end()
            qualifier = _of_end(content, end)
            if number and qualifier is not None:
                named = _NAMED_REF_RE.match(content, qualifier)
                if named:
                    end = named.end()
                    qualifier = _of_end(content, end)
            document = None
            if qualifier is not None:
                identifier = _QUALIFIER.match(content, qualifier)
                # An explicit but invalid qualifier must never fall back to local scope.
                document = identifier[0] if identifier else ""
                end = identifier.end() if identifier else qualifier
            consumed = end
            if named:
                label = f"{named[1]} {named[2]}".lower()
                if document is None:
                    parents = names[label]
                else:
                    parent = document + ":" + label
                    parents = [parent] if parent in counts else []
                if number and len(parents) == 1:
                    target = parents[0] + ":" + number[1]
                    targets = [target] if target in counts else []
                else:
                    targets = parents
            elif number:
                prefix = document if document is not None else unit["attachment"] or name
                target = prefix + ":" + number[1]
                targets = [target] if target in counts else []
            else:
                raise AssertionError("Unrecognised reference pattern")
            link(key, targets, "references", content[match.start():end], start + match.start())
    try:
        graph.prepare()
    except CycleError as exc:
        findings.append({"code": "cycle", "path": exc.args[1]})

    for key in changed:
        if counts[key] != 1:
            findings.append({"code": "unknown_change", "unit": key})
    pending = deque(k for k in changed if counts[k] == 1)
    seen = set(pending)
    impacted = []
    while pending:
        for source in sorted(reverse[pending.popleft()]):
            if source not in seen:
                seen.add(source)
                pending.append(source)
                impacted.append(source)
    return {"status": "review_required" if findings else "ok", "findings": findings,
            "units": units, "edges": edges, "changed": changed, "impacted": impacted,
            "review_complete": False, **DRAFT_FLAGS,
            "note": "Selected text references only. Check unrecognised provisions and legal effects manually."}
