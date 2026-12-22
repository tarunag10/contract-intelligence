import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from contract_intelligence.calculations import interest, liability_cap
from contract_intelligence.compare import compare_texts
from contract_intelligence.deadlines import add_days, limitation
from contract_intelligence.package_validation import validate_package, validate_reference_bundle
from contract_intelligence.source_watch import watch_sources
from contract_intelligence.workbench import add_issue, init_workbench, load_workbench, set_lifecycle_status, update_issue_status

ROOT = Path(__file__).resolve().parents[1]
CAL = {
    "calendar_id": "syn-ew-2027",
    "verified": True,
    "verified_on": "2026-12-20",
    "jurisdiction": "England and Wales",
    "weekend_days": [5, 6],
    "holidays": ["2027-01-01"],
}


class DeadlineTests(unittest.TestCase):
    def test_calendar(self):
        result = add_days("2027-01-01", 5, "calendar")
        self.assertEqual(result["deadline"], "2027-01-06")
        self.assertFalse(result["legal_conclusion"])

    def test_business_days_requires_verified_calendar(self):
        with self.assertRaises(ValueError):
            add_days("2027-01-01", 5, "business-days")
        with self.assertRaises(ValueError):
            add_days("2027-01-01", 5, "business-days", {"verified": False})
        result = add_days("2026-12-31", 3, "business-days", CAL)
        # Dec 31 Thu trigger; Jan 1 holiday, Jan 2-3 weekend; Jan 4,5,6 business days -> Jan 6.
        self.assertEqual(result["deadline"], "2027-01-06")

    def test_clear_days(self):
        result = add_days("2027-01-04", 2, "clear-days", CAL)
        self.assertEqual(result["deadline"], "2027-01-06")

    def test_limitation_illustration(self):
        simple = limitation("unpaid invoice", "2020-03-01", "simple")
        self.assertEqual(simple["limitation_date_illustration"], "2026-03-01")
        deed = limitation("deed covenant", "2020-03-01", "deed")
        self.assertEqual(deed["limitation_date_illustration"], "2032-03-01")
        self.assertFalse(deed["legal_conclusion"])
        leap = limitation("claim", "2016-02-29", "deed")
        self.assertEqual(leap["limitation_date_illustration"], "2028-02-29")

    def test_invalid_dates(self):
        with self.assertRaises(ValueError):
            add_days("2027-01-01", -1, "calendar")
        with self.assertRaises(ValueError):
            limitation("claim", "2020-01-01", "other")


class CalculationTests(unittest.TestCase):
    def test_liability_cap_per_claim_and_aggregate(self):
        per = liability_cap("1000000", "500000", 2, "per-claim")
        self.assertEqual(per["maximum_total_illustration"], "1000000.00")
        agg = liability_cap("1000000", "500000", 2, "aggregate")
        self.assertEqual(agg["maximum_total_illustration"], "500000.00")
        pct = liability_cap("250000", "100%", 1, "aggregate")
        self.assertEqual(pct["cap_amount"], "250000.00")
        self.assertFalse(agg["approval_or_admission"])

    def test_liability_cap_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            liability_cap("-1", "10", 1, "aggregate")
        with self.assertRaises(ValueError):
            liability_cap("10", "10", 1, "other")
        with self.assertRaises(ValueError):
            liability_cap("10", "NaN", 1, "aggregate")

    def test_exact_decimal(self):
        result = liability_cap("0.10", "0.30", 3, "per-claim")
        self.assertEqual(result["maximum_total_illustration"], "0.90")
        result = liability_cap("0.1", "0.2", 1, "aggregate")
        self.assertEqual(result["cap_amount"], "0.20")

    def test_interest_simple_and_daily(self):
        simple = interest("1000", "8%", "2026-01-01", "2026-01-11", "simple", "actual/365")
        self.assertEqual(simple["days"], 10)
        self.assertEqual(simple["interest_amount"], "2.19")
        daily = interest("1000", "0.08", "2026-01-01", "2026-01-11", "daily", "actual/365")
        self.assertEqual(daily["interest_amount"], "2.19")
        with self.assertRaises(ValueError):
            interest("1000", "8%", "2026-01-11", "2026-01-01", "simple", "actual/365")
        with self.assertRaises(ValueError):
            interest("1000", "8%", "2026-01-01", "2026-01-11", "simple", "actual/actual")


