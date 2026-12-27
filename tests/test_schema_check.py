"""JSON Schema checks for the bundled knowledge files and the schema-check command."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from contract_intelligence.schema_check import resolve_schema, validate_against_path, validate_document, validate_instance
from contract_intelligence.validation import load_json_file_strict

ROOT = Path(__file__).resolve().parents[1]


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "contract_intelligence.cli", *map(str, args)],
        cwd=ROOT, capture_output=True, text=True,
    )


class BundledDataSchemaTests(unittest.TestCase):
    def test_eval_cases_match_their_schema(self):
        cases = load_json_file_strict(ROOT / "knowledge" / "agents" / "evals" / "cases.json")
        failures = {case["id"]: validate_document(case, "eval-case")["errors"] for case in cases}
        failures = {key: value for key, value in failures.items() if value}
        self.assertEqual(failures, {})
        self.assertGreaterEqual(len(cases), 40)

    def test_knowledge_files_match_their_schemas(self):
        checks = (
            ("knowledge/authorities/source-index.json", "source.schema.json"),
            ("knowledge/authorities/rules.json", "rule.schema.json"),
            ("knowledge/workflows/profiles.json", "workflow-profile.schema.json"),
        )
        for relative, schema in checks:
            items = load_json_file_strict(ROOT / relative)
            for index, item in enumerate(items):
                with self.subTest(relative=relative, index=index):
                    self.assertEqual(validate_document(item, schema)["errors"], [])
        playbook = load_json_file_strict(ROOT / "knowledge" / "clauses" / "playbook.json")
        entries = playbook["entries"] if isinstance(playbook, dict) else playbook
        for index, entry in enumerate(entries):
            with self.subTest(playbook=index):
                self.assertEqual(validate_document(entry, "playbook-entry.schema.json")["errors"], [])

    def test_valid_matter_request_example(self):
        request = load_json_file_strict(ROOT / "examples" / "worked-example" / "matter-request.json")
        self.assertEqual(validate_document(request, "matter-request")["status"], "valid")


class SchemaErrorTests(unittest.TestCase):
    def setUp(self):
        self.cases = load_json_file_strict(ROOT / "knowledge" / "agents" / "evals" / "cases.json")
        self.case = copy.deepcopy(self.cases[0])

    def test_reports_missing_and_unexpected_keys(self):
        self.case.pop("description")
        self.case["extra"] = True
        errors = validate_document(self.case, "eval-case")["errors"]
        self.assertIn("$: missing required key description", errors)
        self.assertIn("$: unexpected key extra", errors)

    def test_reports_nested_finding_errors(self):
        self.case["expected"]["findings"][0].pop("status")
        self.case["expected"]["findings"][0]["risk_levels"] = ["R9"]
        errors = validate_document(self.case, "eval-case")["errors"]
        self.assertTrue(any(error.startswith("$.expected.findings[0]") for error in errors), errors)
        self.assertIn("$.expected.findings[0]: missing required key status", errors)
        self.assertTrue(any("risk_levels" in error and "R0" in error for error in errors), errors)

    def test_follows_file_and_definition_refs(self):
        self.case["request"].pop("documents", None)
        errors = validate_document(self.case, "eval-case")["errors"]
        self.assertTrue(any(error.startswith("$.request") and "documents" in error for error in errors), errors)
        provider = {
            "schema_version": 1, "mode": "offline",
            "roles": {"orchestrator": {"provider": "openai", "model": "synthetic-model"}},
        }
        self.assertEqual(validate_document(provider, "provider-config")["status"], "valid")
        provider["roles"]["orchestrator"]["provider"] = "unknown"
        errors = validate_document(provider, "provider-config")["errors"]
        self.assertTrue(any(error.startswith("$.roles.orchestrator.provider") for error in errors), errors)

    def test_resolve_schema_accepts_names_and_paths(self):
        self.assertEqual(resolve_schema("eval-case").name, "eval-case.schema.json")
        self.assertEqual(resolve_schema("eval-case.schema.json").name, "eval-case.schema.json")
        path = resolve_schema(ROOT / "schemas" / "matter-request.schema.json")
        self.assertEqual(validate_against_path({}, path)["status"], "invalid")
        with self.assertRaisesRegex(ValueError, "schema"):
            resolve_schema("not-a-schema")

    def test_validate_instance_requires_object_schema(self):
        document = {"a": 1}
        self.assertEqual(validate_instance(document, {"type": "object"}), [])
        self.assertTrue(validate_instance(document, {"type": "array"}))


class SchemaCheckCliTests(unittest.TestCase):
    def test_valid_and_invalid_exit_codes(self):
        valid = run_cli("schema-check", "eval-case", ROOT / "knowledge" / "agents" / "evals" / "cases.json", "--each")
        self.assertEqual(valid.returncode, 0, valid.stderr)
        report = json.loads(valid.stdout)
        self.assertEqual(report["status"], "valid")
        self.assertEqual(report["record_count"], 64)
        self.assertEqual(report["errors"], [])

        with tempfile.TemporaryDirectory() as tmp:
            record = Path(tmp) / "record.json"
            record.write_text(json.dumps({"matter_id": "SYN-1"}), encoding="utf-8")
            invalid = run_cli("schema-check", "matter-request", record)
            self.assertEqual(invalid.returncode, 1)
            data = json.loads(invalid.stdout)
            self.assertEqual(data["status"], "invalid")
            self.assertTrue(any("missing required key" in error for error in data["errors"]))
            self.assertFalse(data["structural_only"] is False)

    def test_each_requires_a_list_and_unknown_schema_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            record = Path(tmp) / "record.json"
            record.write_text(json.dumps({"matter_id": "SYN-1"}), encoding="utf-8")
            bad = run_cli("schema-check", "matter-request", record, "--each")
            self.assertEqual(bad.returncode, 2)
            self.assertIn("non-empty JSON list", bad.stderr)
        missing = run_cli("schema-check", "not-a-schema", ROOT / "examples" / "worked-example" / "matter-request.json")
        self.assertEqual(missing.returncode, 2)
        self.assertIn("schema", missing.stderr)


if __name__ == "__main__":
    unittest.main()
