import copy
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from contract_intelligence import fallback_positions, providers, report_export, review_ui, trace_log

ROOT = Path(__file__).resolve().parents[1]


def sample_payload():
    return {
        "matter_id": "SYN-MATTER-001",
        "scope": "review",
        "status": "BLOCKED_OR_PROVISIONAL",
        "summary": {
            "status": "BLOCKED_OR_PROVISIONAL",
            "human_approval_required": True,
            "external_action_authorised": False,
        },
        "findings": [
            {
                "id": "F-001",
                "key": "risk.liability_cap",
                "kind": "issue",
                "status": "unverified",
                "value": "Cap wording needs review <script>alert(1)</script>.",
                "risk_levels": ["R3"],
                "evidence": [
                    {"document_id": "D1", "locator": "quote:The liability cap is two times fees."}
                ],
                "authorities": [
                    {
                        "url": "https://example.invalid/source",
                        "pinpoint": "para 1",
                        "jurisdiction": "England and Wales",
                        "checked_on": "2026-01-01",
                        "status": "unverified",
                    }
                ],
            }
        ],
        "handoffs": [
            {
                "agent_id": "clause-analysis",
                "findings": [
                    {
                        "id": "F-002",
                        "key": "clause.ambiguity",
                        "kind": "issue",
                        "status": "missing",
                        "value": "Governing law clause was not found.",
                        "risk_levels": ["R3"],
                        "evidence": [{"document_id": "D1", "locator": "document"}],
                        "authorities": [],
                    }
                ],
                "actions": [
                    {"key": "qa.review", "action": "Ask a solicitor to confirm the governing law clause.", "owner": None, "deadline": None}
                ],
            }
        ],
        "changes": [
            {
                "id": "CH-001",
                "document_id": "D1",
                "clause": "5.2",
                "locator": "quote:The liability cap is two times fees.",
                "original": "The liability cap is two times fees.",
                "proposed": "Draft wording: the liability cap is [amount] with agreed carve-outs.",
                "reason": "Cap wording is unclear.",
                "status": "draft",
            }
        ],
        "actions": [
            {"key": "solicitor.review", "action": "Qualified solicitor to review the draft memo.", "owner": "solicitor", "deadline": "2026-12-31"}
        ],
    }


class FallbackPositionsTests(unittest.TestCase):
    def test_default_positions_cover_every_playbook_clause(self):
        data = fallback_positions.load_fallback_positions()
        playbook = json.loads((ROOT / "knowledge/clauses/playbook.json").read_text(encoding="utf-8"))
        playbook_ids = {entry["clause_id"] for entry in playbook["entries"]}
        entries = data["entries"]
        self.assertEqual({entry["clause_id"] for entry in entries}, playbook_ids)
        self.assertEqual(len(entries), len(playbook_ids))
        self.assertGreaterEqual(len(entries), 21)
        for entry in entries:
            for field in fallback_positions.REQUIRED_FIELDS:
                self.assertTrue(isinstance(entry[field], str) and entry[field].strip(), field)
            self.assertEqual(entry["review_status"], "unverified_at_point_of_use")
            self.assertIn("Commercial preference", entry["rationale"])
            self.assertIn("Legal requirement", entry["rationale"])
        self.assertEqual(fallback_positions.validate_fallback_positions(data), [])

    def test_lookup_returns_draft_flags(self):
        found = fallback_positions.lookup_fallback("PB-LIAB-CAP")
        self.assertEqual(found["clause_id"], "PB-LIAB-CAP")
        self.assertTrue(found["human_approval_required"])
        self.assertFalse(found["external_action_authorised"])
        self.assertTrue(found["draft_only"])
        with self.assertRaises(ValueError):
            fallback_positions.lookup_fallback("PB-NOT-REAL")
        with self.assertRaises(ValueError):
            fallback_positions.lookup_fallback("")

    def test_summary_is_cli_ready(self):
        summary = fallback_positions.fallback_summary()
        self.assertEqual(summary["status"], "ok")
        self.assertEqual(summary["count"], 21)
        self.assertIn("PB-CONFIDENTIALITY", summary["clause_ids"])
        self.assertTrue(summary["human_approval_required"])
        self.assertFalse(summary["external_action_authorised"])
        self.assertTrue(summary["draft_only"])
        json.dumps(summary)

    def test_validation_detects_missing_duplicate_bad_status_and_empty_field(self):
        data = fallback_positions.load_fallback_positions()
        missing = {"entries": copy.deepcopy(data["entries"][1:])}
        errors = fallback_positions.validate_fallback_positions(missing)
        self.assertTrue(any("not covered" in e and data["entries"][0]["clause_id"] in e for e in errors))

        duplicate = {"entries": copy.deepcopy(data["entries"])}
        duplicate["entries"].append(copy.deepcopy(data["entries"][0]))
        errors = fallback_positions.validate_fallback_positions(duplicate)
        self.assertTrue(any("duplicate clause_id" in e for e in errors))

        bad_status = {"entries": copy.deepcopy(data["entries"])}
        bad_status["entries"][0]["review_status"] = "approved"
        errors = fallback_positions.validate_fallback_positions(bad_status)
        self.assertTrue(any("review_status" in e for e in errors))

        empty = {"entries": copy.deepcopy(data["entries"])}
        empty["entries"][0]["preferred"] = "   "
        errors = fallback_positions.validate_fallback_positions(empty)
        self.assertTrue(any("preferred" in e for e in errors))

        unknown = {"entries": copy.deepcopy(data["entries"])}
        unknown["entries"][0]["extra"] = "x"
        errors = fallback_positions.validate_fallback_positions(unknown)
        self.assertTrue(any("unknown key" in e for e in errors))

        unknown_clause = {"entries": copy.deepcopy(data["entries"])}
        unknown_clause["entries"][0]["clause_id"] = "PB-UNKNOWN"
        errors = fallback_positions.validate_fallback_positions(unknown_clause)
        self.assertTrue(any("not in the playbook" in e for e in errors))
        self.assertTrue(any("not covered" in e for e in errors))

        self.assertTrue(fallback_positions.validate_fallback_positions({"entries": []}))
        self.assertTrue(fallback_positions.validate_fallback_positions([]))


