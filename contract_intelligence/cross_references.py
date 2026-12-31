"""Resolve clause, paragraph and schedule cross-references in supplied text.

The resolver works only from supplied document text. It never invents a
citation or opens a source file. Broken, ambiguous and circular references are
reported for human review; they are not legal conclusions.
"""
from __future__ import annotations

import re
from typing import Any

DRAFT_FLAGS = {
    "human_approval_required": True,
    "external_action_authorised": False,
    "draft_only": True,
    "note": "Software check only. Not legal advice and not approval to sign, send, terminate, waive or pay.",
}

_CLAUSE_HEADING_RE = re.compile(r"^\s*(?:clause\s+)?(\d+(?:\.\d+)*)[.):]?\s+(\S.{0,100})?$", re.IGNORECASE)
_NAMED_HEADING_RE = re.compile(
    r"^\s*(?:(schedule|annex|appendix|clause|section|paragraph)\s+([0-9]+[A-Za-z]?|[IVXLC]+|\d+(?:\.\d+)*))\b(.*)$",
    re.IGNORECASE,
)
_NUM_REF_RE = re.compile(
    r"\b(?:clauses?|sections?|paragraphs?)\s+(\d+(?:\.\d+)*)\b",
    re.IGNORECASE,
)
_NAMED_REF_RE = re.compile(
    r"\b(schedule|annex|appendix)\s+([0-9]+[A-Za-z]?|[IVXLC]+)\b",
    re.IGNORECASE,
)
_SELF_CONTAINING_RE = re.compile(
    r"^\s*(?:clause\s+)?(\d+(?:\.\d+)*)",
    re.IGNORECASE,
)


