import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from contract_intelligence.package_validation import (
    check_reference_bundle_sync,
    reference_bundle_managed_files,
    validate_package,
)

ROOT = Path(__file__).resolve().parents[1]


def make_mini_tree(base: Path) -> Path:
    """Create a minimal canonical tree and a matching reference bundle."""
    files = {
        "knowledge/agents/registry.json": '{"roles": []}\n',
        "knowledge/agents/ISSUE_KEYS.md": "evidence.missing\n",
        "knowledge/agents/PROTOCOL.md": "# Protocol\n",
        "knowledge/agents/evals/cases.json": "[]\n",
        "knowledge/agents/evals/holdout_cases.json": "[]\n",
        "knowledge/agents/evals/HUMAN_RUBRIC.md": "# Human rubric\n",
        "knowledge/agents/prompts/contract-ingestion.md": "# Role\n",
        "knowledge/authorities/source-index.json": "[]\n",
        "knowledge/authorities/rules.json": "[]\n",
        "knowledge/authorities/conflicts.json": "{}\n",
        "knowledge/clauses/playbook.json": "{\"entries\": []}\n",
        "knowledge/clauses/fallback-positions.json": "{}\n",
        "knowledge/workflows/profiles.json": "[]\n",
        "knowledge/workflows/stages.json": "[]\n",
        "schemas/handoff.schema.json": '{"type": "object"}\n',
    }
    for rel, text in files.items():
        path = base / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        bundle_path = base / "contract_intelligence" / "reference" / rel
        bundle_path.parent.mkdir(parents=True, exist_ok=True)
        bundle_path.write_text(text, encoding="utf-8")
    return base


class ReferenceBundleSyncTests(unittest.TestCase):
    def test_repository_bundle_matches_canonical_files(self):
        self.assertEqual(check_reference_bundle_sync(ROOT), [])
        self.assertEqual(validate_package(ROOT)["status"], "ok", validate_package(ROOT)["errors"])

    def test_modified_bundle_file_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_mini_tree(Path(tmp))
            self.assertEqual(check_reference_bundle_sync(root), [])
            target = root / "contract_intelligence/reference/knowledge/agents/registry.json"
            target.write_text('{"roles": ["drift"]}\n', encoding="utf-8")
            errors = check_reference_bundle_sync(root)
            self.assertTrue(any("differs from canonical" in e and "registry.json" in e for e in errors))

    def test_modified_canonical_file_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_mini_tree(Path(tmp))
            canonical = root / "schemas/handoff.schema.json"
            canonical.write_text('{"type": "array"}\n', encoding="utf-8")
            errors = check_reference_bundle_sync(root)
            self.assertTrue(any("differs from canonical" in e and "handoff.schema.json" in e for e in errors))

    def test_missing_and_extra_bundle_files_are_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_mini_tree(Path(tmp))
            (root / "contract_intelligence/reference/knowledge/agents/prompts/contract-ingestion.md").unlink()
            extra = root / "contract_intelligence/reference/schemas/stale.json"
            extra.write_text("{}\n", encoding="utf-8")
            errors = check_reference_bundle_sync(root)
            self.assertTrue(any("missing canonical file" in e and "prompts/contract-ingestion.md" in e for e in errors))
            self.assertTrue(any("unmanaged extra file" in e and "stale.json" in e for e in errors))

    def test_sync_tool_repairs_drift_and_check_mode_reports_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_mini_tree(Path(tmp))
            (root / "contract_intelligence/reference/knowledge/agents/registry.json").write_text("drift\n", encoding="utf-8")
            tool = ROOT / "tools" / "sync_reference_bundle.py"
            report = subprocess.run(
                [sys.executable, str(tool), "--root", str(root), "--check"],
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(report.returncode, 1, report.stdout + report.stderr)
            self.assertIn("differs from canonical", report.stdout)
            fixed = subprocess.run(
                [sys.executable, str(tool), "--root", str(root)],
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(fixed.returncode, 0, fixed.stdout + fixed.stderr)
            check = subprocess.run(
                [sys.executable, str(tool), "--root", str(root), "--check"],
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            self.assertIn("passed", check.stdout)

    def test_managed_file_list_covers_registry_cases_prompts_and_schemas(self):
        managed = reference_bundle_managed_files(ROOT)
        self.assertIn("knowledge/agents/registry.json", managed)
        self.assertIn("knowledge/agents/evals/cases.json", managed)
        self.assertTrue(any(rel.startswith("knowledge/agents/prompts/") for rel in managed))
        self.assertTrue(any(rel.startswith("schemas/") for rel in managed))


if __name__ == "__main__":
    unittest.main()
