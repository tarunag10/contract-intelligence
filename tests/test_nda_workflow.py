import contextlib
import hashlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from contract_intelligence import cli, review_ui

ROOT = Path(__file__).resolve().parents[1]
NDA = ROOT / "examples/nda"
INPUT = NDA / "workflow-input.json"


def run_cli(argv):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(argv)
    return code, out.getvalue(), err.getvalue()


def hashes(folder):
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(folder.iterdir())
        if path.is_file()
    }


class NdaWorkflowTests(unittest.TestCase):
    def test_clean_workflow_generates_connected_private_outputs(self):
        before = hashes(NDA)
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "nda-output"
            code, stdout, stderr = run_cli(["nda-workflow", str(INPUT), str(output)])
            self.assertEqual(code, 0, stderr)
            summary = json.loads(stdout)
            self.assertEqual(summary["status"], "DRAFT_FOR_SOLICITOR_REVIEW")
            self.assertEqual(summary["report_format"], "md")
            self.assertEqual(summary["report_format_label"], "Markdown")
            self.assertTrue(summary["human_approval_required"])
            self.assertFalse(summary["external_action_authorised"])
            self.assertTrue(summary["draft_only"])
            self.assertTrue(summary["no_external_action_taken"])
            self.assertEqual(summary["counts"]["documents"], 3)
            self.assertEqual(summary["counts"]["verified_draft_edits"], 2)
            self.assertEqual(summary["counts"]["quote_matched"], 2)
            self.assertEqual(summary["counts"]["completeness_missing"], 0)
            self.assertEqual(summary["counts"]["comparison_changes"], 2)
            self.assertEqual(summary["unresolved_decisions"], 4)
            self.assertEqual(summary["computed_blocker_count"], 0)

            expected_files = {
                "inventory.json", "computed-checks.json", "issue-register.json",
                "draft-edits.json", "comparison.json", "unresolved-decisions.json",
                "review-payload.json", "review.html", "review-memo.md",
                "handover.json", "handover.md",
            }
            self.assertEqual({p.name for p in output.iterdir()}, expected_files)
            self.assertEqual(output.stat().st_mode & 0o777, 0o700)
            for path in output.iterdir():
                self.assertEqual(path.stat().st_mode & 0o777, 0o600, path.name)

            inventory = json.loads((output / "inventory.json").read_text(encoding="utf-8"))
            self.assertEqual(inventory["origin"], "computed_check")
            self.assertTrue(all(doc["hash_matches_expected"] for doc in inventory["documents"]))
            self.assertTrue(all(doc["state"] == "available" for doc in inventory["documents"]))

            register = json.loads((output / "issue-register.json").read_text(encoding="utf-8"))
            self.assertEqual([issue["id"] for issue in register["issues"]], ["I1", "I2"])
            for issue in register["issues"]:
                self.assertEqual(issue["origin"], "supplied_analysis_not_computed")
                self.assertEqual(issue["computed_quote_check"]["origin"], "computed_check")
                self.assertEqual(issue["computed_quote_check"]["status"], "matched_exact")
                self.assertTrue(issue["supplied_analysis_unverified"])

            edits = json.loads((output / "draft-edits.json").read_text(encoding="utf-8"))
            self.assertTrue(edits["proposed_version_matches_intended_edits"])
            self.assertEqual(edits["origin_legend"]["supplied_analysis_not_computed"], "Proposed wording supplied by the caller.")
            self.assertIn("computed_check", edits["origin_legend"])
            for change in edits["changes"]:
                self.assertTrue(change["verification"]["verified_against_both_versions"])
                self.assertEqual(change["verification"]["baseline_original_occurrences"], 1)
                self.assertEqual(change["verification"]["proposed_proposed_occurrences"], 1)
                self.assertEqual(change["status"], "proposed_draft_verified")

            checks = json.loads((output / "computed-checks.json").read_text(encoding="utf-8"))
            self.assertEqual(checks["status"], "ok")
            self.assertEqual(checks["blockers"], [])
            self.assertEqual(checks["quote_verification"]["counts"]["matched_exact"], 2)
            self.assertEqual(checks["reference_resolution"]["counts"]["broken"], 0)
            self.assertEqual(checks["completeness"]["counts"]["found"], 14)
            self.assertEqual(checks["chronology"]["status"], "ok")
            self.assertEqual(checks["cross_border"]["status"], "no_cross_border_flag")

            decisions = json.loads((output / "unresolved-decisions.json").read_text(encoding="utf-8"))
            self.assertEqual(decisions["counts"], {"total": 4, "unresolved": 4})
            self.assertEqual({item["origin"] for item in decisions["decisions"]}, {"supplied_analysis_not_computed"})

            handover = json.loads((output / "handover.json").read_text(encoding="utf-8"))
            self.assertEqual(handover["status"], "DRAFT_FOR_SOLICITOR_REVIEW")
            self.assertTrue(handover["source_hash_check"]["unchanged_after_run"])
            self.assertTrue(handover["no_external_action_taken"])
            self.assertTrue(handover["human_approval_required"])
            self.assertFalse(handover["external_action_authorised"])
            self.assertTrue(handover["draft_only"])
            self.assertEqual(handover["supplied_analysis_origin"], "supplied_analysis_not_computed")
            self.assertEqual(handover["computed_checks_origin"], "computed_check")
            self.assertEqual(handover["report"]["format_label"], "Markdown")
            self.assertFalse(handover["review"]["server_started"])
            self.assertEqual(len(handover["next_actions"]), 4)
            self.assertTrue(all(action["deadline"] is None for action in handover["next_actions"]))
            self.assertTrue(all(action["owner"] for action in handover["next_actions"]))
            self.assertTrue((output / "handover.md").read_text(encoding="utf-8").startswith("# Draft NDA proof-of-work handover"))

            report = (output / "review-memo.md").read_text(encoding="utf-8")
            self.assertIn("DRAFT_FOR_SOLICITOR_REVIEW", report)
            self.assertIn("confidentiality.public_domain", report)
            self.assertIn("delete all copies within 30 days", report)

            review_payload = json.loads((output / "review-payload.json").read_text(encoding="utf-8"))
            self.assertEqual([finding["id"] for finding in review_payload["findings"]], ["I1", "I2"])
            page = (output / "review.html").read_text(encoding="utf-8")
            self.assertIn("I1", page)
            self.assertIn("including information already in the public domain", page)
            record = review_ui.apply_review_decision(
                review_payload, "I1", "needs_more_facts", note="Need the signed schedule.", reviewer="fictional reviewer"
            )
            self.assertEqual(record["matter_id"], "FICTIONAL-NDA-02")
            self.assertEqual(record["decision"], "needs_more_facts")
            self.assertTrue(record["human_approval_required"])
            self.assertFalse(record["external_action_authorised"])
            record_path = Path(tmp) / "review-record.json"
            review_ui.write_review_record(record_path, record)
            self.assertTrue(record_path.is_file())

        self.assertEqual(hashes(NDA), before, "workflow must not modify source fixture files")

    def test_output_is_repeatable_and_format_html_is_labelled(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            first = base / "first"
            second = base / "second"
            html_out = base / "html"
            for output in (first, second):
                code, _, stderr = run_cli(["nda-workflow", str(INPUT), str(output)])
                self.assertEqual(code, 0, stderr)
            self.assertEqual({p.name for p in first.iterdir()}, {p.name for p in second.iterdir()})
            for path in sorted(first.iterdir()):
                self.assertEqual(path.read_bytes(), (second / path.name).read_bytes(), path.name)

            code, stdout, stderr = run_cli(["nda-workflow", str(INPUT), str(html_out), "--format", "html"])
            self.assertEqual(code, 0, stderr)
            summary = json.loads(stdout)
            self.assertEqual(summary["report_format"], "html")
            self.assertEqual(summary["report_format_label"], "HTML")
            handover = json.loads((html_out / "handover.json").read_text(encoding="utf-8"))
            self.assertEqual(handover["report"], {
                "file": "review-memo.html",
                "format": "html",
                "format_label": "HTML",
            })
            self.assertTrue((html_out / "review-memo.html").read_text(encoding="utf-8").startswith("<!doctype html>"))
            self.assertFalse((html_out / "review-memo.md").exists())

    def test_missing_schedule_blocks_and_keeps_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            copy = base / "nda-copy"
            shutil.copytree(NDA, copy)
            payload = json.loads((copy / "workflow-input.json").read_text(encoding="utf-8"))
            payload["documents"] = [doc for doc in payload["documents"] if doc["role"] != "notices_schedule"]
            (copy / "workflow-input.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
            output = base / "without-schedule"
            code, stdout, stderr = run_cli(["nda-workflow", str(copy / "workflow-input.json"), str(output)])
            self.assertEqual(code, 1, stderr)
            summary = json.loads(stdout)
            self.assertEqual(summary["status"], "BLOCKED_OR_PROVISIONAL")
            handover = json.loads((output / "handover.json").read_text(encoding="utf-8"))
            codes = [blocker["code"] for blocker in handover["blockers"]]
            self.assertIn("missing_required_document_role", codes)
            self.assertIn("reference_check_failed", codes)
            register = json.loads((output / "issue-register.json").read_text(encoding="utf-8"))
            self.assertGreaterEqual(register["counts"]["blocker_findings"], 2)
            self.assertTrue((output / "review-memo.md").is_file())
            report = (output / "review-memo.md").read_text(encoding="utf-8")
            self.assertIn("BLOCKED_OR_PROVISIONAL", report)
            self.assertIn("missing_required_document_role", report)
            self.assertTrue(handover["source_hash_check"]["unchanged_after_run"])

    def test_missing_schedule_file_and_changed_source_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            missing_copy = base / "missing-file"
            shutil.copytree(NDA, missing_copy)
            (missing_copy / "schedule-1-notices.txt").unlink()
            output = base / "missing-out"
            code, stdout, stderr = run_cli(["nda-workflow", str(missing_copy / "workflow-input.json"), str(output)])
            self.assertEqual(code, 1, stderr)
            self.assertEqual(json.loads(stdout)["status"], "BLOCKED_OR_PROVISIONAL")
            inventory = json.loads((output / "inventory.json").read_text(encoding="utf-8"))
            d3 = next(doc for doc in inventory["documents"] if doc["document_id"] == "D3")
            self.assertEqual(d3["state"], "missing")
            self.assertIn("source_missing", d3["flags"])

            changed_copy = base / "changed-source"
            shutil.copytree(NDA, changed_copy)
            source = changed_copy / "nda-v1.txt"
            source.write_text(source.read_text(encoding="utf-8") + "\nChanged after intake.\n", encoding="utf-8")
            changed_output = base / "changed-out"
            code, stdout, stderr = run_cli(["nda-workflow", str(changed_copy / "workflow-input.json"), str(changed_output)])
            self.assertEqual(code, 1, stderr)
            self.assertEqual(json.loads(stdout)["status"], "BLOCKED_OR_PROVISIONAL")
            handover = json.loads((changed_output / "handover.json").read_text(encoding="utf-8"))
            mismatch = [b for b in handover["blockers"] if b["code"] == "source_hash_mismatch"]
            self.assertTrue(any(b.get("document_id") == "D1" for b in mismatch))
            self.assertTrue(handover["source_hash_check"]["unchanged_after_run"])
            hashes_by_doc = {item["document_id"]: item for item in handover["source_hash_check"]["documents"]}
            self.assertFalse(hashes_by_doc["D1"]["hash_matches_expected"])
            self.assertTrue(hashes_by_doc["D1"]["unchanged_by_workflow"])
            self.assertTrue(hashes_by_doc["D2"]["hash_matches_expected"])
            inventory = json.loads((changed_output / "inventory.json").read_text(encoding="utf-8"))
            d1 = next(doc for doc in inventory["documents"] if doc["document_id"] == "D1")
            self.assertIn("source_hash_mismatch", d1["flags"])

    def test_overwrite_and_invalid_input_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            output = base / "existing"
            code, _, stderr = run_cli(["nda-workflow", str(INPUT), str(output)])
            self.assertEqual(code, 0, stderr)
            before = hashes(output)
            code, _, stderr = run_cli(["nda-workflow", str(INPUT), str(output)])
            self.assertEqual(code, 2)
            self.assertIn("already exists", stderr)
            self.assertEqual(hashes(output), before)

            bad = base / "bad-input.json"
            bad.write_text("{not json", encoding="utf-8")
            not_created = base / "bad-output"
            code, _, stderr = run_cli(["nda-workflow", str(bad), str(not_created)])
            self.assertEqual(code, 2)
            self.assertFalse(not_created.exists())

    def test_cli_help_lists_nda_workflow(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            with self.assertRaises(SystemExit) as raised:
                cli.main(["--help"])
        self.assertEqual(raised.exception.code, 0)
        self.assertIn("nda-workflow", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