class ReportExportTests(unittest.TestCase):
    def test_exports_all_formats_with_draft_flags_and_escaping(self):
        payload = sample_payload()
        with tempfile.TemporaryDirectory() as tmp:
            tmpdir = Path(tmp)
            html_path = report_export.export_report(payload, tmpdir / "memo.html", "html")
            md_path = report_export.export_report(payload, tmpdir / "memo.md", "md")
            json_path = report_export.export_report(payload, tmpdir / "memo.json", "json")
            docx_path = report_export.export_report(payload, tmpdir / "memo.docx", "docx")
            for path in (html_path, md_path, json_path, docx_path):
                self.assertTrue(path.is_file(), path)
                self.assertGreater(path.stat().st_size, 0)

            html_text = html_path.read_text(encoding="utf-8")
            self.assertIn("human_approval_required: true", html_text)
            self.assertIn("external_action_authorised: false", html_text)
            self.assertIn("draft_only: true", html_text)
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html_text)
            self.assertNotIn("<script>alert(1)</script>", html_text)
            self.assertIn("Draft contract review memo", html_text)
            self.assertIn("Proposed changes and redline", html_text)
            self.assertIn("clause-analysis", html_text)

            md_text = md_path.read_text(encoding="utf-8")
            self.assertIn("# Draft contract review memo", md_text)
            self.assertIn("human_approval_required: true", md_text)
            self.assertIn("| CH-001 | D1 | 5.2 |", md_text)
            self.assertIn("Governing law clause was not found.", md_text)

            data = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(data["report_type"], "contract-intelligence-draft-review-memo")
            self.assertTrue(data["human_approval_required"])
            self.assertFalse(data["external_action_authorised"])
            self.assertTrue(data["draft_only"])
            self.assertTrue(data["summary"]["human_approval_required"])
            self.assertFalse(data["summary"]["external_action_authorised"])
            self.assertEqual(len(data["missing_evidence_and_unresolved"]), 2)

            try:
                import docx  # noqa: F401
            except ImportError:
                self.fail("python-docx is listed in requirements-dev and should be installed")
            document = docx.Document(str(docx_path))
            doc_text = "\n".join(p.text for p in document.paragraphs)
            self.assertIn("Draft contract review memo", doc_text)
            self.assertIn("human_approval_required: true", doc_text)
            self.assertIn("external_action_authorised: false", doc_text)
            self.assertGreaterEqual(len(document.tables), 2)

            self.assertFalse(payload.get("draft_only", False))
            self.assertNotIn("human_approval_required", payload)

    def test_refuses_overwrite_input_collision_and_bad_format(self):
        payload = sample_payload()
        with tempfile.TemporaryDirectory() as tmp:
            tmpdir = Path(tmp)
            source = tmpdir / "input.json"
            source.write_text(json.dumps(payload), encoding="utf-8")
            out = report_export.export_report_file(source, tmpdir / "memo.md", "md")
            self.assertTrue(out.is_file())
            with self.assertRaises(FileExistsError):
                report_export.export_report(payload, out, "md")
            with self.assertRaises(ValueError):
                report_export.export_report_file(source, source, "json")
            with self.assertRaises(ValueError):
                report_export.export_report(payload, tmpdir / "memo.pdf", "pdf")
            with self.assertRaises(ValueError):
                report_export.export_report(["not", "an", "object"], tmpdir / "bad.json", "json")
            self.assertTrue(source.is_file())


