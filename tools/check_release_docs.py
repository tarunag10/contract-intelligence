#!/usr/bin/env python3
"""Check that README and feature-inventory counts match the live validator.

This checker compares documentation claims with `contract_intelligence.cli validate`
output. It does not perform legal review and does not certify that the listed
features work in a host application.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- FEATURE-INVENTORY:START -->"
END = "<!-- FEATURE-INVENTORY:END -->"
REQUIRED_COUNT_KEYS = (
    "sources",
    "rules",
    "playbook_entries",
    "profiles",
    "stages",
    "authorities",
    "eval_cases",
    "roles",
    "templates",
    "prompts",
    "schemas",
    "workflows",
)
REQUIRED_FILES = (
    "SKILL.md",
    "README.md",
    "CHANGELOG.md",
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    "LICENSE",
    "SECURITY.md",
    "CONTRIBUTING.md",
    "pyproject.toml",
    "plugin.json",
    ".codex-plugin/plugin.json",
    ".claude-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    ".cursor-plugin/plugin.json",
    "gemini-extension.json",
    "skills/setup/SKILL.md",
    "core/OPERATING_STANDARD.md",
    "core/EVIDENCE_AND_RISK.md",
    "core/SOURCE_POLICY.md",
    "knowledge/authorities/source-index.json",
    "knowledge/authorities/rules.json",
    "knowledge/clauses/playbook.json",
    "knowledge/clauses/issue-catalogue.json",
    "knowledge/workflows/ROUTER.md",
    "knowledge/workflows/stages.json",
    "knowledge/workflows/profiles.json",
    "knowledge/agents/registry.json",
    "knowledge/agents/PROTOCOL.md",
    "knowledge/agents/ISSUE_KEYS.md",
    "knowledge/agents/evals/cases.json",
    "formal/lean-toolchain",
    "formal/lakefile.toml",
    "formal/ContractReview.lean",
    "formal/Main.lean",
    "formal/Audit.lean",
    "formal/ContractReview/Evidence.lean",
    "formal/ContractReview/Review.lean",
    "formal/ContractReview/Deadlines.lean",
    "formal/ContractReview/Tests.lean",
    "formal-bridge/formalisation-schema.json",
    "formal-bridge/rule-mapping.json",
    "formal-bridge/knowledge-baseline.json",
    "formal-bridge/contractreview_bridge.py",
    "formal-bridge/check_axioms.py",
    "tools/package_release.py",
)


def run_validator() -> dict:
    env = dict(os.environ)
    paths = [str(ROOT / "src"), str(ROOT)]
    env["PYTHONPATH"] = os.pathsep.join(paths + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else []))
    proc = subprocess.run(
        [sys.executable, "-m", "contract_intelligence.cli", "validate"],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            "validator failed with exit code %s\nstdout:\n%s\nstderr:\n%s"
            % (proc.returncode, proc.stdout[-4000:], proc.stderr[-4000:])
        )
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("validator output is not JSON: %s\n%s" % (exc, proc.stdout[-4000:])) from exc
    if not isinstance(data, dict):
        raise RuntimeError("validator output must be a JSON object")
    return data


def parse_inventory_block(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if START not in text or END not in text:
        raise RuntimeError(f"{path.relative_to(ROOT)} is missing FEATURE-INVENTORY markers")
    block = text.split(START, 1)[1].split(END, 1)[0]
    values = {}
    for line in block.splitlines():
        line = line.strip()
        if not line.startswith("|") or line.startswith("| ---") or line.startswith("|---"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) != 2:
            continue
        key, value = cells
        if key.lower() in ("item", "key", "feature"):
            continue
        values[key] = value
    if not values:
        raise RuntimeError(f"{path.relative_to(ROOT)} has an empty inventory block")
    return values


def check_inventory(name: str, values: dict, counts: dict, version: str, errors: list[str]) -> None:
    if "version" not in values:
        errors.append(f"{name}: inventory block lacks a version row")
    elif values["version"] != version:
        errors.append(f"{name}: version {values['version']!r} != validator version {version!r}")
    for key in REQUIRED_COUNT_KEYS:
        if key not in values:
            errors.append(f"{name}: inventory block lacks count {key!r}")
            continue
        if key not in counts:
            errors.append(f"validator counts lack {key!r} (required by {name})")
            continue
        try:
            claimed = int(values[key])
        except ValueError:
            errors.append(f"{name}: count for {key!r} is not an integer: {values[key]!r}")
            continue
        if claimed != counts[key]:
            errors.append(f"{name}: {key} {claimed} != live validator {counts[key]}")
    extra = sorted(set(values) - set(REQUIRED_COUNT_KEYS) - {"version"})
    for key in extra:
        if key in counts and str(counts[key]) != values[key]:
            errors.append(f"{name}: {key} {values[key]!r} != live validator {counts[key]!r}")
    for key, value in counts.items():
        if key not in values and str(value) != values.get(key):
            if key not in extra:
                errors.append(f"{name}: inventory block lacks validator count {key!r}")


def check_links(errors: list[str]) -> int:
    link_re = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
    checked = 0
    paths = [ROOT / "README.md", ROOT / "docs" / "FEATURE_INVENTORY.md"]
    paths += sorted(p for p in (ROOT / "docs").glob("*.md") if p not in paths)
    for path in paths:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for target in link_re.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = target.split("#", 1)[0]
            if not target:
                continue
            resolved = (path.parent / target).resolve()
            checked += 1
            try:
                resolved.relative_to(ROOT)
            except ValueError:
                errors.append(f"{path.relative_to(ROOT)}: link escapes repository: {target}")
                continue
            if not resolved.exists():
                errors.append(f"{path.relative_to(ROOT)}: broken relative link: {target}")
    return checked


def main() -> int:
    errors: list[str] = []
    for rel in REQUIRED_FILES:
        if not (ROOT / rel).exists():
            errors.append(f"required file missing: {rel}")

    data = run_validator()
    counts = data.get("counts")
    version = data.get("version")
    if not isinstance(counts, dict):
        errors.append("validator output has no counts object")
        counts = {}
    if not isinstance(version, str) or not version:
        errors.append("validator output has no version string")
        version = ""

    for rel in ("README.md", "docs/FEATURE_INVENTORY.md"):
        path = ROOT / rel
        if not path.exists():
            errors.append(f"missing {rel}")
            continue
        try:
            values = parse_inventory_block(path)
        except RuntimeError as exc:
            errors.append(str(exc))
            continue
        check_inventory(rel, values, counts, version, errors)

    links = check_links(errors)
    if errors:
        for error in errors:
            print("ERROR:", error)
        print(f"Release documentation check FAILED ({len(errors)} issue(s)).")
        return 1
    print(
        "Release documentation check passed: counts and version match live validator; "
        f"{links} relative links checked."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
