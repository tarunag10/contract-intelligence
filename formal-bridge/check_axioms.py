#!/usr/bin/env python3
"""Check Lean `#print axioms` output for the ContractReview model.

Only propext, Classical.choice and Quot.sound are accepted. The script fails
on missing expected theorems, malformed lines, `sorryAx`, or any other axiom,
and can also scan Lean sources for forbidden commands.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
FORBIDDEN_SOURCE_TOKENS = ("sorry", "admit", "axiom", "native_decide")

LINE_PATTERN = re.compile(
    r"^'([^']+)' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)\s*$"
)


def parse_axiom_output(text: str) -> tuple[dict[str, set[str]], list[str]]:
    axioms: dict[str, set[str]] = {}
    errors: list[str] = []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        match = LINE_PATTERN.match(line)
        if not match:
            errors.append(f"line {number}: malformed #print axioms output: {line[:120]}")
            continue
        name, items = match.group(1), match.group(2)
        if name in axioms:
            errors.append(f"line {number}: duplicate theorem entry: {name}")
            continue
        parsed = {item.strip() for item in items.split(",")} if items else set()
        axioms[name] = parsed
    return axioms, errors


def expected_theorems(audit_path: Path) -> set[str]:
    names: set[str] = set()
    if not audit_path.exists():
        return names
    for raw in audit_path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\s*#print axioms\s+([A-Za-z0-9_.']+)\s*$", raw)
        if match:
            names.add(match.group(1))
    return names


def scan_sources(formal_dir: Path) -> list[str]:
    errors: list[str] = []
    if not formal_dir.exists():
        return [f"formal directory not found: {formal_dir}"]
    for path in sorted(formal_dir.rglob("*.lean")):
        if ".lake" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        # Strip block comments and line comments to reduce false positives.
        text = re.sub(r"/-.*?-/", "", text, flags=re.S)
        text = re.sub(r"--[^\n]*", "", text)
        for token in FORBIDDEN_SOURCE_TOKENS:
            if re.search(rf"\b{re.escape(token)}\b", text):
                errors.append(f"forbidden token '{token}' in {path.relative_to(formal_dir.parent)}")
    return errors


def check(text: str, audit_path: Path | None = None, *, require_all: bool = True) -> list[str]:
    axioms, errors = parse_axiom_output(text)
    if not axioms:
        errors.append("no theorem axiom entries found")
    for name, items in axioms.items():
        bad = sorted(items - ALLOWED_AXIOMS)
        if bad:
            errors.append(f"{name} uses disallowed axioms: {', '.join(bad)}")
        if "sorryAx" in items:
            errors.append(f"{name} depends on sorryAx")
    if audit_path is not None and require_all:
        expected = expected_theorems(audit_path)
        if not expected:
            errors.append(f"no expected theorems found in {audit_path}")
        missing = sorted(expected - set(axioms))
        if missing:
            errors.append(f"missing theorem entries: {', '.join(missing)}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="audit Lean theorem axioms for ContractReview")
    parser.add_argument("axioms_file", type=Path, help="output of `lake env lean Audit.lean`")
    parser.add_argument(
        "--audit",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "formal" / "Audit.lean",
        help="Audit.lean listing expected theorems",
    )
    parser.add_argument(
        "--formal-dir",
        type=Path,
        default=None,
        help="also scan this directory for forbidden Lean commands",
    )
    args = parser.parse_args(argv)
    try:
        text = args.axioms_file.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        print(f"ERROR: cannot read axioms file: {exc}", file=sys.stderr)
        return 2
    errors = check(text, args.audit)
    if args.formal_dir is not None:
        errors.extend(scan_sources(args.formal_dir))
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    count = len(parse_axiom_output(text)[0])
    print(f"OK: {count} theorem axiom entries within allowed set.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
