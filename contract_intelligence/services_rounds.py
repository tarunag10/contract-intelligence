"""Reconcile the synthetic M01 negotiation against a separately supplied decision history."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
from typing import Any

from .negotiation import negotiate_cap
from .readiness import BLOCKED, DRAFT
from .round_decisions import resolve_decisions
from .round_diff import compare_rounds
from .services_workflow import EXPECTED, FLAGS, assemble_review, _impact

EXCLUSIVE = ("2.2 Credits reduce damages for the same loss before applying clause 8.1 of MSA. "
             "Service credits are the sole and exclusive remedy for any failure to meet the availability target.")


def _snapshot(request: Any, versions: Any) -> str:
    data = json.dumps(["M01-rounds-1", request, versions], sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode()).hexdigest()


def _line(docs: dict[str, str], unit: str) -> str:
    name, number = unit.split(":")
    matches = [s for s in docs.get(name, "").splitlines() if s.startswith(number + " ")]
    return matches[0] if len(matches) == 1 else ""


def _risks(v1: dict[str, str], v2: dict[str, str], candidate: dict[str, str],
           supplier_clause: str) -> dict[str, str]:
    """Recognise the exact exercise variants only. Unfamiliar wording needs manual review."""
    cap = _line(candidate, "MSA:8.1")
    remedy = _line(candidate, "SLA:2.2")
    risks = {}
    if cap in (_line(v1, "MSA:8.1"), supplier_clause):
        risks["floor_removed"] = "The customer’s express minimum has gone. Reassess exposure during implementation."
    elif cap != _line(v2, "MSA:8.1"):
        risks["unrecognised_cap"] = "Review the new liability wording manually before consolidation."
    if cap == supplier_clause:
        risks["measurement_date"] = ("MSA 8.1 uses the first event across all claims. Reconcile that date with "
                                     "the first related event under MSA 8.2 before using the counter.")
    if remedy == EXCLUSIVE:
        risks["exclusive_remedy"] = ("An exclusive credit remedy may cut across the right to terminate for "
                                     "persistent failure in SLA 3.1 and the breach route in MSA 6.1. "
                                     "Check the order of precedence in MSA 1.4. Ask to preserve termination "
                                     "expressly and credit any payment against the same loss only.")
    elif remedy != _line(v1, "SLA:2.2"):
        risks["unrecognised_remedy"] = "Review unfamiliar credit wording against the termination provisions."
    return risks


def review_rounds(request: Any, counter: Any, history: Any) -> dict[str, Any]:
    exercise = assemble_review(request)
    if request["scenario"]["role"] != "customer":
        raise ValueError("Use the customer request for round two")
    if (not isinstance(counter, dict) or set(counter) - set(EXPECTED)
            or any(not isinstance(v, str) or len(v) > 50000 or "\x00" in v for v in counter.values())):
        raise ValueError("Supply a mapping of M01 document IDs to bounded text")
    v1 = exercise["drafts"]
    v2 = dict(v1, MSA=exercise["proposal"])
    versions = {"v1": v1, "v2": v2, "v3": counter}
    snapshot = _snapshot(request, versions)
    diff = compare_rounds(v1, v2, counter)
    gate = resolve_decisions(diff["changes"], history, snapshot)
    blockers = [*diff["blockers"], *gate["blockers"]]
    if exercise["findings"]:
        blockers.append("baseline_reference_check_failed")
    supplier = negotiate_cap(dict(request["scenario"], role="supplier"))["wording"]
    risks = _risks(v1, v2, counter, supplier)
    if not diff["changes"]:
        blockers.append("no_reviewable_changes")
    if not blockers:
        # Always reconstruct from the trusted original. Never copy the whole counter into v4.
        draft = v1.copy()
        for change in diff["changes"]:
            unit = change["unit"]
            selected = gate["selections"].get(unit)
            if unit not in {"MSA:8.1", "SLA:2.2"} or selected not in versions:
                blockers.append("unsupported_selection")
                break
            name = unit.split(":")[0]
            original = _line(v1, unit)
            replacement = _line(versions[selected], unit)
            if not original or not replacement or draft[name].count(original) != 1:
                blockers.append("unresolved_anchor")
                break
            draft[name] = draft[name].replace(original, replacement, 1)
        # A deliberate return to v1 may drop the floor. The choice is recorded, never inferred.
        residual = _risks(v1, v2, draft, supplier)
        blockers.extend(code for code in residual if code != "floor_removed")
        if _impact(draft, "v4")["findings"]:
            blockers.append("consolidated_reference_check_failed")
        if not blockers:
            versions["v4"] = draft
    return {"status": BLOCKED if blockers else DRAFT, "snapshot_sha256": snapshot,
            "versions": versions, "diff": diff, "risks": risks, "history": history,
            "decision_check": gate, "blockers": blockers, **FLAGS}


def export_rounds(request: Any, counter: Any, history: Any, root: Path, *, word: bool = False) -> dict[str, Any]:
    from .round_desk import render_rounds
    report = review_rounds(request, counter, history)
    root.mkdir(mode=0o700, exist_ok=False)
    files: list[str] = []

    def write(path: Path, text: str) -> None:
        with path.open("xb") as f:
            f.write(text.encode())
        os.chmod(path, 0o600)

    try:
        internal = root / "internal"
        internal.mkdir(mode=0o700)
        if word and not report["diff"]["blockers"]:
            from .round_word import export_round_word
            files = export_round_word(root, report["versions"])
        report["word_files"] = files
        write(internal / "review.json", json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n")
        write(internal / "review.html", render_rounds(report))
        if "v4" in report["versions"]:
            drafts = root / "v4"
            drafts.mkdir(mode=0o700)
            for name in EXPECTED:
                write(drafts / (name + ".txt"), report["versions"]["v4"][name])
    except BaseException:
        shutil.rmtree(root, ignore_errors=True)
        raise
    return {"status": report["status"], "snapshot_sha256": report["snapshot_sha256"],
            "blockers": report["blockers"], "counter_risks": list(report["risks"]),
            "desk": str(internal / "review.html"), "word_exported": bool(files),
            "consolidated": "v4" in report["versions"], **FLAGS}