class ReviewUiTests(unittest.TestCase):
    def test_html_escapes_findings_and_shows_controls(self):
        page = review_ui.build_review_html(sample_payload())
        self.assertIn("approve_draft", page)
        self.assertIn("reject", page)
        self.assertIn("needs_more_facts", page)
        self.assertIn("F-001", page)
        self.assertIn("F-002", page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("The liability cap is two times fees.", page)
        self.assertIn("human_approval_required: true", page)
        self.assertIn("external_action_authorised: false", page)
        self.assertIn("draft_only: true", page)

    def test_apply_and_write_review_record(self):
        payload = sample_payload()
        record = review_ui.apply_review_decision(payload, "F-001", "needs_more_facts", note="Need the signed schedule.", reviewer="Reviewer A")
        self.assertEqual(record["finding_id"], "F-001")
        self.assertEqual(record["decision"], "needs_more_facts")
        self.assertEqual(record["note"], "Need the signed schedule.")
        self.assertEqual(record["reviewer"], "Reviewer A")
        self.assertTrue(record["human_approval_required"])
        self.assertFalse(record["external_action_authorised"])
        self.assertTrue(record["draft_only"])
        self.assertEqual(record["finding_snapshot"]["key"], "risk.liability_cap")
        json.dumps(record)

        with self.assertRaises(ValueError):
            review_ui.apply_review_decision(payload, "F-001", "approve_signature")
        with self.assertRaises(ValueError):
            review_ui.apply_review_decision(payload, "F-999", "reject")
        with self.assertRaises(ValueError):
            review_ui.apply_review_decision(payload, "F-001", "reject", reviewer="")
        with self.assertRaises(ValueError):
            review_ui.apply_review_decision([], "F-001", "reject")

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "review-record.json"
            written = review_ui.write_review_record(path, record)
            self.assertEqual(written, path)
            loaded = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(loaded["decision"], "needs_more_facts")
            self.assertFalse(loaded["external_action_authorised"])
            with self.assertRaises(FileExistsError):
                review_ui.write_review_record(path, record)
            with self.assertRaises(ValueError):
                review_ui.write_review_record(Path(tmp) / "bad.json", {**record, "external_action_authorised": True})
            with self.assertRaises(ValueError):
                review_ui.write_review_record(Path(tmp) / "bad2.json", {**record, "decision": "sign"})

    def test_server_round_trip_is_local_and_draft_only(self):
        payload = sample_payload()
        with tempfile.TemporaryDirectory() as tmp:
            record_path = Path(tmp) / "ui-record.json"
            server = review_ui.create_server(payload, host="127.0.0.1", port=0, record_path=record_path)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            base = f"http://127.0.0.1:{server.server_address[1]}"
            try:
                with opener.open(base + "/", timeout=5) as response:
                    self.assertEqual(response.status, 200)
                    page = response.read().decode("utf-8")
                self.assertIn("approve_draft", page)
                self.assertIn("F-001", page)

                body = json.dumps({"finding_id": "F-001", "decision": "approve_draft", "note": "Draft noted."}).encode("utf-8")
                request = urllib.request.Request(
                    base + "/decision",
                    data=body,
                    headers={"Content-Type": "application/json", "X-Review-Token": server.review_token},
                    method="POST",
                )
                with opener.open(request, timeout=5) as response:
                    self.assertEqual(response.status, 200)
                    result = json.loads(response.read().decode("utf-8"))
                self.assertEqual(result["status"], "recorded")
                self.assertEqual(result["record"]["decision"], "approve_draft")
                self.assertFalse(result["external_action_authorised"])
                self.assertTrue(result["human_approval_required"])
                self.assertTrue(result["draft_only"])
                self.assertTrue(record_path.is_file())
                saved = json.loads(record_path.read_text(encoding="utf-8"))
                self.assertEqual(saved["decision"], "approve_draft")
                self.assertEqual(len(server.review_records), 1)

                bad_body = json.dumps({"finding_id": "F-001", "decision": "sign_now"}).encode("utf-8")
                bad_request = urllib.request.Request(
                    base + "/decision",
                    data=bad_body,
                    headers={"Content-Type": "application/json", "X-Review-Token": server.review_token},
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as caught:
                    opener.open(bad_request, timeout=5)
                self.assertEqual(caught.exception.code, 400)
                error_data = json.loads(caught.exception.read().decode("utf-8"))
                self.assertEqual(error_data["status"], "invalid")
                self.assertEqual(len(server.review_records), 1)

                with self.assertRaises(urllib.error.HTTPError) as missing:
                    opener.open(base + "/missing", timeout=5)
                self.assertEqual(missing.exception.code, 404)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)

    def test_non_loopback_host_is_refused(self):
        payload = sample_payload()
        for host in ("0.0.0.0", "192.168.1.10", "example.com", "::"):
            with self.assertRaises(ValueError, msg=host):
                review_ui.create_server(payload, host=host, port=0)
        with self.assertRaises(ValueError):
            review_ui.create_server(payload, host="127.0.0.1", port=-1)
        with self.assertRaises(ValueError):
            review_ui.create_server("not-an-object", host="127.0.0.1", port=0)


class TraceLogTests(unittest.TestCase):
    def test_append_trace_writes_jsonl_and_preserves_previous_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "logs" / "trace.jsonl"
            entry = {
                "role": "clause-analysis",
                "check": "definitions",
                "sources": ["D1", "quote:abc"],
                "runtime_ms": 12.5,
                "prompt_tokens": 100,
                "completion_tokens": 20,
                "model": "mock",
            }
            saved = trace_log.append_trace(path, entry)
            self.assertEqual(saved["role"], "clause-analysis")
            self.assertEqual(saved, entry)
            trace_log.append_trace(path, {**entry, "check": "ambiguity_conflict"})
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 2)
            self.assertEqual(json.loads(lines[0])["check"], "definitions")
            self.assertEqual(json.loads(lines[1])["check"], "ambiguity_conflict")
            loaded = trace_log.read_trace(path)
            self.assertEqual(len(loaded), 2)
            self.assertEqual(loaded[1]["runtime_ms"], 12.5)

            logger = trace_log.TraceLogger(Path(tmp) / "trace2.jsonl")
            logger.record("independent-qa", "coverage", ["D1"], 3, prompt_tokens=0, completion_tokens=0)
            recorded = trace_log.read_trace(Path(tmp) / "trace2.jsonl")
            self.assertEqual(recorded[0]["check"], "coverage")
            self.assertEqual(recorded[0]["sources"], ["D1"])

    def test_invalid_entries_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trace.jsonl"
            valid = {"role": "clause-analysis", "check": "definitions", "sources": ["D1"], "runtime_ms": 1}
            bad_entries = [
                {"check": "definitions", "sources": ["D1"], "runtime_ms": 1},
                {**valid, "role": ""},
                {**valid, "check": 3},
                {**valid, "sources": "D1"},
                {**valid, "sources": ["D1", ""]},
                {**valid, "runtime_ms": -1},
                {**valid, "runtime_ms": True},
                {**valid, "runtime_ms": float("nan")},
                {**valid, "prompt_tokens": -1},
                {**valid, "completion_tokens": 1.5},
                {**valid, "total_tokens": True},
                {**valid, "estimated_cost": -0.01},
                {**valid, "note": 5},
            ]
            for bad in bad_entries:
                with self.assertRaises(ValueError, msg=repr(bad)):
                    trace_log.append_trace(path, bad)
            self.assertFalse(path.exists())
            with self.assertRaises(ValueError):
                trace_log.append_trace(path, ["not", "an", "object"])

    def test_estimate_cost_uses_only_supplied_rates(self):
        self.assertIsNone(trace_log.estimate_cost("gpt-test", 1000, 500))
        self.assertIsNone(trace_log.estimate_cost("gpt-test", 1000, 500, {"input_per_1k": 0.01}))
        flat = trace_log.estimate_cost("gpt-test", 1000, 500, {"input_per_1k": 0.01, "output_per_1k": 0.02})
        self.assertAlmostEqual(flat, 0.02)
        per_million = trace_log.estimate_cost(
            "gpt-test", 1000, 500, {"prompt_per_1m": 10.0, "completion_per_1m": 20.0}
        )
        self.assertAlmostEqual(per_million, 0.02)
        model_rates = trace_log.estimate_cost(
            "gpt-test", 2000, 1000, {"gpt-test": {"prompt_per_1k": 1.0, "completion_per_1k": 2.0}}
        )
        self.assertAlmostEqual(model_rates, 4.0)
        self.assertIsNone(
            trace_log.estimate_cost("other-model", 1000, 500, {"gpt-test": {"prompt_per_1k": 1.0, "completion_per_1k": 2.0}})
        )
        with self.assertRaises(ValueError):
            trace_log.estimate_cost("gpt-test", -1, 10, {"input_per_1k": 0.01, "output_per_1k": 0.02})
        with self.assertRaises(ValueError):
            trace_log.estimate_cost("gpt-test", 10, 10, {"input_per_1k": -0.01, "output_per_1k": 0.02})
        with self.assertRaises(ValueError):
            trace_log.estimate_cost("", 10, 10)


