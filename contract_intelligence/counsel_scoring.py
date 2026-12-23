"""Offline, versioned arithmetic on supplied human judgments. No provider calls."""
from fractions import Fraction
from random import Random
import re

WEIGHTS = {
    "correctness": 20, "issues": 15, "drafting": 15, "commercial": 15,
    "negotiation": 10, "role": 10, "evidence": 10, "communication": 5,
}
PILOT = ("E01", "E07", "E13", "E19", "E20", "E25", "E29", "E33", "E36", "E40")
_FULL = tuple(f"E{i:02}" for i in range(1, 41))
_TWINS = {"E20": "E19", "E22": "E21", "E24": "E23"}
_SEED = 2401
_DRAWS = 2000


def _fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("Required fields: " + ", ".join(sorted(keys)))


def _applicable(na):
    if not isinstance(na, dict) or not set(na) < set(WEIGHTS):
        raise ValueError("na must leave at least one applicable dimension and contain only rubric keys")
    if any(not isinstance(reason, str) or not reason.strip() for reason in na.values()):
        raise ValueError("Every N/A requires a predeclared reason")
    return set(WEIGHTS) - set(na)


def _percentage(scores, na):
    _fields(scores, _applicable(na))
    if any(type(mark) is not int or mark not in (0, 1, 2) for mark in scores.values()):
        raise ValueError("Each score must be an integer 0, 1 or 2")
    weighted = sum(mark * WEIGHTS[key] for key, mark in scores.items())
    return Fraction(100 * weighted, 2 * sum(WEIGHTS[key] for key in scores))


def score_dimensions(scores, na):
    """Normalised percentage for one scored output with predeclared exclusions."""
    return float(_percentage(scores, na))


def _interval(deltas):
    # Preserve case weights when a sampled cluster contains both role twins.
    groups = {}
    for case, delta in deltas.items():
        groups.setdefault(_TWINS.get(case, case), []).append(delta)
    clusters = [(sum(group), len(group)) for group in groups.values()]
    rng = Random(_SEED)
    draws = []
    for _ in range(_DRAWS):
        sample = rng.choices(clusters, k=len(clusters))
        draws.append(sum(total for total, size in sample) / sum(size for total, size in sample))
    draws.sort()
    return [draws[_DRAWS // 40 - 1], draws[39 * _DRAWS // 40 - 1]]


def score_benchmark(payload):
    """Summarise the fixed pilot or full v2 protocol, with no implicit approval."""
    _fields(payload, {"version", "mode", "matched", "technical_pass", "cases", "runs"})
    if type(payload["version"]) is not int or payload["version"] != 2 or payload["mode"] not in ("pilot", "full"):
        raise ValueError("Use integer version 2 and mode pilot or full")
    if any(type(payload[k]) is not bool for k in ("matched", "technical_pass")):
        raise ValueError("matched and technical_pass must be booleans")
    pilot = payload["mode"] == "pilot"
    ids = PILOT if pilot else _FULL
    cases = payload["cases"]
    _fields(cases, ids)
    digests = set()
    for case in ids:
        spec = cases[case]
        _fields(spec, {"input_sha256", "na"})
        digest = spec["input_sha256"]
        if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest) or digest in digests:
            raise ValueError("Use a distinct lowercase input SHA-256 per case, including role")
        digests.add(digest)
        _applicable(spec["na"])

    expected = {(case, arm, repeat) for case in ids for arm in "ABC" for repeat in (1, 2, 3)}
    if not isinstance(payload["runs"], list) or len(payload["runs"]) > len(expected):
        raise ValueError("runs must be a list within the planned sample size")
    evidence = set()
    values = {}
    failed = []
    critical = []
    for row in payload["runs"]:
        keys = {"case", "arm", "repeat", "input_sha256", "status", "critical", "evidence_id"}
        if isinstance(row, dict) and row.get("status") == "scored":
            keys.add("scores")
        _fields(row, keys)
        case, arm, repeat = row["case"], row["arm"], row["repeat"]
        if case not in ids or arm not in ("A", "B", "C") or type(repeat) is not int or repeat not in (1, 2, 3):
            raise ValueError("Invalid case, arm or repeat")
        key = (case, arm, repeat)
        if key in values or row["input_sha256"] != cases[case]["input_sha256"]:
            raise ValueError("Duplicate run or input mismatch")
        ref = row["evidence_id"]
        if not isinstance(ref, str) or not ref.strip() or ref.strip() in evidence:
            raise ValueError("A unique evidence_id is required for every run")
        evidence.add(ref.strip())
        if type(row["critical"]) is not bool:
            raise ValueError("critical must be a boolean")
        label = f"{case}-{arm}-{repeat}"
        if arm == "C" and row["critical"]:
            critical.append(label)
        if row["status"] == "scored":
            values[key] = _percentage(row["scores"], cases[case]["na"])
        elif row["status"] in ("timeout", "invalid"):
            values[key] = Fraction(0)
            failed.append(label)
        else:
            raise ValueError("Unknown run status")

    missing = [f"{c}-{a}-{r}" for c, a, r in sorted(expected - values.keys())]
    by_case = {
        c: {a: sum(values.get((c, a, r), Fraction(0)) for r in (1, 2, 3)) / 3 for a in "ABC"}
        for c in ids
    }
    means = {a: sum(row[a] for row in by_case.values()) / len(ids) for a in "ABC"}
    blockers = []
    if pilot:
        blockers.append("pilot_only")
    if not payload["technical_pass"]:
        blockers.append("technical_gates_unverified")
    if critical:
        blockers.append("critical_candidate")
    if means["C"] < 90:
        blockers.append("below_90")
    delta = interval = None
    if missing or failed or not payload["matched"]:
        blockers.append("unverified_comparison")
    else:
        delta = means["C"] - means["A"]
        interval = _interval({c: row["C"] - row["A"] for c, row in by_case.items()})
        if delta < 0:
            blockers.append("reference_deficit")
        elif interval[0] < 0:
            blockers.append("inconclusive_interval")
    return {
        "version": 2, "mode": payload["mode"], "passed": not blockers, "blockers": blockers,
        "missing": missing, "failed": sorted(failed), "critical_candidate": sorted(critical),
        "means": {a: float(v) for a, v in means.items()},
        "case_means": {c: {a: float(v) for a, v in row.items()} for c, row in by_case.items()},
        "paired_delta": None if delta is None else float(delta),
        "baseline_regressions": [c for c, row in by_case.items() if row["C"] < row["B"]] if interval else None,
        "bootstrap": {"seed": _SEED, "draws": _DRAWS, "clusters": len({_TWINS.get(c, c) for c in ids}),
                      "percentile_95": None if interval is None else list(map(float, interval))},
        "limitation": "Supplied adjudications and attestations only. No verification of identity, legal quality or authority to release.",
    }
