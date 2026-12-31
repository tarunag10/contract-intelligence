import contextlib
import io
import json
import shutil
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from contract_intelligence import (
    authority_currentness,
    chronology,
    cli,
    cross_references,
    providers,
    quote_verifier,
    report_export,
    review_ui,
    trace_log,
)
from contract_intelligence.package_validation import validate_reference_bundle

ROOT = Path(__file__).resolve().parents[1]


def make_payload():
    return {
        "matter_id": "SYN-MATTER-001",
        "findings": [
            {
                "id": "F-001",
                "key": "risk.liability_cap",
                "kind": "issue",
                "status": "unverified",
                "value": "Cap wording <script>alert(1)</script> needs review.",
                "risk_levels": ["R3"],
                "evidence": [{"document_id": "D1", "locator": "quote:cap text"}],
            }
        ],
    }


def run_cli(argv):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(argv)
    return code, out.getvalue(), err.getvalue()


class ReviewFixesTests(unittest.TestCase):
    def test_review_server_requires_token_json_and_loopback_origin(self):
        payload = make_payload()
        with tempfile.TemporaryDirectory() as tmp:
            record_path = Path(tmp) / "record.json"
            server = review_ui.create_server(payload, host="127.0.0.1", port=0, record_path=record_path)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            base = f"http://127.0.0.1:{server.server_address[1]}"
            try:
                with opener.open(base + "/", timeout=5) as response:
                    page = response.read().decode("utf-8")
                self.assertIn(server.review_token, page)
                self.assertIn("X-Review-Token", page)

                body = json.dumps({"finding_id": "F-001", "decision": "reject", "note": "Draft only"}).encode("utf-8")

                def post(headers):
                    request = urllib.request.Request(base + "/decision", data=body, headers=headers, method="POST")
                    try:
                        with opener.open(request, timeout=5) as response:
                            return response.status, json.loads(response.read().decode("utf-8"))
                    except urllib.error.HTTPError as exc:
                        return exc.code, json.loads(exc.read().decode("utf-8"))

                status, data = post({"Content-Type": "application/json"})
                self.assertEqual(status, 403)
                self.assertEqual(data["status"], "forbidden")

                status, data = post({"Content-Type": "text/plain", "X-Review-Token": server.review_token})
                self.assertEqual(status, 415)
                self.assertEqual(data["status"], "invalid")

                status, data = post({
                    "Content-Type": "application/json",
                    "X-Review-Token": server.review_token,
                    "Origin": "https://evil.example",
                })
                self.assertEqual(status, 403)
                self.assertEqual(data["status"], "forbidden")

                self.assertFalse(record_path.exists())
                status, data = post({"Content-Type": "application/json", "X-Review-Token": server.review_token})
                self.assertEqual(status, 200)
                self.assertEqual(data["status"], "recorded")
                self.assertTrue(record_path.exists())
                self.assertEqual(len(server.review_records), 1)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)

    def test_quote_verifier_page_locator_and_pdf_pages(self):
        no_pages = {
            "documents": [{"document_id": "D1", "text": "The cap is GBP 1,000,000."}],
            "findings": [{"evidence": [{"document_id": "D1", "locator": "page:99", "quote": "GBP 1,000,000"}]}],
        }
        result = quote_verifier.verify_quotes(no_pages)
        self.assertEqual(result["status"], "review_required")
        self.assertEqual(result["counts"]["missing"], 1)
        self.assertIn("page metadata", result["citations"][0]["reason"])

        pdf_like = {
            "documents": [{"document_id": "D1", "pages": [{"page": 1, "text": "The cap is GBP 1,000,000."}]}],
            "findings": [{"evidence": [{"document_id": "D1", "locator": "quote:GBP 1,000,000"}]}],
        }
        result = quote_verifier.verify_quotes(pdf_like)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["counts"]["matched_exact"], 1)

        page_ok = {
            "documents": [{"document_id": "D1", "pages": [{"page": 1, "text": "Page one cap."}, {"page": 2, "text": "Page two cap."}]}],
            "findings": [{"evidence": [{"document_id": "D1", "locator": "page:2", "quote": "Page two cap."}]}],
        }
        self.assertEqual(quote_verifier.verify_quotes(page_ok)["counts"]["matched_exact"], 1)

        quote_with_page_words = {
            "documents": [{"document_id": "D1", "text": "See page 3 for details."}],
            "findings": [{"evidence": [{"document_id": "D1", "locator": "quote:See page 3 for details."}]}],
        }
        result = quote_verifier.verify_quotes(quote_with_page_words)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["counts"]["matched_exact"], 1)

    def test_chronology_explicit_supersedes_settles_clause_priority(self):
        payload = {
            "documents": [
                {"document_id": "A1", "type": "amendment", "date": "2026-01-01", "text": "This amendment amends clause 1."},
                {
                    "document_id": "A2",
                    "type": "amendment",
                    "date": "2026-02-01",
                    "supersedes": "A1",
                    "text": "This amendment amends clause 1.",
                },
            ]
        }
        result = chronology.build_chronology(payload)
        self.assertEqual(result["status"], "ok")
        self.assertFalse(any(item["kind"] == "unclear_priority" for item in result["unresolved"]))
        self.assertEqual(result["counts"]["overrides"], 3)

        unclear = {"documents": [
            {"document_id": "A1", "type": "amendment", "date": "2026-01-01", "text": "This amendment amends clause 1."},
            {"document_id": "A2", "type": "amendment", "date": "2026-02-01", "text": "This amendment amends clause 1."},
        ]}
        flagged = chronology.build_chronology(unclear)
        self.assertTrue(any(item["kind"] == "unclear_priority" for item in flagged["unresolved"]))

    def test_cross_reference_prose_is_not_a_definition(self):
        payload = {"documents": [{"document_id": "D1", "text": "Schedule 2 applies to the services.\nSee Schedule 2."}]}
        result = cross_references.resolve_references(payload)
        labels = {node["label"] for node in result["graph"]["nodes"]}
        self.assertNotIn("schedule 2", labels)
        self.assertGreaterEqual(result["counts"]["broken"], 1)
        self.assertEqual(result["counts"]["self_references"], 0)
        self.assertEqual(result["counts"]["circular"], 0)

        heading = {"documents": [{"document_id": "D1", "text": "1. General\nSee Schedule 2.\nSchedule 2: Service Levels"}]}
        result = cross_references.resolve_references(heading)
        self.assertEqual(result["counts"]["resolved"], 1)
        self.assertEqual(result["counts"]["broken"], 0)

    def test_markdown_report_escapes_html(self):
        text = report_export.render_report_markdown(make_payload())
        self.assertNotIn("<script>alert(1)</script>", text)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", text)

    def test_cli_outcomes_flags_and_unknown_trace_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            foreign = base / "foreign.json"
            foreign.write_text(json.dumps({
                "jurisdiction": "England and Wales",
                "documents": [{"document_id": "D1", "text": "Governed by the laws of Singapore."}],
            }), encoding="utf-8")
            code, out, _ = run_cli(["route-cross-border", str(foreign)])
            self.assertEqual(code, 1)
            data = json.loads(out)
            self.assertTrue(data["human_approval_required"])
            self.assertFalse(data["external_action_authorised"])

            bad_config = base / "bad-config.json"
            bad_config.write_text(json.dumps({"schema_version": 1, "mode": "offline", "unknown": 1}), encoding="utf-8")
            code, out, _ = run_cli(["provider-config", str(bad_config)])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(out)["status"], "invalid")

            doc = base / "doc.json"
            doc.write_text(json.dumps({"text": "Clause 1 text.", "document_id": "D1"}), encoding="utf-8")
            code, out, _ = run_cli(["noise-variants", str(doc)])
            self.assertEqual(code, 0)
            variants = json.loads(out)
            self.assertTrue(variants["human_approval_required"])
            self.assertFalse(variants["external_action_authorised"])
            self.assertTrue(variants["draft_only"])

        with self.assertRaises(ValueError):
            trace_log.append_trace(Path(tmp) / "trace.jsonl", {
                "role": "orchestrator", "check": "scope", "sources": [], "runtime_ms": 1, "bogus": "x",
            })

        result = authority_currentness.validate_conflict_map(ROOT / "knowledge/authorities/conflicts.json")
        self.assertTrue(result["human_approval_required"])
        self.assertFalse(result["external_action_authorised"])

        errors = providers.validate_provider_config({
            "schema_version": 1,
            "mode": "offline",
            "providers": {"openai": {"model": "m", "api_key_env": "OPENAI_API_KEY", "api_key": "secret"}},
        })
        self.assertEqual(sum("must not store api_key" in error for error in errors), 1)

    def test_reference_bundle_validator_checks_new_knowledge_files(self):
        self.assertEqual(validate_reference_bundle(ROOT / "contract_intelligence/reference")["status"], "ok")
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "reference"
            shutil.copytree(ROOT / "contract_intelligence/reference", copy)
            (copy / "knowledge/clauses/playbook.json").unlink()
            result = validate_reference_bundle(copy)
            self.assertEqual(result["status"], "failed")
            self.assertTrue(any("playbook" in error for error in result["errors"]))

    def test_ci_wheel_job_uses_clean_commands_and_python_310_fallback(self):
        workflow = (ROOT / ".github/workflows/checks.yml").read_text(encoding="utf-8")
        self.assertIn("validate --reference-bundle", workflow)
        self.assertIn("clean wheel smoke checks passed", workflow)
        self.assertIn("contract-intel fallback-positions", workflow)
        self.assertNotIn('subprocess.run([sys.executable, "-m", "contract_intelligence.cli", "validate"]', workflow)
        release = (ROOT / "tools/package_release.py").read_text(encoding="utf-8")
        self.assertIn("import tomli as tomllib", release)
        self.assertIn('tomli>=2.5.0; python_version < "3.11"', (ROOT / "requirements-dev.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
