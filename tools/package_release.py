#!/usr/bin/env python3
"""Build a deterministic source release archive from a Git commit.

The archive is created atomically, is read-only after creation, and is never
overwritten. Version consistency is checked across project metadata before any
archive is published. This script does not publish or upload anything.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import NoReturn

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 fallback
    import tomli as tomllib  # type: ignore[no-redef]

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_MEMBERS = (
    "SKILL.md",
    "README.md",
    "LICENSE",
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
    "knowledge/agent-placeholder",
)

# Actual required members (the placeholder above is removed at runtime for clarity).
REQUIRED_MEMBERS = tuple(m for m in REQUIRED_MEMBERS if m != "knowledge/agent-placeholder") + (
    "knowledge/authorities/source-index.json",
    "knowledge/authorities/rules.json",
    "knowledge/clauses/playbook.json",
    "knowledge/clauses/issue-catalogue.json",
    "knowledge/workflows/stages.json",
    "knowledge/workflows/profiles.json",
    "knowledge/agents/registry.json",
    "knowledge/agents/evals/cases.json",
    "formal/lean-toolchain",
    "formal/lakefile.toml",
    "formal-bridge/contractreview_bridge.py",
)

BLOCKED_SUFFIXES = {".exe", ".dll", ".so", ".dylib", ".pyc", ".class", ".jar"}


def fail(message: str) -> NoReturn:
    print("Error:", message, file=sys.stderr)
    raise SystemExit(2)


def git(*args: str, cwd: Path = ROOT) -> bytes:
    proc = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True)
    if proc.returncode != 0:
        fail(f"git {' '.join(args)} failed: {proc.stderr.decode('utf-8', 'replace')}")
    return proc.stdout


def read_version_from_pyproject(text: str) -> str:
    data = tomllib.loads(text)
    version = data.get("project", {}).get("version")
    if not isinstance(version, str):
        fail("pyproject.toml lacks project.version")
    return version


def check_versions(members: dict[str, bytes]) -> str:
    versions: dict[str, str] = {}
    if "pyproject.toml" not in members:
        fail("pyproject.toml missing from commit")
    versions["pyproject.toml"] = read_version_from_pyproject(members["pyproject.toml"].decode("utf-8"))
    for name in (
        "plugin.json",
        ".codex-plugin/plugin.json",
        ".claude-plugin/plugin.json",
        ".cursor-plugin/plugin.json",
        "gemini-extension.json",
    ):
        if name not in members:
            continue
        try:
            data = json.loads(members[name].decode("utf-8"))
        except json.JSONDecodeError as exc:
            fail(f"{name} is not valid JSON: {exc}")
        value = data.get("version")
        if not isinstance(value, str):
            fail(f"{name} lacks version")
        versions[name] = value
    distinct = sorted(set(versions.values()))
    if len(distinct) != 1:
        detail = ", ".join(f"{k}={v}" for k, v in sorted(versions.items()))
        fail(f"version drift across metadata: {detail}")
    return distinct[0]


def load_commit(commit: str, root: Path = ROOT) -> tuple[str, dict[str, bytes]]:
    resolved = git("rev-parse", "--verify", commit, cwd=root).decode().strip()
    listing = git("ls-tree", "-r", "-z", resolved, cwd=root).split(b"\0")
    members: dict[str, bytes] = {}
    for entry in listing:
        if not entry:
            continue
        try:
            meta, name_bytes = entry.split(b"\t", 1)
        except ValueError:
            fail("unexpected git ls-tree entry")
        mode, objtype, _sha = meta.decode().split(" ", 2)
        name = name_bytes.decode("utf-8")
        if objtype != "blob":
            fail(f"unsupported git object type for {name}: {objtype}")
        if mode == "120000":
            fail(f"symlink is not allowed in release: {name}")
        if mode not in ("100644", "100755"):
            fail(f"unsupported file mode {mode} for {name}")
        if name.startswith(".git/") or name.startswith("private/"):
            fail(f"private or git metadata must not enter release: {name}")
        if any(name.lower().endswith(suffix) for suffix in BLOCKED_SUFFIXES):
            fail(f"unexpected binary file type in release: {name}")
        blob = git("cat-file", "-p", f"{resolved}:{name}", cwd=root)
        members[name] = blob
    return resolved, members


def validate_members(members: dict[str, bytes]) -> str:
    for required in REQUIRED_MEMBERS:
        if required not in members:
            fail(f"required release member missing: {required}")
    for name in members:
        if Path(name).is_absolute() or ".." in Path(name).parts:
            fail(f"unsafe member path: {name}")
    # Reject corrupt JSON/TOML among members we rely on.
    for required in REQUIRED_MEMBERS:
        if required.endswith(".json"):
            try:
                json.loads(members[required].decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                fail(f"corrupt JSON member {required}: {exc}")
        if required.endswith(".toml"):
            try:
                tomllib.loads(members[required].decode("utf-8"))
            except (UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
                fail(f"corrupt TOML member {required}: {exc}")
    return check_versions(members)


def build_archive(members: dict[str, bytes], version: str, commit: str, output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    archive = output_dir / f"contract-intelligence-skill-{version}.zip"
    digest_path = output_dir / f"{archive.name}.sha256"
    if archive.exists() or digest_path.exists():
        fail(f"refusing to overwrite existing release artefact: {archive.name}")
    fd, temp_name = tempfile.mkstemp(prefix=".release-", suffix=".zip", dir=str(output_dir))
    os.close(fd)
    temp_path = Path(temp_name)
    try:
        with zipfile.ZipFile(temp_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for name in sorted(members):
                info = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (0o644 & 0xFFFF) << 16
                zf.writestr(info, members[name])
        # Extract-check in a temporary directory.
        with tempfile.TemporaryDirectory() as td:
            with zipfile.ZipFile(temp_path) as zf:
                bad = zf.testzip()
                if bad is not None:
                    fail(f"corrupt member after write: {bad}")
                for name in zf.namelist():
                    target = (Path(td) / name).resolve()
                    target.relative_to(Path(td).resolve())
                zf.extractall(td)
                for required in REQUIRED_MEMBERS:
                    if not (Path(td) / required).is_file():
                        fail(f"extract-check missing {required}")
        data = temp_path.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        # Atomic publish without clobbering.
        os.link(temp_path, archive)
        os.chmod(archive, 0o444)
        digest_tmp = output_dir / f".{digest_path.name}.tmp"
        digest_tmp.write_text(f"{sha}  {archive.name}\n", encoding="utf-8")
        os.chmod(digest_tmp, 0o444)
        os.link(digest_tmp, digest_path)
        digest_tmp.unlink()
        return archive, digest_path
    finally:
        if temp_path.exists():
            temp_path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description="Build an immutable source release archive from a Git commit")
    parser.add_argument("--commit", default="HEAD", help="commit, tag or ref to package (default HEAD)")
    parser.add_argument("--root", type=Path, default=ROOT, help="Git repository root (default: this repository)")
    parser.add_argument("--output-dir", type=Path, default=None, help="directory for the archive (default: <root>/dist)")
    parser.add_argument("--version", help="expected version; must match metadata")
    parser.add_argument("--sbom", type=Path, help="optional SPDX JSON file to copy and hash next to the archive")
    args = parser.parse_args()
    root = args.root.resolve()
    output_dir = args.output_dir.resolve() if args.output_dir is not None else root / "dist"
    if not (root / ".git").exists():
        fail("not a git checkout")
    resolved, members = load_commit(args.commit, root)
    version = validate_members(members)
    if args.version and args.version != version:
        fail(f"--version {args.version} != metadata version {version}")
    archive, digest_path = build_archive(members, version, resolved, output_dir)
    if args.sbom:
        sbom = args.sbom.resolve()
        if not sbom.is_file():
            fail(f"SBOM file not found: {sbom}")
        sbom_dest = archive.parent / f"contract-intelligence-skill-{version}.spdx.json"
        if sbom_dest.exists():
            fail(f"refusing to overwrite existing SBOM: {sbom_dest.name}")
        sbom_dest.write_bytes(sbom.read_bytes())
        os.chmod(sbom_dest, 0o444)
        print(f"SBOM copied to {sbom_dest.name}")
    print(json.dumps({
        "commit": resolved,
        "version": version,
        "archive": archive.name,
        "sha256_file": digest_path.name,
        "members": len(members),
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