class ProviderConfigTests(unittest.TestCase):
    def test_schema_file_is_valid_and_lists_modes(self):
        schema = json.loads((ROOT / "schemas/provider-config.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(schema["properties"]["mode"]["enum"], ["offline", "openai", "anthropic", "gemini"])
        self.assertEqual(schema["properties"]["schema_version"]["const"], 1)
        self.assertIn("roles", schema["properties"])
        self.assertEqual(set(schema["$defs"]["provider"]["required"]), {"model", "api_key_env"})

    def test_offline_default_and_role_resolution(self):
        config = providers.load_provider_config()
        self.assertEqual(config["mode"], "offline")
        self.assertEqual(config["schema_version"], 1)
        self.assertEqual(providers.validate_provider_config(config), [])
        self.assertEqual(providers.resolve_provider(None, "clause-analysis")["provider"], "offline")
        resolved = providers.resolve_provider(config, "risk-allocation")
        self.assertFalse(resolved["live"])
        self.assertEqual(resolved["model"], "offline")
        self.assertTrue(resolved["human_approval_required"])
        self.assertFalse(resolved["external_action_authorised"])
        self.assertNotIn("api_key", resolved)
        summary = providers.provider_config_summary(config)
        self.assertEqual(summary["status"], "ok")
        self.assertEqual(summary["mode"], "offline")
        with self.assertRaises(ValueError):
            providers.resolve_provider(config, "not-a-role")

    def test_valid_live_config_and_load_from_file(self):
        config = {
            "schema_version": 1,
            "mode": "openai",
            "approval": {"live_calls_approved": True, "max_calls": 3},
            "providers": {"openai": {"model": "gpt-test", "api_key_env": "OPENAI_API_KEY"}},
            "roles": {
                "clause-analysis": {"provider": "openai", "model": "gpt-test", "max_output_tokens": 1000}
            },
        }
        self.assertEqual(providers.validate_provider_config(config), [])
        resolved = providers.resolve_provider(config, "clause-analysis")
        self.assertTrue(resolved["live"])
        self.assertEqual(resolved["provider"], "openai")
        self.assertEqual(resolved["model"], "gpt-test")
        self.assertEqual(resolved["api_key_env"], "OPENAI_API_KEY")
        self.assertEqual(resolved["max_calls"], 3)
        self.assertNotIn("api_key", resolved)
        self.assertFalse(resolved["external_action_authorised"])
        inherited = providers.resolve_provider(config, "dispute-route")
        self.assertEqual(inherited["provider"], "openai")
        self.assertEqual(inherited["model"], "gpt-test")

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "providers.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            loaded = providers.load_provider_config(path)
            self.assertEqual(loaded["mode"], "openai")
            bad = Path(tmp) / "bad.json"
            bad.write_text(json.dumps({"schema_version": 1, "mode": "openai"}), encoding="utf-8")
            with self.assertRaises(ValueError):
                providers.load_provider_config(bad)

    def test_invalid_configs_are_rejected(self):
        valid_live = {
            "schema_version": 1,
            "mode": "openai",
            "approval": {"live_calls_approved": True, "max_calls": 3},
            "providers": {"openai": {"model": "gpt-test", "api_key_env": "OPENAI_API_KEY"}},
            "roles": {},
        }
        cases = [
            {**valid_live, "unexpected": 1},
            {**valid_live, "mode": "local-model"},
            {**valid_live, "schema_version": 2},
            {**valid_live, "schema_version": True},
            {**valid_live, "roles": {"not-a-role": {"provider": "offline", "model": "offline"}}},
            {**valid_live, "providers": {"mystery": {"model": "m", "api_key_env": "M_KEY"}}},
            {**valid_live, "providers": {"openai": {"model": "gpt-test", "api_key_env": "sk-secret-value"}}},
            {**valid_live, "providers": {"openai": {"model": "gpt-test", "api_key": "sk-secret-value"}}},
            {**valid_live, "providers": {"openai": {"model": "gpt-test", "api_key_env": "OPENAI_API_KEY", "extra": "x"}}},
            {**valid_live, "providers": {"openai": {"model": "gpt-test", "api_key_env": "OPENAI_API_KEY", "base_url": "https://user:pass@example.invalid"}}},
            {**valid_live, "roles": {"clause-analysis": {"provider": "openai", "model": "gpt-test", "api_key": "sk-secret"}}},
            {**valid_live, "roles": {"clause-analysis": {"provider": "offline", "model": "offline", "max_output_tokens": 0}}},
            {**valid_live, "roles": {"clause-analysis": {"provider": "anthropic", "model": "claude-test"}}},
            {"schema_version": 1, "mode": "openai", "providers": {"openai": {"model": "gpt-test", "api_key_env": "OPENAI_API_KEY"}}},
            {
                "schema_version": 1,
                "mode": "openai",
                "approval": {"live_calls_approved": False, "max_calls": 3},
                "providers": {"openai": {"model": "gpt-test", "api_key_env": "OPENAI_API_KEY"}},
            },
            {
                "schema_version": 1,
                "mode": "openai",
                "approval": {"live_calls_approved": True},
                "providers": {"openai": {"model": "gpt-test", "api_key_env": "OPENAI_API_KEY"}},
            },
            {
                "schema_version": 1,
                "mode": "offline",
                "roles": {"clause-analysis": {"provider": "openai", "model": "gpt-test"}},
            },
            {
                "schema_version": 1,
                "mode": "openai",
                "approval": {"live_calls_approved": True, "max_calls": 3},
                "providers": {"openai": {"model": "gpt-test", "api_key_env": "OPENAI_API_KEY"}},
                "roles": {"clause-analysis": {"provider": "anthropic", "model": "claude-test"}},
            },
        ]
        for index, config in enumerate(cases):
            with self.assertRaises(ValueError, msg=f"case {index}: {config}") if False else self.subTest(case=index):
                errors = providers.validate_provider_config(config)
                self.assertTrue(errors, f"case {index} should be invalid")
                if index == 0:
                    with self.assertRaises(ValueError):
                        providers.resolve_provider(config, "clause-analysis")

        duplicate_text = (
            '{"schema_version":1,"mode":"offline","roles":{'
            '"clause-analysis":{"provider":"offline","model":"offline"},'
            '"clause-analysis":{"provider":"offline","model":"other"}}}'
        )
        errors = providers.validate_provider_config(duplicate_text)
        self.assertTrue(any("duplicate JSON key" in e for e in errors), errors)
        self.assertTrue(providers.validate_provider_config("not json"))
        self.assertTrue(providers.validate_provider_config([]))


if __name__ == "__main__":
    unittest.main()
