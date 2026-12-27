"""Deterministic golden evaluation for the offline Python core.

Cases are fictional JSON fixtures. Each case calls one bounded offline tool and
checks either an expected subset of the result or an expected error message.
No model, network call or lawyer review is involved; a pass is a regression
check on the deterministic contract only.
"""
from __future__ import annotations

import inspect
import json
import sys
from pathlib import Path
from typing import Any, Callable

from .calculations import interest, liability_cap
from .deadlines import add_days, limitation
from .validation import load_json_file_strict, validate_request

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CASES = ROOT / "evaluations" / "deterministic_cases.json"
NOTE = (
    "Deterministic offline evaluation only. It checks bounded arithmetic, date and review "
    "scaffolds; it is not legal advice, model benchmarking or lawyer review."
)


def _review(request: Any) -> dict[str, Any]:
    from .cli import _deterministic_review

    errors = validate_request(request)
    if errors:
        raise ValueError("; ".join(errors))
    return _deterministic_review(request)


TOOLS: dict[str, Callable[..., dict[str, Any]]] = {
    "liability_cap": liability_cap,
    "interest": interest,
    "add_days": add_days,
    "limitation": limitation,
    "review": _review,
}


def load_cases(path: str | Path | None = None) -> dict[str, Any]:
    target = Path(path) if path is not None else DEFAULT_CASES
    suite = load_json_file_strict(target)
    validate_suite(suite)
    return suite


def validate_suite(suite: Any) -> None:
    if not isinstance(suite, dict):
        raise ValueError("suite must be a JSON object")
    for key in ("suite_id", "version"):
        if not isinstance(suite.get(key), str) or not suite[key].strip():
            raise ValueError(f"suite.{key} must be a non-empty string")
    cases = suite.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("suite.cases must be a non-empty list")
    seen: set[str] = set()
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("each case must be a JSON object")
        case_id = case.get("case_id")
        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError("case.case_id must be a non-empty string")
        if case_id in seen:
            raise ValueError(f"duplicate case_id: {case_id}")
        seen.add(case_id)
        tool = case.get("tool")
        if tool not in TOOLS:
            raise ValueError(f"{case_id}: unknown tool {tool!r}; expected one of {', '.join(sorted(TOOLS))}")
        if not isinstance(case.get("description"), str) or not case["description"].strip():
            raise ValueError(f"{case_id}: description must be a non-empty string")
        arguments = case.get("arguments")
        if not isinstance(arguments, dict):
            raise ValueError(f"{case_id}: arguments must be a JSON object")
        _check_arguments(case_id, tool, arguments)
        has_expect = "expect" in case
        has_error = "expect_error" in case
        if has_expect == has_error:
            raise ValueError(f"{case_id}: supply exactly one of expect or expect_error")
        if has_expect and not isinstance(case["expect"], dict):
            raise ValueError(f"{case_id}: expect must be a JSON object")
        if has_error and (not isinstance(case["expect_error"], str) or not case["expect_error"].strip()):
            raise ValueError(f"{case_id}: expect_error must be a non-empty string")
        if "expect_findings" in case and not isinstance(case["expect_findings"], list):
            raise ValueError(f"{case_id}: expect_findings must be a list")


def _check_arguments(case_id: str, tool: str, arguments: dict[str, Any]) -> None:
    if tool == "review":
        if set(arguments) != {"request"}:
            raise ValueError(f"{case_id}: review arguments must contain only request")
        return
    signature = inspect.signature(TOOLS[tool])
    required = {
        name
        for name, parameter in signature.parameters.items()
        if parameter.default is inspect.Parameter.empty
    }
    allowed = set(signature.parameters)
    missing = sorted(required - set(arguments))
    unknown = sorted(set(arguments) - allowed)
    if missing:
        raise ValueError(f"{case_id}: missing arguments: {', '.join(missing)}")
    if unknown:
        raise ValueError(f"{case_id}: unknown arguments: {', '.join(unknown)}")
    if "calendar" in arguments and not isinstance(arguments["calendar"], dict):
        raise ValueError(f"{case_id}: calendar must be a JSON object")


def _subset(expected: Any, actual: Any, path: str = "$") -> list[str]:
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return [f"{path}: expected an object, got {type(actual).__name__}"]
        problems: list[str] = []
        for key, value in expected.items():
            if key not in actual:
                problems.append(f"{path}.{key}: missing")
            else:
                problems.extend(_subset(value, actual[key], f"{path}.{key}"))
        return problems
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(expected) != len(actual):
            return [f"{path}: expected {expected!r}, got {actual!r}"]
        problems = []
        for index, (left, right) in enumerate(zip(expected, actual, strict=True)):
            problems.extend(_subset(left, right, f"{path}[{index}]"))
        return problems
    return [] if expected == actual else [f"{path}: expected {expected!r}, got {actual!r}"]


def _run_case(case: dict[str, Any]) -> list[str]:
    tool = case["tool"]
    try:
        result = TOOLS[tool](**case["arguments"])
    except ValueError as exc:
        if "expect_error" in case:
            return [] if case["expect_error"] in str(exc) else [
                f"expected error containing {case['expect_error']!r}, got {str(exc)!r}"
            ]
        return [f"unexpected ValueError: {exc}"]
    if "expect_error" in case:
        return [f"expected ValueError containing {case['expect_error']!r}, got a result"]
    problems = _subset(case["expect"], result)
    for expected_finding in case.get("expect_findings", []):
        findings = result.get("findings", []) if isinstance(result, dict) else []
        if not any(not _subset(expected_finding, finding) for finding in findings if isinstance(finding, dict)):
            problems.append(f"finding not found: {json.dumps(expected_finding, sort_keys=True)}")
    return problems


def run_cases(suite: dict[str, Any]) -> dict[str, Any]:
    """Run every case and return a deterministic pass/fail summary."""
    validate_suite(suite)
    failures: list[dict[str, Any]] = []
    for case in suite["cases"]:
        problems = _run_case(case)
        if problems:
            failures.append({"case_id": case["case_id"], "problems": problems})
    passed = len(suite["cases"]) - len(failures)
    return {
        "status": "passed" if not failures else "failed",
        "suite_id": suite["suite_id"],
        "version": suite["version"],
        "case_count": len(suite["cases"]),
        "passed": passed,
        "failed": len(failures),
        "failures": failures,
        "note": NOTE,
    }


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args in (["-h"], ["--help"]) or len(args) > 1:
        print("usage: python -m contract_intelligence.deterministic_eval [CASES.json]")
        return 0 if args in (["-h"], ["--help"]) else 2
    try:
        suite = load_cases(args[0] if args else None)
        report = run_cases(suite)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
