#!/usr/bin/env python3
"""Python bridge to the narrow ContractReview Lean model.

The bridge validates a formalisation instance, computes an independent Python
oracle for the stated model, and compares the Lean executable's exact stdout
with that oracle. It never selects an executable or arguments from request
data, uses a fixed path, rejects symlinks, runs with shell=False and a 15
second timeout, and never authorises a legal or external action.

This checks agreement between two implementations of a small evidence-label
model only. It does not verify enforceability, legality, authority, evidence
truth, or permission to sign, send, terminate, waive, or pay.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

BRIDGE_DIR = Path(__file__).resolve().parent
ROOT = BRIDGE_DIR.parent
FORMAL_DIR = ROOT / "formal"
SCHEMA_PATH = BRIDGE_DIR / "formalisation-schema.json"
RULE_MAPPING_PATH = BRIDGE_DIR / "rule-mapping.json"
BASELINE_PATH = BRIDGE_DIR / "knowledge-baseline.json"
EXAMPLE_PATH = BRIDGE_DIR / "examples" / "two-clauses.json"

# Fixed executable path. Never derived from request data.
EXECUTABLE_PATH = FORMAL_DIR / ".lake" / "build" / "bin" / "contractreview"
TIMEOUT_SECONDS = 15.0

SCHEMA_VERSION = 1
MAX_CLAUSES = 100
STATUSES = ("confirmed", "missing", "unknown", "contradictory")
GATE_KEYS = (
    "parties_authority",
    "execution_method",
    "governing_law_review",
    "approval_decision",
)
CLAUSE_ID_PATTERN = re.compile(r"^SYN-[A-Za-z0-9][A-Za-z0-9._:-]{0,59}$")
ALLOWED_OUTPUTS = ("conditions_satisfied\n", "blocked\n")

ALWAYS_FLAGS = {
    "human_review_required": True,
    "completion_authorised": False,
    "legal_interpretation_verified": False,
}


class DuplicateKeyError(ValueError):
    """Raised when a JSON object contains a duplicate key."""


def _reject_constant(value: str) -> Any:
    raise ValueError(f"non-finite JSON number not allowed: {value}")


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKeyError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_json_text(text: str) -> Any:
    """Parse JSON, rejecting duplicate keys and non-finite numbers."""
    return json.loads(
        text,
        object_pairs_hook=_no_duplicate_keys,
        parse_constant=_reject_constant,
    )


def load_json_file(path: Path) -> Any:
    return load_json_text(Path(path).read_text(encoding="utf-8"))


def validate_instance(instance: Any) -> list[str]:
    """Validate a formalisation instance. Returns a list of error strings."""
    errors: list[str] = []
    if not isinstance(instance, dict):
        return ["instance must be a JSON object"]
    expected_keys = {"schema_version", "required_clauses", "clause_evidence", *GATE_KEYS}
    actual_keys = set(instance.keys())
    missing = sorted(expected_keys - actual_keys)
    extra = sorted(actual_keys - expected_keys)
    if missing:
        errors.append(f"missing keys: {', '.join(missing)}")
    if extra:
        errors.append(f"unknown keys: {', '.join(extra)}")

    version = instance.get("schema_version")
    if isinstance(version, bool) or not isinstance(version, int):
        errors.append("schema_version must be integer 1")
    elif version != SCHEMA_VERSION:
        errors.append("schema_version must be integer 1")

    required = instance.get("required_clauses")
    valid_ids: list[str] = []
    if not isinstance(required, list):
        errors.append("required_clauses must be an array")
    else:
        if len(required) < 1 or len(required) > MAX_CLAUSES:
            errors.append(f"required_clauses must contain 1 to {MAX_CLAUSES} items")
        seen: set[str] = set()
        for i, item in enumerate(required):
            if not isinstance(item, str):
                errors.append(f"required_clauses[{i}] must be a string")
                continue
            if not CLAUSE_ID_PATTERN.match(item):
                errors.append(f"required_clauses[{i}] must be a unique synthetic ID like SYN-CLAUSE-01")
                continue
            if item in seen:
                errors.append(f"duplicate required clause ID: {item}")
                continue
            seen.add(item)
            valid_ids.append(item)

    evidence = instance.get("clause_evidence")
    if not isinstance(evidence, dict):
        errors.append("clause_evidence must be an object")
    else:
        if len(evidence) < 1 or len(evidence) > MAX_CLAUSES:
            errors.append(f"clause_evidence must contain 1 to {MAX_CLAUSES} entries")
        if isinstance(required, list) and len(valid_ids) == len(required):
            expected = set(required)
            keys = set(evidence.keys())
            if keys != expected:
                only_keys = sorted(keys - expected)
                only_required = sorted(expected - keys)
                if only_required:
                    errors.append(f"clause_evidence missing required clauses: {', '.join(only_required)}")
                if only_keys:
                    errors.append(f"clause_evidence has unknown clauses: {', '.join(only_keys)}")
        for key, value in evidence.items():
            if not isinstance(key, str) or not CLAUSE_ID_PATTERN.match(key):
                errors.append(f"clause_evidence key is not a synthetic ID: {key!r}")
            if value not in STATUSES:
                errors.append(f"clause_evidence[{key}] has invalid status: {value!r}")

    for gate in GATE_KEYS:
        value = instance.get(gate)
        if value not in STATUSES:
            errors.append(f"{gate} has invalid status: {value!r}")
    return errors


def oracle_status(instance: dict[str, Any]) -> str:
    """Independent Python oracle for the stated ContractReview model."""
    evidence = instance["clause_evidence"]
    clauses_ok = (
        isinstance(evidence, dict)
        and 1 <= len(evidence) <= MAX_CLAUSES
        and all(value == "confirmed" for value in evidence.values())
    )
    gates_ok = all(instance.get(gate) == "confirmed" for gate in GATE_KEYS)
    return "conditions_satisfied" if clauses_ok and gates_ok else "blocked"


def lean_payload(instance: dict[str, Any]) -> str:
    """Build the minimal JSON fed to the fixed Lean executable."""
    required = instance["required_clauses"]
    evidence = instance["clause_evidence"]
    payload = {
        "clause_evidence": [evidence[clause] for clause in required],
        **{gate: instance[gate] for gate in GATE_KEYS},
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def _path_has_symlink(path: Path) -> bool:
    """Return True if the path or any of its parent components is a symlink."""
    absolute = Path(os.path.abspath(str(path)))
    current = Path(absolute.anchor)
    for part in absolute.parts[1:]:
        current = current / part
        try:
            if current.is_symlink():
                return True
        except OSError:
            return True
    return False


def _executable_available(path: Path) -> tuple[bool, str | None]:
    if _path_has_symlink(path):
        return False, "executable path is a symlink or unresolvable"
    if not path.exists():
        return False, "executable not built"
    if not path.is_file():
        return False, "executable path is not a file"
    if not path.stat().st_mode & 0o111:
        return False, "executable file lacks execute permission"
    return True, None


def _falseish_flags() -> dict[str, Any]:
    return dict(ALWAYS_FLAGS)


def _run_formal(payload: str) -> dict[str, Any]:
    path = Path(EXECUTABLE_PATH)
    available, reason = _executable_available(path)
    if not available:
        return {
            "status": "unavailable",
            "detail": reason,
            "stdout": None,
            "stderr": None,
            "exit_code": None,
            **_falseish_flags(),
        }
    try:
        completed = subprocess.run(
            [str(path), "check-stdin"],
            input=payload.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=TIMEOUT_SECONDS,
            shell=False,
            cwd=str(FORMAL_DIR),
            check=False,
        )
    except FileNotFoundError:
        return {
            "status": "unavailable",
            "detail": "executable not found",
            "stdout": None,
            "stderr": None,
            "exit_code": None,
            **_falseish_flags(),
        }
    except subprocess.TimeoutExpired:
        return {
            "status": "runtime_error",
            "detail": "executable timed out",
            "stdout": None,
            "stderr": None,
            "exit_code": None,
            **_falseish_flags(),
        }
    except (OSError, PermissionError) as exc:
        return {
            "status": "unavailable",
            "detail": f"cannot execute binary: {type(exc).__name__}",
            "stdout": None,
            "stderr": None,
            "exit_code": None,
            **_falseish_flags(),
        }
    try:
        stdout = completed.stdout.decode("utf-8", errors="strict")
        stderr = completed.stderr.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return {
            "status": "runtime_error",
            "detail": "executable output is not valid UTF-8",
            "stdout": None,
            "stderr": None,
            "exit_code": completed.returncode,
            **_falseish_flags(),
        }
    if completed.returncode != 0:
        return {
            "status": "runtime_error",
            "detail": f"executable exited with code {completed.returncode}",
            "stdout": stdout,
            "stderr": stderr[:500],
            "exit_code": completed.returncode,
            **_falseish_flags(),
        }
    if stdout not in ALLOWED_OUTPUTS:
        return {
            "status": "mismatch",
            "detail": "unexpected stdout from executable",
            "stdout": stdout[:500],
            "stderr": stderr[:500],
            "exit_code": completed.returncode,
            **_falseish_flags(),
        }
    return {
        "status": "ok",
        "detail": None,
        "stdout": stdout,
        "stderr": stderr[:500],
        "exit_code": completed.returncode,
        **_falseish_flags(),
    }


def verify(instance: Any) -> dict[str, Any]:
    """Validate and compare the Lean model result with the Python oracle."""
    errors = validate_instance(instance)
    if errors:
        return {
            "status": "invalid_input",
            "errors": errors,
            "oracle_status": None,
            "model_status": None,
            "detail": "instance failed validation; executable was not run",
            "stdout": None,
            "stderr": None,
            "exit_code": None,
            **_falseish_flags(),
        }
    expected = oracle_status(instance)
    payload = lean_payload(instance)
    run = _run_formal(payload)
    if run["status"] != "ok":
        return {
            **run,
            "oracle_status": expected,
            "model_status": None,
            "errors": [],
        }
    observed = run["stdout"].strip()
    status = "model_agreement" if observed == expected else "mismatch"
    return {
        "status": status,
        "oracle_status": expected,
        "model_status": observed,
        "errors": [],
        "detail": None if status == "model_agreement" else "Lean output differs from Python oracle",
        "stdout": run["stdout"],
        "stderr": run["stderr"],
        "exit_code": run["exit_code"],
        **_falseish_flags(),
    }


def schema_for_clauses(clause_ids: list[str]) -> dict[str, Any]:
    """Return a schema with required_clauses fixed to the supplied synthetic IDs."""
    errors: list[str] = []
    if not isinstance(clause_ids, list) or not (1 <= len(clause_ids) <= MAX_CLAUSES):
        errors.append(f"supply 1 to {MAX_CLAUSES} clause IDs")
    seen: set[str] = set()
    for clause in clause_ids:
        if not isinstance(clause, str) or not CLAUSE_ID_PATTERN.match(clause):
            errors.append(f"invalid synthetic clause ID: {clause!r}")
        elif clause in seen:
            errors.append(f"duplicate clause ID: {clause}")
        else:
            seen.add(clause)
    if errors:
        raise ValueError("; ".join(errors))
    schema = load_json_file(SCHEMA_PATH)
    schema["properties"]["required_clauses"]["items"] = {"enum": list(clause_ids)}
    return schema


def inventory() -> dict[str, Any]:
    formal_sources = sorted(FORMAL_DIR.glob("ContractReview/*.lean")) + [
        FORMAL_DIR / "ContractReview.lean",
        FORMAL_DIR / "Main.lean",
        FORMAL_DIR / "Audit.lean",
    ]
    theorems: list[str] = []
    present_sources: list[str] = []
    for source in formal_sources:
        if not source.exists():
            continue
        present_sources.append(str(source.relative_to(ROOT)))
        for match in re.finditer(r"^\s*(?:theorem|lemma)\s+([A-Za-z0-9_']+)", source.read_text(encoding="utf-8"), re.M):
            theorems.append(match.group(1))
    mappings: list[dict[str, Any]] = []
    if RULE_MAPPING_PATH.exists():
        data = load_json_file(RULE_MAPPING_PATH)
        mappings = [
            {
                "rule_id": entry.get("rule_id"),
                "status": entry.get("status"),
                "disposition": entry.get("disposition"),
            }
            for entry in data.get("entries", [])
        ]
    executable_available, reason = _executable_available(Path(EXECUTABLE_PATH))
    return {
        "schema_version": SCHEMA_VERSION,
        "formal_sources": present_sources,
        "theorem_count": len(theorems),
        "theorems": theorems,
        "candidate_mappings": mappings,
        "approved_legal_interpretations": 0,
        "schema": str(SCHEMA_PATH.relative_to(ROOT)),
        "rule_mapping": str(RULE_MAPPING_PATH.relative_to(ROOT)),
        "knowledge_baseline": str(BASELINE_PATH.relative_to(ROOT)),
        "executable_path": str(Path(EXECUTABLE_PATH).relative_to(ROOT)),
        "executable_available": executable_available,
        "executable_reason": reason,
        "note": "Candidate model inventory only; not legal approval.",
        **_falseish_flags(),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ContractReview formal bridge (candidate model only)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("inventory", help="list model, theorems, candidate mappings and executable availability")
    val = sub.add_parser("validate", help="validate a formalisation instance")
    val.add_argument("file", type=Path)
    schema = sub.add_parser("schema-for-clauses", help="print schema with fixed synthetic clause IDs")
    schema.add_argument("clauses", nargs="*")
    alias = sub.add_parser("schema-for-titles", help="alias of schema-for-clauses")
    alias.add_argument("clauses", nargs="*")
    ver = sub.add_parser("verify", help="compare Lean executable result with Python oracle")
    ver.add_argument("file", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "inventory":
            print(json.dumps(inventory(), indent=2))
            return 0
        if args.command == "validate":
            instance = load_json_file(args.file)
            errors = validate_instance(instance)
            result = {"status": "ok" if not errors else "invalid_input", "errors": errors, **_falseish_flags()}
            print(json.dumps(result, indent=2))
            return 0 if not errors else 2
        if args.command in ("schema-for-clauses", "schema-for-titles"):
            clauses = args.clauses or ["SYN-CLAUSE-01"]
            print(json.dumps(schema_for_clauses(clauses), indent=2))
            return 0
        instance = load_json_file(args.file)
        result = verify(instance)
        print(json.dumps(result, indent=2))
        if result["status"] == "model_agreement":
            return 0
        if result["status"] == "invalid_input":
            return 2
        if result["status"] == "mismatch":
            return 1
        return 3
    except (OSError, UnicodeError, ValueError) as exc:
        print(json.dumps({"status": "invalid_input", "errors": [str(exc)], **_falseish_flags()}, indent=2))
        return 2


if __name__ == "__main__":
    sys.exit(main())
