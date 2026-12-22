import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGER = ROOT / "tools" / "package_release.py"
WORKFLOWS = ROOT / ".github" / "workflows"

spec = importlib.util.spec_from_file_location("package_release", PACKAGER)
package_release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package_release)

VERSION = "1.0.0"


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_fixture_repo(base: Path) -> Path:
    repo = base / "fixture-repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.name", "Fixture User")
    _git(repo, "config", "user.email", "fixture@example.invalid")
    _git(repo, "config", "commit.gpgsign", "false")
    versioned = {
        "plugin.json",
        ".codex-plugin/plugin.json",
        ".claude-plugin/plugin.json",
        ".cursor-plugin/plugin.json",
        "gemini-extension.json",
    }
    files = {
        "SKILL.md": "# Fixture skill\n",
        "README.md": "# Fixture readme\n",
        "LICENSE": "All rights reserved\n",
        "pyproject.toml": '[project]\nname = "fixture"\nversion = "1.0.0"\n',
        ".claude-plugin/marketplace.json": "{}\n",
        "skills/setup/SKILL.md": "# Setup\n",
        "core/OPERATING_STANDARD.md": "# Operating standard\n",
        "core/EVIDENCE_AND_RISK.md": "# Evidence\n",
        "core/SOURCE_POLICY.md": "# Source policy\n",
        "knowledge/authorities/source-index.json": "{}\n",
        "knowledge/authorities/rules.json": "{}\n",
        "knowledge/clauses/playbook.json": "{}\n",
        "knowledge/clauses/issue-catalogue.json": "{}\n",
        "knowledge/workflows/stages.json": "{}\n",
        "knowledge/workflows/profiles.json": "{}\n",
        "knowledge/agents/registry.json": "{}\n",
        "knowledge/agents/evals/cases.json": "[]\n",
        "formal/lean-toolchain": "leanprover/lean4:v4.19.0\n",
        "formal/lakefile.toml": 'name = "fixture"\n',
        "formal-bridge/contractreview_bridge.py": "# fixture\n",
    }
    for rel in versioned:
        files[rel] = json.dumps({"version": VERSION}) + "\n"
    for rel, text in files.items():
        _write(repo / rel, text)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "fixture")
    return repo


def run_packager(repo: Path, output_dir: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            sys.executable,
            str(PACKAGER),
            "--root",
            str(repo),
            "--commit",
            "HEAD",
            "--output-dir",
            str(output_dir),
            *extra,
        ],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=120,
    )


class ReleasePackagingTests(unittest.TestCase):
    def test_builds_deterministic_archive_with_checksum(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = make_fixture_repo(base)
            tracked = len(_git(repo, "ls-files").stdout.splitlines())
            out1 = base / "out1"
            first = run_packager(repo, out1)
            self.assertEqual(first.returncode, 0, first.stderr)
            payload = json.loads(first.stdout)
            self.assertEqual(payload["version"], VERSION)
            self.assertEqual(payload["members"], tracked)
            archive = out1 / f"contract-intelligence-skill-{VERSION}.zip"
            digest = out1 / f"{archive.name}.sha256"
            self.assertTrue(archive.is_file())
            self.assertTrue(digest.is_file())
            digest_text = digest.read_text(encoding="utf-8").strip()
            expected_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
            self.assertEqual(digest_text, f"{expected_sha}  {archive.name}")
            with zipfile.ZipFile(archive) as zf:
                self.assertIsNone(zf.testzip())
                names = set(zf.namelist())
            self.assertIn("README.md", names)
            self.assertIn("formal-bridge/contractreview_bridge.py", names)
            self.assertNotIn(".git", names)

            out2 = base / "out2"
            second = run_packager(repo, out2)
            self.assertEqual(second.returncode, 0, second.stderr)
            archive2 = out2 / archive.name
            self.assertEqual(archive.read_bytes(), archive2.read_bytes())

    def test_overwrite_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = make_fixture_repo(base)
            out = base / "out"
            first = run_packager(repo, out)
            self.assertEqual(first.returncode, 0, first.stderr)
            second = run_packager(repo, out)
            self.assertNotEqual(second.returncode, 0)
            self.assertIn("refusing to overwrite", second.stderr)

    def test_version_drift_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = make_fixture_repo(base)
            _write(repo / "plugin.json", json.dumps({"version": "2.0.0"}) + "\n")
            _git(repo, "add", "plugin.json")
            _git(repo, "commit", "-q", "-m", "drift")
            result = run_packager(repo, base / "out")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("version drift", result.stderr)

    def test_missing_required_member_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = make_fixture_repo(base)
            (repo / "README.md").unlink()
            _git(repo, "add", "-A")
            _git(repo, "commit", "-q", "-m", "missing")
            result = run_packager(repo, base / "out")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("required release member missing: README.md", result.stderr)

    def test_corrupt_json_member_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = make_fixture_repo(base)
            _write(repo / "knowledge/agents/registry.json", "{not json")
            _git(repo, "add", "-A")
            _git(repo, "commit", "-q", "-m", "corrupt")
            result = run_packager(repo, base / "out")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("corrupt JSON member", result.stderr)

    def test_explicit_version_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = make_fixture_repo(base)
            result = run_packager(repo, base / "out", "--version", "9.9.9")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("--version 9.9.9 != metadata version 1.0.0", result.stderr)


class WorkflowContractTests(unittest.TestCase):
    def _text(self, name: str) -> str:
        return (WORKFLOWS / name).read_text(encoding="utf-8")

    def test_no_tabs_in_workflows(self):
        for path in sorted(WORKFLOWS.glob("*.yml")):
            self.assertNotIn("\t", path.read_text(encoding="utf-8"), f"tab in {path.name}")

    def test_checks_has_sync_ocr_wheel_and_packaging_jobs(self):
        text = self._text("checks.yml")
        for needle in (
            "permissions:",
            "contents: read",
            "tools/sync_reference_bundle.py --check",
            "poppler-utils",
            "tesseract-ocr",
            "REQUIRE_STRUCTURED_PDF",
            "tests.test_ocr",
            "tests.test_ocr_reconcile",
            "tests.test_pdf_ingest",
            "--reference-bundle",
            "tests.test_release_ci",
        ):
            self.assertIn(needle, text, f"checks.yml missing {needle!r}")

    def test_contractreview_workflow_runs_pinned_lean_audit_and_real_bridge_tests(self):
        text = self._text("contractreview-verification.yml")
        for needle in (
            "lean-toolchain",
            "lake build",
            "Audit.lean",
            "check_axioms.py",
            "actions/setup-python@v5",
            "--formal-dir formal",
            "CONTRACTREVIEW_REQUIRE_REAL_BINARY",
            "native_decide",
            "formal-bridge/**",
            "tools/**",
        ):
            self.assertIn(needle, text, f"contractreview-verification.yml missing {needle!r}")

    def test_release_workflow_checks_bundle_and_packaging(self):
        text = self._text("release.yml")
        for needle in (
            "tools/sync_reference_bundle.py --check",
            "tests.test_release_ci",
            "tools/package_release.py",
            "sha256sum -c",
        ):
            self.assertIn(needle, text, f"release.yml missing {needle!r}")


if __name__ == "__main__":
    unittest.main()
