"""CLI error-path contract: non-zero exit codes and explicit stderr messages."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "contract_intelligence.cli", *map(str, args)],
        cwd=ROOT, capture_output=True, text=True,
    )


class CliErrorTests(unittest.TestCase):
    def test_unknown_subcommand_exits_two(self):
        result = run_cli("not-a-command")
        self.assertEqual(result.returncode, 2)
        self.assertIn("invalid choice", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_missing_workspace_path_argument(self):
        result = run_cli("app")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--data-dir", result.stderr)

    def test_unreadable_workspace_path_reports_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "not-a-directory"
            path.write_text("occupied", encoding="utf-8")
            result = run_cli("app", "--data-dir", path)
        self.assertEqual(result.returncode, 2)
        self.assertTrue(result.stderr.startswith("Error: "), result.stderr)
        self.assertIn("Workspace", result.stderr)

    def test_malformed_as_of_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            rules = Path(tmp) / "rules.json"
            rules.write_text(json.dumps([]), encoding="utf-8")
            for value, expected in (
                ("2026-13-40", "not a valid calendar date"),
                ("22/12/2026", "strict ISO date"),
            ):
                with self.subTest(value=value):
                    result = run_cli("check-currentness", rules, "--as-of", value)
                    self.assertEqual(result.returncode, 2)
                    self.assertTrue(result.stderr.startswith("Error: "), result.stderr)
                    self.assertIn(expected, result.stderr)

    def test_malformed_json_input_reports_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "broken.json"
            source.write_text("{not json", encoding="utf-8")
            result = run_cli("verify-quotes", source)
        self.assertEqual(result.returncode, 2)
        self.assertIn("invalid JSON", result.stderr)


if __name__ == "__main__":
    unittest.main()