def _documents(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [d for d in payload if isinstance(d, dict)]
    if isinstance(payload, dict) and isinstance(payload.get("documents"), list):
        return [d for d in payload["documents"] if isinstance(d, dict)]
    return []


def _node_id(doc_id: str, kind: str, label: str) -> str:
    return f"{doc_id}:{kind.lower()}:{label.lower()}"


def _kind_for(word: str) -> str:
    lowered = word.lower()
    if lowered.startswith("sched"):
        return "schedule"
    if lowered.startswith("annex"):
        return "annex"
    if lowered.startswith("append"):
        return "appendix"
    return "clause"


def _context(text: str, start: int, end: int) -> str:
    left = max(0, start - 70)
    right = min(len(text), end + 70)
    return text[left:right].replace("\n", " ").strip()


def resolve_references(payload: Any) -> dict[str, Any]:
    """Build a reference graph and find broken, ambiguous and circular references."""
    documents = _documents(payload)
    nodes: list[dict[str, Any]] = []
    definitions: dict[str, list[dict[str, Any]]] = {}
    edges: list[dict[str, Any]] = []
    refs: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []
    unreadable_documents = 0

    for d_index, doc in enumerate(documents):
        doc_id = str(doc.get("document_id", f"doc-{d_index + 1}"))
        text = doc.get("text")
        state = doc.get("state")
        if state in ("missing", "unreadable", "unavailable") or not isinstance(text, str) or not text.strip():
            unreadable_documents += 1
            findings.append(
                {
                    "kind": "unreadable_document",
                    "status": "unverified",
                    "document_id": doc_id,
                    "locator": "document",
                    "reason": "No readable text was supplied; references cannot be resolved.",
                    "context": "",
                }
            )
            continue

        lines = text.splitlines()
        current_node: str | None = None
        line_offsets: list[int] = []
        offset = 0
        for line in lines:
            line_offsets.append(offset)
            offset += len(line) + 1

        for l_index, line in enumerate(lines):
            stripped = line.strip()
            heading_label: str | None = None
            heading_kind: str | None = None
            named = _NAMED_HEADING_RE.match(stripped)
            if named:
                word, label, rest = named.group(1), named.group(2), named.group(3).strip()
                heading_kind = _kind_for(word)
                heading_label = f"{word.lower()} {label}" if heading_kind != "clause" else label
                # A named definition normally has no trailing prose, starts with
                # a separator, or has a title/upper-case heading. Plain sentences
                # such as "Schedule 2 applies to the services." are references,
                # not definitions.
                first_word = rest.split()[0] if rest.split() else ""
                is_heading = bool(stripped) and len(stripped) <= 140 and (
                    not rest
                    or rest[0] in "-–—:.)"
                    or (rest.isupper() and not rest.endswith((".", ";", "!", "?")))
                    or (bool(first_word) and first_word[:1].isupper())
                )
                if not is_heading:
                    heading_label = None
            else:
                clause = _CLAUSE_HEADING_RE.match(stripped)
                if clause and stripped and len(stripped) <= 160:
                    label = clause.group(1)
                    # Avoid treating ordinary numbered sentences such as
                    # "5.2 The Supplier shall..." as headings only if they look
                    # like a numbered clause; this is the intended form.
                    heading_kind = "clause"
                    heading_label = label
            is_heading_line = False
            if heading_label is not None and heading_kind is not None:
                is_heading_line = True
                node_id = _node_id(doc_id, heading_kind, heading_label)
                definition = {
                    "node_id": node_id,
                    "document_id": doc_id,
                    "kind": heading_kind,
                    "label": heading_label,
                    "locator": f"line:{l_index + 1}",
                    "text": stripped[:500],
                }
                nodes.append(definition)
                definitions.setdefault(node_id, []).append(definition)
                current_node = node_id

            # Find references on this line. A heading definition itself does
            # not count as a reference to itself.
            line_start = line_offsets[l_index]
            for match in _NUM_REF_RE.finditer(line):
                label = match.group(1)
                kind = "clause"
                token = match.group(0)
                if is_heading_line and heading_label == label and heading_kind == "clause" and match.start() <= 10:
                    continue
                refs.append(
                    {
                        "document_id": doc_id,
                        "kind": kind,
                        "label": label,
                        "token": token,
                        "locator": f"line:{l_index + 1}",
                        "context": _context(text, line_start + match.start(), line_start + match.end()),
                        "source_node": current_node,
                    }
                )
            for match in _NAMED_REF_RE.finditer(line):
                kind = _kind_for(match.group(1))
                label = f"{match.group(1).lower()} {match.group(2)}"
                token = match.group(0)
                if is_heading_line and heading_label == label and heading_kind == kind and match.start() <= 10:
                    continue
                refs.append(
                    {
                        "document_id": doc_id,
                        "kind": kind,
                        "label": label,
                        "token": token,
                        "locator": f"line:{l_index + 1}",
                        "context": _context(text, line_start + match.start(), line_start + match.end()),
                        "source_node": current_node,
                    }
                )

    # Build target index globally so a reference in an amendment can point to
    # a clause in a main contract in the same bundle.
    target_index: dict[str, list[dict[str, Any]]] = {}
    for node in nodes:
        target_index.setdefault(node["label"].lower(), []).append(node)
        target_index.setdefault(f"{node['kind'].lower()} {node['label'].lower()}", []).append(node)

    # Collapse duplicate definitions of the same node id into an ambiguity.
    for _defined_id, defs in definitions.items():
        if len(defs) > 1:
            findings.append(
                {
                    "kind": "ambiguous_definition",
                    "status": "ambiguous",
                    "document_id": defs[0]["document_id"],
                    "locator": defs[0]["locator"],
                    "reference": defs[0]["label"],
                    "reason": f"The definition {defs[0]['label']} appears {len(defs)} times.",
                    "context": defs[0]["text"],
                }
            )

    resolved: list[dict[str, Any]] = []
    broken: list[dict[str, Any]] = []
    ambiguous: list[dict[str, Any]] = []
    circular: list[dict[str, Any]] = []
    self_refs: list[dict[str, Any]] = []
    graph_adj: dict[str, set[str]] = {}

    for ref in refs:
        key = ref["label"].lower()
        candidates = target_index.get(key, [])
        if not candidates and ref["kind"] != "clause":
            candidates = target_index.get(f"{ref['kind'].lower()} {key}", [])
        if ref["kind"] == "clause":
            candidates = [n for n in candidates if n["kind"] == "clause"]
        # Prefer a definition in the same document.
        same_doc = [n for n in candidates if n["document_id"] == ref["document_id"]]
        if len(same_doc) == 1:
            candidates = same_doc
        elif len(same_doc) > 1:
            candidates = same_doc
        if not candidates:
            item = {**ref, "status": "broken", "reason": "No matching clause or schedule definition was found."}
            broken.append(item)
            findings.append({**item, "kind": "broken_reference", "status": "broken"})
            continue
        if len(candidates) > 1:
            item = {
                **ref,
                "status": "ambiguous",
                "reason": f"{len(candidates)} definitions match this reference.",
                "candidates": [{"node_id": n["node_id"], "document_id": n["document_id"], "locator": n["locator"]} for n in candidates],
            }
            ambiguous.append(item)
            findings.append({**item, "kind": "ambiguous_reference", "status": "ambiguous"})
            continue
        target = candidates[0]
        if ref["source_node"] and target["node_id"] == ref["source_node"]:
            item = {**ref, "status": "self_reference", "reason": "A clause refers to itself.", "target_node": target["node_id"]}
            self_refs.append(item)
            findings.append({**item, "kind": "self_reference", "status": "conflict"})
        else:
            resolved.append({**ref, "status": "resolved", "target_node": target["node_id"], "target_document_id": target["document_id"]})
        if ref["source_node"]:
            graph_adj.setdefault(ref["source_node"], set()).add(target["node_id"])
            edges.append(
                {
                    "source": ref["source_node"],
                    "target": target["node_id"],
                    "target_document_id": target["document_id"],
                    "reference": ref["token"],
                    "document_id": ref["document_id"],
                    "locator": ref["locator"],
                    "context": ref["context"],
                }
            )

    # Detect cycles in the directed reference graph.
    visit_state: dict[str, int] = {}
    stack: list[str] = []

    def visit(node: str) -> None:
        visit_state[node] = 1
        stack.append(node)
        for neighbour in sorted(graph_adj.get(node, set())):
            if visit_state.get(neighbour, 0) == 0:
                visit(neighbour)
            elif visit_state.get(neighbour) == 1:
                start = stack.index(neighbour)
                cycle = stack[start:] + [neighbour]
                circular.append(
                    {
                        "kind": "circular_reference",
                        "status": "conflict",
                        "nodes": cycle,
                        "reason": "Reference cycle: " + " -> ".join(cycle),
                    }
                )
                findings.append(circular[-1])
        stack.pop()
        visit_state[node] = 2

    for node_id in sorted([n["node_id"] for n in nodes]):
        if visit_state.get(node_id, 0) == 0:
            visit(node_id)

    counts = {
        "documents": len(documents),
        "nodes": len(nodes),
        "edges": len(edges),
        "references": len(refs),
        "resolved": len(resolved),
        "broken": len(broken),
        "ambiguous": len(ambiguous),
        "circular": len(circular),
        "self_references": len(self_refs),
        "unreadable_documents": unreadable_documents,
    }
    problems = counts["broken"] + counts["ambiguous"] + counts["circular"] + counts["self_references"] + counts["unreadable_documents"]
    return {
        "status": "ok" if problems == 0 else "review_required",
        "graph": {"nodes": nodes, "edges": edges},
        "resolved": resolved,
        "broken": broken,
        "ambiguous": ambiguous,
        "circular": circular,
        "self_references": self_refs,
        "findings": findings,
        "counts": counts,
        "note": "Resolved from supplied text only. Check clause context before relying on any reference.",
        **DRAFT_FLAGS,
    }
