#!/usr/bin/env python3
"""Regenerate or check the wheel reference bundle from canonical files.

The bundle at ``contract_intelligence/reference/`` must be byte-identical to
the canonical agent registry, issue keys, protocol, prompts, eval cases and
schemas. Run this tool after changing any of those files.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _managed_files(root: Path) -> list[str]:
    files = [
        "knowledge/agents/registry.json",
        "knowledge/agents/ISSUE_KEYS.md",
        "knowledge/agents/PROTOCOL.md",
        "knowledge/agents/evals/cases.json",
        "knowledge/agents/evals/holdout_cases.json",
        "knowledge/agents/evals/HUMAN_RUBRIC.md",
        "knowledge/authorities/source-index.json",
        "knowledge/authorities/rules.json",
        "knowledge/authorities/conflicts.json",
        "knowledge/clauses/playbook.json",
        "knowledge/clauses/fallback-positions.json",
        "knowledge/workflows/profiles.json",
        "knowledge/workflows/stages.json",
    ]
    for directory, pattern in (("knowledge/agents/prompts", "*.md"), ("schemas", "*.json")):
        path = root / directory
        if not path.is_dir():
            raise SystemExit(f"canonical directory is missing: {directory}")
        files.extend(
            str(item.relative_to(root)).replace("\\", "/")
            for item in sorted(path.glob(pattern))
        )
    return sorted(files)


def sync(root: Path) -> dict:
    root = root.resolve()
    canonical = _managed_files(root)
    bundle = root / "contract_intelligence" / "reference"
    if bundle.exists():
        shutil.rmtree(bundle)
    copied = []
    for rel in canonical:
        source = root / rel
        if not source.is_file():
            raise SystemExit(f"canonical file is missing: {rel}")
        target = bundle / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        copied.append(rel)
    return {"status": "synced", "files": len(copied), "bundle": str(bundle)}


def check(root: Path) -> list[str]:
    root = root.resolve()
    repo = Path(__file__).resolve().parents[1]
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))
    from contract_intelligence.package_validation import check_reference_bundle_sync

    return check_reference_bundle_sync(root)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sync or check the reference bundle against canonical files")
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root (default: repository)")
    parser.add_argument("--check", action="store_true", help="report drift and exit 1 instead of writing")
    args = parser.parse_args(argv)
    if args.check:
        errors = check(args.root)
        if errors:
            for error in errors:
                print("ERROR:", error)
            print(f"Reference bundle check FAILED ({len(errors)} issue(s)).")
            return 1
        print("Reference bundle check passed: bundle matches canonical files.")
        return 0
    result = sync(args.root)
    print(f"Wrote {result['files']} canonical files to {result['bundle']}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
