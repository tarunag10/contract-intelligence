"""Offline structural reconciliation for a single fictional studio transaction."""
from __future__ import annotations

from hashlib import sha256
import json
from typing import Any

from .readiness import BLOCKED, DRAFT
from .role_library import LIBRARY
from .services_workflow import FLAGS
from .studio_forms import FORMS
from .template_compiler import _parts, _TOKEN, studio

# Synthetic completeness policy. Review links in the clause library are advisory.
_REQUIRED = {"DAT-01": ("DAT-10",), "DAT-07": ("DAT-10",), "TEC-01": ("TEC-07", "TEC-08")}
_ANCHORS = {"COM-01", "TEC-01", "TEC-02"}
_SHARED = ("customer", "supplier", "start", "end", "price", "scope", "software", "hours",
           "data", "region", "law", "forum", "format", "target")
_EXAMPLE = ("COM-01", "COM-20", "DAT-01", "DAT-10", "LIF-12")


def _example() -> dict[str, Any]:
    forms = {item["id"]: item for item in studio({"action": "catalogue"})["forms"]}
    documents = []
    for key in _EXAMPLE:
        answers = forms[key]["example"]
        if "parent" in answers:
            answers["parent"] = _EXAMPLE[0]
        documents.append({"form_id": key, "answers": answers, "variants": {}})
    return {"action": "review", "precedence": list(_EXAMPLE), "documents": documents}


def _inputs(payload):
    keys = {"action", "precedence", "documents"}
    if not isinstance(payload, dict) or set(payload) != keys or payload["action"] != "review":
        raise ValueError("Supply action review, precedence and documents")
    order = payload["precedence"]
    docs = payload["documents"]
    if (not isinstance(order, list) or not 2 <= len(order) <= len(FORMS)
            or any(not isinstance(k, str) or k not in FORMS for k in order) or len(set(order)) != len(order)):
        raise ValueError("List at least two distinct registered form IDs in descending precedence")
    if not isinstance(docs, list) or not 1 <= len(docs) <= len(FORMS):
        raise ValueError("Supply a bounded list of studio documents")
    indexed = {}
    for doc in docs:
        if not isinstance(doc, dict) or set(doc) not in ({"form_id", "answers"}, {"form_id", "answers", "variants"}):
            raise ValueError("Supply form_id, answers and optional variants for each document")
        key = doc["form_id"]
        if not isinstance(key, str) or key not in FORMS or key in indexed:
            raise ValueError("Duplicate or unknown form ID")
        indexed[key] = doc
    return order, indexed


