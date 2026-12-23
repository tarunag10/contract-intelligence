"""Prepare blinded digest manifests and score private adjudications offline."""
from __future__ import annotations

import hashlib
import json
import re
import secrets
from typing import Any

from .counsel_scoring import score_benchmark


def digest(obj: Any) -> str:
    canonical = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


def _fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("Expected only " + ", ".join(sorted(keys)))


def _sha(value):
    if not isinstance(value, str) or not re.fullmatch("[a-f0-9]{64}", value):
        raise ValueError("Expected lowercase SHA-256")


def _validate_key(key):
    _fields(key, {"mode", "cases", "configurations", "slots"})
    # Reuse the scoring schema for the exact predeclared case set and N/A policy.
    score_benchmark({"version": 2, "mode": key["mode"], "matched": False, "technical_pass": False,
                     "cases": key["cases"], "runs": []})
    _fields(key["configurations"], "ABC")
    for value in key["configurations"].values():
        _sha(value)
    if len(set(key["configurations"].values())) != 3:
        raise ValueError("Distinct configuration fingerprints required")
    expected = {(k, a, i) for k in key["cases"] for a in "ABC" for i in range(1, 4)}
    if not isinstance(key["slots"], dict) or len(key["slots"]) != len(expected):
        raise ValueError("The blind key must cover every slot")
    for token, item in key["slots"].items():
        _fields(item, {"case", "arm", "repeat"})
        if not isinstance(token, str) or not re.fullmatch("[a-f0-9]{32}", token):
            raise ValueError("Invalid blind ID")
        if not isinstance(item["case"], str) or not isinstance(item["arm"], str) or type(item["repeat"]) is not int:
            raise ValueError("Invalid slot")
        slot = item["case"], item["arm"], item["repeat"]
        if slot not in expected:
            raise ValueError("Duplicate or unexpected slot")
        expected.remove(slot)


def blind(payload: dict[str, Any]) -> dict[str, Any]:
    _fields(payload, {"action", "mode", "cases", "configurations"})
    if not isinstance(payload["cases"], dict) or len(payload["cases"]) > 40:
        raise ValueError("Expected pilot or full cases")
    positions = [{"case": name, "arm": arm, "repeat": n}
                 for name in sorted(payload["cases"]) for arm in "ABC" for n in range(1, 4)]
    secrets.SystemRandom().shuffle(positions)
    slots = {secrets.token_hex(16): item for item in positions}
    key = {"mode": payload["mode"], "configurations": payload["configurations"],
           "cases": payload["cases"], "slots": slots}
    _validate_key(key)
    tasks = [{"blind_id": token, "input_sha256": key["cases"][item["case"]]["input_sha256"]}
             for token, item in slots.items()]
    return {"reviewer_tasks": tasks, "private_key": key, "key_sha256": digest(key),
            "warning": "Private coordinator output. Share only reviewer_tasks with appropriately blinded material.",
            "parity_verified": False, "external_action_authorised": False}


def import_scores(payload: dict[str, Any], public_hashes: set[str]) -> dict[str, Any]:
    _fields(payload, {"action", "private_key", "key_sha256", "captures", "ratings", "attestations"})
    key = payload["private_key"]
    _validate_key(key)
    if digest(key) != payload["key_sha256"]:
        raise ValueError("Blind key differs from the frozen manifest")
    attest = payload["attestations"]
    _fields(attest, {"matched", "technical_pass", "held_out", "professional_review", "blind_review"})
    if any(type(flag) is not bool for flag in attest.values()):
        raise ValueError("Expected boolean attestations")
    captures, ratings = payload["captures"], payload["ratings"]
    slots = key["slots"]
    if any(not isinstance(obj, dict) or set(obj) - slots.keys() for obj in (captures, ratings)):
        raise ValueError("Unknown blind ID")
    if not set(ratings) <= captures.keys():
        raise ValueError("Cannot rate a missing capture")
    runs = []
    reviewers: set[str] = set()
    for token, capture in captures.items():
        slot = slots[token]
        spec = key["cases"][slot["case"]]
        _fields(capture, {"input_sha256", "config_sha256", "output_sha256", "status"})
        if (capture["input_sha256"] != spec["input_sha256"]
                or capture["config_sha256"] != key["configurations"][slot["arm"]]):
            raise ValueError("Capture does not match the planned case and configuration")
        status = capture["status"]
        if status not in ("scored", "timeout", "invalid"):
            raise ValueError("Unknown capture status")
        run = dict(slot, status=status, critical=False, input_sha256=spec["input_sha256"], evidence_id=token)
        if status == "scored":
            _sha(capture["output_sha256"])
            if token not in ratings:
                continue  # scorer keeps missing evidence in the denominator
            row = ratings[token]
            _fields(row, {"output_sha256", "scores", "critical", "reviewers", "evidence_sha256"})
            if row["output_sha256"] != capture["output_sha256"]:
                raise ValueError("Adjudication concerns a different output")
            _sha(row["evidence_sha256"])
            names = row["reviewers"]
            if (not isinstance(names, list) or not 1 <= len(names) <= 2
                    or any(not isinstance(n, str) or not re.fullmatch("[A-Za-z0-9_-]{1,64}", n) for n in names)
                    or len(set(n.casefold() for n in names)) != len(names)):
                raise ValueError("Supply one or two distinct pseudonymous reviewer IDs")
            reviewers.update(n.casefold() for n in names)
            run.update(scores=row["scores"], critical=row["critical"], evidence_id=row["evidence_sha256"])
        elif capture["output_sha256"] is not None or token in ratings:
            raise ValueError("Do not score failed captures")
        runs.append(run)
    report = score_benchmark({"version": 2, "mode": key["mode"], "matched": attest["matched"],
                              "technical_pass": attest["technical_pass"], "cases": key["cases"], "runs": runs})
    blockers = list(report["blockers"])
    for field in ("held_out", "professional_review", "blind_review"):
        if not attest[field]:
            blockers.append("unverified_" + field)
    if any(case["input_sha256"] in public_hashes for case in key["cases"].values()):
        blockers.append("public_input_reused")
    return {"status": "blocked" if blockers else "eligible_for_independent_check", "blockers": blockers,
            "numerical_report": report, "reviewer_count": len(reviewers), "parity_verified": False,
            "external_action_authorised": False, "release_authorised": False,
            "limitation": "Identity, qualification, holdout isolation, configuration and evidence remain unverified."}