class CompareAndWorkbenchTests(unittest.TestCase):
    def test_compare_reports_differences(self):
        result = compare_texts("The cap is GBP 100,000.\n", "The cap is GBP 250,000.\n")
        self.assertFalse(result["identical"])
        self.assertEqual(result["change_count"], 1)
        self.assertIn("does not decide which version governs", result["note"])

    def test_workbench_lifecycle_and_issue(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            request = {
                "matter_id": "SYN-wb",
                "scope": "risk",
                "jurisdiction": "England and Wales",
                "as_of": "2026-12-20",
                "synthetic": True,
                "task": "Review",
                "documents": [{"document_id": "D1", "state": "available", "text": "Liability is capped at GBP 100,000."}],
            }
            (tmp / "matter.json").write_text(json.dumps(request), encoding="utf-8")
            init_workbench(tmp / "matter.json", tmp / "wb.json")
            with self.assertRaises(FileExistsError):
                init_workbench(tmp / "matter.json", tmp / "wb.json")
            issue = add_issue(
                tmp / "wb.json",
                key="risk.liability_cap",
                document_id="D1",
                locator="quote:Liability is capped at GBP 100,000.",
                risk="R2",
                summary="Cap wording needs review.",
            )
            self.assertEqual(issue["id"], "ISS-001")
            with self.assertRaises(ValueError):
                add_issue(tmp / "wb.json", key="risk.liability_cap", document_id="D1", locator="quote:invented", risk="R2", summary="x")
            update_issue_status(tmp / "wb.json", "ISS-001", "proposed", note="draft")
            set_lifecycle_status(tmp / "wb.json", "D1", "received")
            record = load_workbench(tmp / "wb.json")
            self.assertEqual(record["documents"][0]["lifecycle_status"], "received")
            self.assertEqual(record["issues"][0]["status"], "proposed")
            self.assertFalse(record["external_action_authorised"])

    def test_source_watch_offline_and_allowlist(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            index = tmp / "index.json"
            index.write_text(
                json.dumps(
                    [
                        {"id": "s1", "url": "https://www.legislation.gov.uk/ukpga/1980/58"},
                        {"id": "s2", "url": "https://example.invalid/source"},
                    ]
                ),
                encoding="utf-8",
            )
            offline = watch_sources(index, cache_dir=tmp / "cache")
            self.assertFalse(offline["network_used"])
            self.assertEqual(offline["checked"], 0)
            self.assertEqual(len(offline["skipped"]), 2)
            calls = []

            def fake(url):
                calls.append(url)
                return b"content"

            online = watch_sources(index, allow_network=True, cache_dir=tmp / "cache", fetcher=fake)
            self.assertEqual(calls, ["https://www.legislation.gov.uk/ukpga/1980/58"])
            self.assertEqual(online["checked"], 1)
            self.assertEqual(online["candidates"][0]["change"], "baseline_recorded")
            self.assertFalse(online["rule_updates_applied"])
            again = watch_sources(index, allow_network=True, cache_dir=tmp / "cache", fetcher=fake)
            self.assertEqual(again["candidates"], [])

            changed = watch_sources(index, allow_network=True, cache_dir=tmp / "cache", fetcher=lambda u: b"new")
            self.assertEqual(changed["candidates"][0]["change"], "content_fingerprint_changed")
            self.assertIn({"id": "s2", "reason": "host_not_allowlisted"}, online["skipped"])


class PackageAndCliTests(unittest.TestCase):
    def test_validate_package_and_reference_bundle(self):
        result = validate_package(ROOT)
        self.assertEqual(result["status"], "ok", result["errors"])
        self.assertEqual(result["counts"]["roles"], 10)
        self.assertGreaterEqual(result["counts"]["eval_cases"], 40)
        bundle = validate_reference_bundle(ROOT / "contract_intelligence" / "reference")
        self.assertEqual(bundle["status"], "ok", bundle["errors"])

    def test_cli_commands(self):
        def run(*args):
            return subprocess.run(
                [sys.executable, "-m", "contract_intelligence.cli", *args],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=60,
            )

        val = run("validate")
        self.assertEqual(val.returncode, 0, val.stderr)
        data = json.loads(val.stdout)
        self.assertEqual(data["version"], "1.0.0")

        wf = run("workflow", "saas")
        self.assertEqual(wf.returncode, 0, wf.stderr)
        self.assertEqual(len(json.loads(wf.stdout)["stages"]), 15)

        notice = run("deadline", "notice", "--trigger", "2027-01-01", "--days", "5", "--basis", "calendar")
        self.assertEqual(notice.returncode, 0, notice.stderr)
        self.assertEqual(json.loads(notice.stdout)["deadline"], "2027-01-06")
        with tempfile.TemporaryDirectory() as tmp:
            cal = Path(tmp) / "cal.json"
            cal.write_text(json.dumps(CAL), encoding="utf-8")
            notice = run("deadline", "notice", "--trigger", "2026-12-31", "--days", "3", "--basis", "business-days", "--calendar", str(cal))
            self.assertEqual(notice.returncode, 0, notice.stderr)
            self.assertEqual(json.loads(notice.stdout)["deadline"], "2027-01-06")
            bad = run("deadline", "notice", "--trigger", "2026-12-31", "--days", "3", "--basis", "business-days")
            self.assertEqual(bad.returncode, 2)

        cap = run("liability-cap", "--contract-value", "1000000", "--cap", "500000", "--claims", "2", "--basis", "aggregate")
        self.assertEqual(cap.returncode, 0, cap.stderr)
        self.assertEqual(json.loads(cap.stdout)["maximum_total_illustration"], "500000.00")

        intr = run("interest", "--principal", "1000", "--rate", "8%", "--from", "2026-01-01", "--to", "2026-01-11", "--basis", "simple", "--day-count", "actual/365")
        self.assertEqual(intr.returncode, 0, intr.stderr)
        self.assertEqual(json.loads(intr.stdout)["interest_amount"], "2.19")

        review = run("review", "examples/worked-example/matter-request.json")
        self.assertEqual(review.returncode, 0, review.stderr)
        parsed = json.loads(review.stdout)
        self.assertIn(parsed["status"], ("DRAFT_FOR_SOLICITOR_REVIEW", "BLOCKED_OR_PROVISIONAL"))
        self.assertFalse(parsed["summary"]["external_action_authorised"])

        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            wf_json = tmp / "wf.json"
            wf_json.write_text(
                json.dumps({"actions": [{"key": "a1", "action": "Review", "owner": None, "deadline": None}]}),
                encoding="utf-8",
            )
            out = tmp / "actions.csv"
            export = run("export-actions", str(wf_json), str(out))
            self.assertEqual(export.returncode, 0, export.stderr)
            rows = list(csv.reader(io.StringIO(out.read_text(encoding="utf-8"))))
            self.assertEqual(rows[0], ["key", "action", "owner", "deadline", "source_role"])
            self.assertEqual(rows[1][2], "")
            self.assertEqual(rows[1][3], "")

    def test_docx_helpers(self):
        try:
            import docx  # noqa: F401
        except ImportError:
            self.skipTest("python-docx not installed")
        from contract_intelligence.docx_tools import fill_docx, markdown_to_docx

        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            md = tmp / "doc.md"
            md.write_text("# Title\n\nHello **world**.\n\n- item\n", encoding="utf-8")
            out = tmp / "doc.docx"
            markdown_to_docx(md, out)
            self.assertTrue(out.is_file())
            tpl = tmp / "tpl.md"
            tpl.write_text("# {{title}}\n", encoding="utf-8")
            tpl_docx = tmp / "tpl.docx"
            markdown_to_docx(tpl, tpl_docx)
            vals = tmp / "vals.json"
            vals.write_text(json.dumps({"title": "Synthetic Review"}), encoding="utf-8")
            filled = tmp / "filled.docx"
            fill_docx(tpl_docx, vals, filled)
            text = "\n".join(p.text for p in __import__("docx").Document(str(filled)).paragraphs)
            self.assertIn("Synthetic Review", text)
            with self.assertRaises((ValueError, OSError)):
                fill_docx(tpl_docx, tmp / "missing.json", tmp / "nope.docx")
            txt = tmp / "plain.txt"
            txt.write_text("hello", encoding="utf-8")
            from contract_intelligence.extract import extract_document
            with self.assertRaises(ValueError):
                extract_document(txt, ocr=True)
            extracted = extract_document(txt)
            self.assertEqual(extracted["text"], "hello")
            self.assertTrue(extracted["does_not_authenticate"])


if __name__ == "__main__":
    unittest.main()
