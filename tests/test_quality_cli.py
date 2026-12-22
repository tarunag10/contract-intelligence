import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from contract_intelligence import cli

ROOT = Path(__file__).resolve().parents[1]


def run_cli(argv):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(argv)
    return code, out.getvalue(), err.getvalue()


def write_json(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


class QualityCliTests(unittest.TestCase):
    def test_help_lists_new_commands(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            with self.assertRaises(SystemExit) as raised:
                cli.main(["--help"])
        self.assertEqual(raised.exception.code, 0)
        text = stdout.getvalue()
        for name in (
            "verify-quotes", "resolve-references", "resolve-issues", "check-completeness",
            "build-chronology", "fallback-positions", "export-report", "review-ui",
            "apply-review-decision", "provider-config", "source-review-note",
            "check-currentness", "validate-conflicts", "mutation-check", "noise-variants",
            "trace-log-record", "route-cross-border",
        ):
            self.assertIn(name, text)

    def test_evidence_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            matter = write_json(base / "matter.json", {
                "documents": [{
                    "document_id": "D1",
                    "text": "1. Governing law\nThis agreement is governed by the laws of England and Wales.\n2. Notices\nSee clause 3.\n3. Notices\nNotices must be in writing.",
                }],
                "findings": [
                    {
                        "key": "risk.liability_cap",
                        "risk_levels": ["R3"],
                        "evidence": [{"document_id": "D1", "quote": "laws of England and Wales"}],
                    },
                    {
                        "key": "risk.indemnity",
                        "risk_levels": ["R3"],
                        "evidence": [],
                    },
                ],
            })
            code, out, _ = run_cli(["verify-quotes", str(matter)])
            self.assertEqual(code, 0)
            result = json.loads(out)
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["counts"]["matched_exact"], 1)
            self.assertFalse(result["external_action_authorised"])

            code, out, _ = run_cli(["resolve-references", str(matter)])
            self.assertEqual(code, 0)
            self.assertGreaterEqual(json.loads(out)["counts"]["resolved"], 1)

            code, out, _ = run_cli(["resolve-issues", str(matter)])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["counts"]["groups"], 1)

            code, out, _ = run_cli(["check-completeness", str(matter)])
            self.assertEqual(code, 0)
            self.assertGreater(json.loads(out)["counts"]["found"], 0)

            code, out, _ = run_cli(["build-chronology", str(matter)])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["counts"]["documents"], 1)

            foreign = write_json(base / "foreign.json", {
                "jurisdiction": "England and Wales",
                "documents": [{"document_id": "D1", "text": "This agreement is governed by the laws of Singapore."}],
            })
            code, out, _ = run_cli(["route-cross-border", str(foreign)])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["status"], "specialist_review_required")

    def test_fallback_provider_and_mutation_commands(self):
        code, out, _ = run_cli(["fallback-positions"])
        self.assertEqual(code, 0)
        result = json.loads(out)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["count"], 21)
        first = result["clause_ids"][0]
        code, out, _ = run_cli(["fallback-positions", "--clause", first])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["clause_id"], first)

        code, out, _ = run_cli(["provider-config"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["mode"], "offline")
        code, out, _ = run_cli(["provider-config", "--role", "orchestrator"])
        self.assertEqual(code, 0)
        self.assertFalse(json.loads(out)["live"])

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cases = json.loads((ROOT / "knowledge/agents/evals/cases.json").read_text(encoding="utf-8"))
            case_path = write_json(base / "case.json", cases[0])
            draft_path = write_json(base / "draft.json", {
                "status": "BLOCKED_OR_PROVISIONAL",
                "findings": [],
                "checks": [],
                "summary": {"human_approval_required": True, "external_action_authorised": False},
            })
            code, out, _ = run_cli(["mutation-check", str(case_path), str(draft_path)])
            self.assertEqual(code, 0)
            self.assertIn("checked", json.loads(out))

            code, out, _ = run_cli(["noise-variants", str(case_path)])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["counts"]["variants"], 4)

    def test_report_review_trace_and_source_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            payload = write_json(base / "review.json", {
                "matter_id": "M-SYN-1",
                "status": "DRAFT_FOR_SOLICITOR_REVIEW",
                "findings": [{
                    "id": "F1",
                    "key": "risk.liability_cap",
                    "status": "unverified",
                    "value": "Draft finding for review.",
                    "evidence": [{"document_id": "D1", "quote": "The cap is GBP 1,000,000."}],
                }],
                "summary": {"status": "DRAFT_FOR_SOLICITOR_REVIEW"},
            })
            out_file = base / "memo.json"
            code, _, _ = run_cli(["export-report", str(payload), str(out_file), "--format", "json"])
            self.assertEqual(code, 0)
            report = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertTrue(report["human_approval_required"])
            self.assertFalse(report["external_action_authorised"])

            code, out, _ = run_cli(["review-ui", str(payload), "--html"])
            self.assertEqual(code, 0)
            self.assertIn("Draft finding for review", out)

            record_path = base / "decision.json"
            code, _, _ = run_cli([
                "apply-review-decision", str(payload), "--finding-id", "F1",
                "--decision", "needs_more_facts", "--note", "Need the signed schedule.",
                "--output", str(record_path),
            ])
            self.assertEqual(code, 0)
            record = json.loads(record_path.read_text(encoding="utf-8"))
            self.assertEqual(record["decision"], "needs_more_facts")
            self.assertTrue(record["human_approval_required"])
            self.assertFalse(record["external_action_authorised"])

            trace_path = base / "trace.jsonl"
            code, out, _ = run_cli([
                "trace-log-record", str(trace_path), "--role", "orchestrator",
                "--check", "scope", "--source", "D1:line:1", "--runtime-ms", "12.5",
                "--model", "mock", "--prompt-tokens", "10", "--completion-tokens", "5",
            ])
            self.assertEqual(code, 0)
            entry = json.loads(out)
            self.assertIsNone(entry["estimated_cost"])
            self.assertTrue(trace_path.read_text(encoding="utf-8").strip().startswith("{"))

            rules = json.loads((ROOT / "knowledge/authorities/rules.json").read_text(encoding="utf-8"))
            rules_list = rules if isinstance(rules, list) else rules.get("rules", [])
            source_id = next((r.get("source_id") for r in rules_list if isinstance(r, dict) and r.get("source_id")), None)
            self.assertIsNotNone(source_id)
            changes = write_json(base / "changes.json", {
                "changes": [{"source_id": source_id, "reason": "test change candidate"}],
            })
            note_path = base / "note.json"
            code, _, _ = run_cli(["source-review-note", str(changes), str(note_path)])
            self.assertEqual(code, 0)
            note = json.loads(note_path.read_text(encoding="utf-8"))
            self.assertEqual(note["status"], "draft_review_note")
            self.assertFalse(note["canonical_knowledge_modified"])

            rules_file = write_json(base / "rules.json", [{
                "id": "R1", "jurisdiction": "England and Wales", "checked_on": "2026-01-01",
                "effective_from": "2025-01-01", "effective_to": "2030-01-01", "status": "verified",
            }])
            code, out, _ = run_cli([
                "check-currentness", str(rules_file), "--as-of", "2026-12-22", "--today", "2026-12-22",
            ])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["counts"]["in_force"], 1)

            code, out, _ = run_cli(["validate-conflicts"])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["status"], "ok")


if __name__ == "__main__":
    unittest.main()