def _digest(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def review(payload: dict[str, Any]) -> dict[str, Any]:
    """Compile each form independently and compare source-bound observations."""
    if payload == {"action": "example"}:
        return _example()
    order, docs = _inputs(payload)
    root = order[0]
    findings = []
    coverage = []
    sources = {}
    terms: dict[str, list] = {}
    positions: dict[str, list] = {}
    required = {key: deps for key, deps in _REQUIRED.items() if key in docs}
    expected = list(dict.fromkeys([*order, *(dep for deps in required.values() for dep in deps)]))
    sequence = [*expected, *sorted(set(docs) - set(expected))]

    def issue(code, message, decision, evidence, severity="blocker"):
        refs = []
        for row in evidence:
            if severity == "blocker" or row["state"] == "checked":
                row["state"] = severity
            refs.append({k: row[k] for k in ("form_id", "number", "quote", "sha256")})
        findings.append({"code": code, "severity": severity, "message": message,
                         "decision": decision, "evidence": refs})

    if root not in _ANCHORS:
        issue("unsupported_root", "Expected a services or software agreement first.",
              "Identify the governing COM-01, TEC-01 or TEC-02 agreement.", [])
    for key in sequence:
        if key not in docs:
            coverage.append({"form_id": key, "number": None, "state": "missing", "quote": None, "sha256": None})
            issue("missing_document", f"{key} is absent.", "Supply the expected document for comparison.", [])
            continue
        source = studio(dict(action="render", **docs[key]))
        sources[key] = source
        answers = docs[key]["answers"]
        lines = source["text"].split("\n\n")[1:]
        items = {item["number"]: item for item in source["clauses"]}
        skeleton = _parts(FORMS[key])
        rows = []
        for number, line in enumerate(lines, 1):
            if not line.startswith(f"{number}. "):
                raise ValueError("Unexpected studio numbering")
            row = {"form_id": key, "number": number, "quote": line[:500], "sha256": source["sha256"],
                   "state": "checked", "clause_id": None, "variant": None}
            if number in items:
                item = items[number]
                row.update(clause_id=item["id"], variant=item["variant"])
                positions.setdefault(item["id"], []).append(row)
            else:
                for field in _TOKEN.findall(skeleton[number - 1]):
                    value = answers.get(field)
                    if value is None or value == "":
                        continue
                    normal = value.strip() if isinstance(value, str) else value
                    terms.setdefault(field, []).append((normal, row))
                    if field == "parent" and normal != root:
                        issue("parent_mismatch", f"{key} does not reference {root} as parent.",
                              "Confirm the correct parent and reassemble the schedule.", [row])
            rows.append(row)
        coverage.extend(rows)
        if key not in order:
            issue("unranked_document", f"{key} is not in the precedence list.",
                  "Confirm inclusion and ranking before consolidation.", rows[:1])
        if key != root and not FORMS[key].schedule:
            issue("multiple_roots", f"{key} is a separate agreement.",
                  "Review separate agreements in their own packs.", rows[:1])
        if key == "LIF-01":
            issue("variation_scope", "A free-text variation may override the base terms.",
                  "Reconcile the affected provisions manually before rebuilding the base.", rows[2:4])
        if source["blockers"]:
            issue("incomplete_form", f"{key}: " + ", ".join(source["blockers"]),
                  "Correct the source answers and rerun.", [r for r in rows if "[" in r["quote"]] or rows[:2])

    for key, deps in sorted(required.items()):
        for dep in deps:
            if dep not in docs:
                issue("required_schedule", f"{key} requires {dep} under this exercise policy.",
                      "Supply and rank the missing schedule.", [r for r in coverage if r["form_id"] == key][:1])
    for field in _SHARED:
        values = terms.get(field, [])
        if not values:
            continue
        reference, origin = values[0]
        for value, here in values[1:]:
            if value != reference:
                issue(field + "_conflict", f"{origin['form_id']} and {here['form_id']} disagree on {field}.",
                      "Reconcile the source values or split distinct transactions. Rank alone cannot resolve the conflict.",
                      [origin, here])
    for delivery, here in terms.get("delivery", []):
        for end, there in terms.get("end", []):
            if there["form_id"] == root and delivery > end:
                issue("delivery_outside_term", f"{here['form_id']} delivery falls after the parent term.",
                      "Align the milestone or expressly extend the term.", [there, here])

    links = []
    for family, occurrences in positions.items():
        first = occurrences[0]
        for other in occurrences[1:]:
            if first["variant"] == other["variant"]:
                issue("duplicate_position", f"{family} repeats in {first['form_id']} and {other['form_id']}.",
                      "Confirm whether repetition is intentional and avoid double counting.", [first, other], "note")
            else:
                issue("position_conflict", f"{family} has different negotiating positions.",
                      "Select compatible wording or expressly document the intended exception.", [first, other])
        for related in LIBRARY[family]["dependencies"]:
            links.append({"clause_id": family, "related": related,
                          "from": [f"{row['form_id']}:{row['number']}" for row in occurrences],
                          "to": [f"{row['form_id']}:{row['number']}" for row in positions.get(related, [])],
                          "state": "located" if related in positions else "check_applicability"})
    # Cross-family issues cannot be found just by comparing duplicate clause IDs.
    for retained in positions.get("PB-RETURN", []):
        if retained["variant"] == "supplier" and "DAT-01" in docs:
            destruction = [row for row in coverage if row["form_id"] == "DAT-01"
                           and "return or erase" in (row["quote"] or "")]
            issue("retention_conflict", "The backup exception may defeat the Customer's end-of-processing choice.",
                  "Agree deletion deadlines, isolation, restoration controls and any compulsory exception.",
                  [*destruction, retained])
    for suspension in positions.get("PB-SUSPEND", []):
        for dispute in positions.get("PB-DISPUTE", []):
            if suspension["variant"] == "supplier" and dispute["variant"] == "customer":
                issue("suspension_conflict", "The continuation promise may conflict with suspension for unpaid balances.",
                      "Distinguish disputed and overdue undisputed amounts in the continuation promise.",
                      [dispute, suspension])
    for payment in positions.get("PB-PAYMENT", []):
        if payment["variant"] == "customer" and "PB-CREDIT" in positions:
            issue("credit_timing", "Completion billing leaves the monthly credit base unclear.",
                  "Set out the monthly fee allocation and final refund procedure.", [payment, positions["PB-CREDIT"][0]])
    if "PB-CREDIT" in positions and "price" not in terms:
        issue("credit_basis", "Service credits have no supplied fee basis.",
              "Identify the fee against which credits are measured.", positions["PB-CREDIT"])
    if "PB-CREDIT" in positions and "price" in terms:
        issue("monthly_fee_check", "The service credit uses a monthly fee while the price clause gives a total.",
              "Verify invoicing periods, partial months and allocation before reliance.",
              [positions["PB-CREDIT"][0], terms["price"][0][1]], "note")

    blockers = [f["code"] + ": " + f["message"] for f in findings if f["severity"] == "blocker"]
    manifest = {"precedence": list(order), "forms": {k: v["sha256"] for k, v in sources.items()}}
    result = {"status": BLOCKED if blockers else DRAFT, "complete": not blockers, "blockers": blockers,
              "findings": findings, "coverage": coverage, "dependencies": links, "manifest": manifest,
              "snapshot_sha256": _digest(json.dumps(manifest, sort_keys=True, separators=(",", ":"))),
              "limitations": "Single-transaction structural comparison. Ranking is supplied, not legally established. "
                             "Review all advisory links and repeated terms. No signed versions or authority verified.",
              **FLAGS}
    if not blockers:
        text = "\n\n".join(sources[key]["text"] for key in order)
        result.update(text=text, sha256=_digest(text))
    return result
