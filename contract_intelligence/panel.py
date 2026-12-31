"""Validate paired blind assessments and reconcile disagreements privately."""
from __future__ import annotations

from typing import Any
from .counsel_blind import digest, import_scores, _fields, _validate_key, _sha
from .counsel_scoring import score_dimensions


def panel(payload: dict[str, Any], public: set[str]) -> dict[str, Any]:
    _fields(payload, {"action", "private_key", "key_sha256", "captures", "attestations",
                      "reviews", "adjudications", "metrics"})
    key = payload["private_key"]
    _validate_key(key)
    if payload["key_sha256"] != digest(key):
        raise ValueError("Frozen manifest mismatch")
    slots = key["slots"]
    captures = payload["captures"]
    for field in ("captures", "reviews", "adjudications", "metrics"):
        if not isinstance(payload[field], dict) or payload[field].keys() - slots.keys():
            raise ValueError("Unexpected panel record")
    if set(payload["metrics"]) != set(captures):
        raise ValueError("Record latency and cost for every attempted capture")
    if (payload["reviews"].keys() - captures.keys() or payload["adjudications"].keys() - payload["reviews"].keys()):
        raise ValueError("Orphan panel records")
    totals = {arm: {"attempts": 0, "elapsed_ms": 0, "cost_microunits": 0} for arm in "ABC"}
    disputed = []
    pending = []
    ratings = {}
    gaps = []
    proofs: set[str] = set()
    for token, capture in captures.items():
        slot = slots[token]
        metric = payload["metrics"][token]
        _fields(metric, {"elapsed_ms", "cost_microunits"})
        counter = totals[slot["arm"]]
        counter["attempts"] += 1
        for name, value in metric.items():
            if type(value) is not int or not 0 <= value <= 10**15:
                raise ValueError("Metrics must be non-negative integers")
            counter[name] += value
        _fields(capture, {"input_sha256", "config_sha256", "output_sha256", "status"})
        if capture["status"] != "scored":
            if token in payload["reviews"]:
                raise ValueError("Failed capture cannot have reviews")
            continue
        pair = payload["reviews"].get(token, [])
        decision = payload["adjudications"].get(token)
        if not isinstance(pair, list) or len(pair) != 2:
            if token in payload["reviews"]:
                raise ValueError("Provide exactly two separate assessments per reviewed output")
            pending.append(token)
            continue
        identities: set[str] = set()
        grades = []
        if token in payload["adjudications"] and decision is None:
            raise ValueError("Empty adjudication")
        for row in pair + ([decision] if decision is not None else []):
            _fields(row, {"reviewer", "output_sha256", "scores", "critical", "evidence_sha256"})
            name = row["reviewer"]
            if (not isinstance(name, str) or not name.isascii() or not name.isalnum() or len(name) > 64
                    or name.casefold() in identities or type(row["critical"]) is not bool):
                raise ValueError("Use distinct pseudonymous reviewers and boolean critical flags")
            identities.add(name.casefold())
            _sha(row["evidence_sha256"])
            if row["output_sha256"] != capture["output_sha256"] or row["evidence_sha256"] in proofs:
                raise ValueError("Output or evidence mismatch")
            proofs.add(row["evidence_sha256"])
            grades.append(score_dimensions(row["scores"], key["cases"][slot["case"]]["na"]))
        gaps.append(abs(grades[0] - grades[1]))
        if any(pair[0][k] != pair[1][k] for k in ("scores", "critical")):
            disputed.append(token)
            if decision is None:
                pending.append(token)
                continue
        elif decision is not None:
            raise ValueError("Unexpected override of agreement")
        chosen = decision or pair[0]
        ratings[token] = dict(output_sha256=chosen["output_sha256"], scores=chosen["scores"],
                              critical=chosen["critical"], reviewers=[r["reviewer"] for r in pair],
                              evidence_sha256=digest([token, pair, decision]))
    report = import_scores(dict(action="import", private_key=key, key_sha256=payload["key_sha256"],
                                captures=captures, ratings=ratings, attestations=payload["attestations"]), public)
    if pending:
        report["blockers"].append("pending_independent_review")
        report["status"] = "blocked"
    report.update(disputed=sorted(disputed), pending=sorted(pending), resources=totals,
                  mean_absolute_score_gap=sum(gaps)/len(gaps) if gaps else None)
    return report
