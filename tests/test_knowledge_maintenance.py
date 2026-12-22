import json
import tempfile
import unittest
from pathlib import Path

from contract_intelligence.authority_currentness import (
    check_currentness,
    validate_conflict_map,
    validate_rule_dates,
)
from contract_intelligence.cross_border import route_cross_border
from contract_intelligence.source_watch import build_review_note, write_review_note

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "knowledge/authorities/rules.json"
PLAYBOOK = ROOT / "knowledge/clauses/playbook.json"
CONFLICTS = ROOT / "knowledge/authorities/conflicts.json"


class SourceReviewNoteTests(unittest.TestCase):
    def test_review_note_maps_affected_rule_and_playbook(self):
        changes = {
            "candidates": [
                {
                    "source_id": "src-limitation-s5",
                    "url": "https://www.legislation.gov.uk/ukpga/1980/58/section/5",
                    "change": "content_fingerprint_changed",
                    "previous_fingerprint": "old",
                    "current_fingerprint": "new",
                    "changed_text": "Synthetic changed wording for reviewer.",
                }
            ]
        }
        note = build_review_note(changes)
        self.assertEqual(note["status"], "draft_review_note")
        self.assertTrue(note["human_approval_required"])
        self.assertFalse(note["external_action_authorised"])
        self.assertFalse(note["rule_updates_applied"])
        self.assertFalse(note["canonical_knowledge_modified"])
        self.assertEqual(note["reviewer_workflow"], "detect -> research -> approve -> publish")
        self.assertIn("r-limitation-simple", note["affected_rule_ids"])
        self.assertIn("PB-DISPUTE-RESOLUTION", note["affected_playbook_ids"])
        row = note["changes"][0]
        self.assertEqual(row["source_id"], "src-limitation-s5")
        self.assertEqual(row["changed_text"], "Synthetic changed wording for reviewer.")
        self.assertEqual(row["url"], "https://www.legislation.gov.uk/ukpga/1980/58/section/5")
        self.assertIn("r-limitation-simple", [r["id"] for r in row["affected_rules"]])
        self.assertFalse(row["no_mapped_dependencies"])
        self.assertEqual(len(note["unmapped_changes"]), 0)

    def test_review_note_maps_data_source_to_playbook(self):
        note = build_review_note([{"source_id": "src-uk-gdpr", "change": "baseline_recorded"}])
        self.assertIn("r-data-protection-roles", note["affected_rule_ids"])
        self.assertIn("PB-DATA-PROCESSING", note["affected_playbook_ids"])

    def test_review_note_no_mapping_is_flagged(self):
        note = build_review_note([{"source_id": "src-unknown-example", "change": "content_fingerprint_changed"}])
        self.assertEqual(note["counts"]["unmapped_changes"], 1)
        self.assertEqual(note["affected_rule_ids"], [])
        self.assertEqual(note["affected_playbook_ids"], [])
        self.assertTrue(note["changes"][0]["no_mapped_dependencies"])
        self.assertEqual(note["unmapped_changes"], ["src-unknown-example"])

    def test_write_review_note_refuses_overwrite_and_leaves_canonical_unchanged(self):
        rules_before = RULES.read_bytes()
        playbook_before = PLAYBOOK.read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            report = tmp_path / "report.json"
            report.write_text(
                json.dumps({"candidates": [{"source_id": "src-uk-gdpr", "change": "content_fingerprint_changed"}]}),
                encoding="utf-8",
            )
            output = tmp_path / "review-note.json"
            note = write_review_note(report, output)
            self.assertEqual(note["status"], "draft_review_note")
            saved = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(saved["reviewer_workflow"], "detect -> research -> approve -> publish")
            self.assertTrue(saved["human_approval_required"])
            self.assertFalse(saved["external_action_authorised"])
            with self.assertRaises(ValueError):
                write_review_note(report, output)
            markdown = tmp_path / "review-note.md"
            write_review_note(report, markdown)
            text = markdown.read_text(encoding="utf-8")
            self.assertIn("detect -> research -> approve -> publish", text)
            self.assertIn("src-uk-gdpr", text)
            with self.assertRaises(ValueError):
                write_review_note(report, ROOT / "knowledge" / "draft-review-new.json")
        self.assertEqual(RULES.read_bytes(), rules_before)
        self.assertEqual(PLAYBOOK.read_bytes(), playbook_before)

    def test_review_note_refuses_output_inside_canonical_knowledge(self):
        with self.assertRaises(ValueError):
            write_review_note([{"source_id": "src-uk-gdpr"}], ROOT / "knowledge" / "draft-review.json")


class AuthorityCurrentnessTests(unittest.TestCase):
    def test_in_force_rule(self):
        rule = {
            "id": "r-synthetic-in-force",
            "jurisdiction": "England and Wales",
            "checked_on": "2026-01-15",
            "effective_from": "2020-01-01",
            "effective_to": "2030-01-01",
            "status": "verified",
        }
        result = validate_rule_dates(rule, "2026-06-01", today="2026-12-22")
        self.assertEqual(result["status"], "in_force")
        self.assertTrue(result["in_force"])
        self.assertFalse(result["review_required"])
        self.assertEqual(result["flag_codes"], [])

    def test_expired_rule_is_flagged(self):
        rule = {
            "id": "r-synthetic-expired",
            "jurisdiction": "England and Wales",
            "checked_on": "2025-01-15",
            "effective_from": "2020-01-01",
            "effective_to": "2025-12-31",
            "status": "verified",
        }
        result = validate_rule_dates(rule, "2026-06-01", today="2026-12-22")
        self.assertEqual(result["status"], "expired")
        self.assertIn("expired", result["flag_codes"])
        self.assertTrue(result["review_required"])

    def test_missing_dates_are_not_silently_current(self):
        rule = {"id": "r-synthetic-missing", "jurisdiction": "England and Wales"}
        result = validate_rule_dates(rule, "2026-06-01", today="2026-12-22")
        self.assertEqual(result["status"], "unverified")
        self.assertIn("missing_checked_on", result["flag_codes"])
        self.assertIn("missing_effective_from", result["flag_codes"])
        self.assertIn("missing_effective_to", result["flag_codes"])
        self.assertIn("authority_not_verified", result["flag_codes"])
        self.assertTrue(result["review_required"])

    def test_future_checked_on_is_flagged(self):
        first = {
            "id": "r-future-vs-as-of",
            "jurisdiction": "England and Wales",
            "checked_on": "2026-09-01",
            "effective_from": "2020-01-01",
            "effective_to": "2030-01-01",
            "status": "verified",
        }
        result = validate_rule_dates(first, "2026-06-01", today="2026-12-22")
        self.assertIn("checked_on_after_as_of", result["flag_codes"])
        second = dict(first, checked_on="2027-01-01")
        result2 = validate_rule_dates(second, "2026-06-01", today="2026-12-22")
        self.assertIn("checked_on_in_future", result2["flag_codes"])

    def test_jurisdiction_mismatch_and_missing_jurisdiction(self):
        base = {
            "id": "r-scotland",
            "jurisdiction": "Scotland",
            "checked_on": "2026-01-15",
            "effective_from": "2020-01-01",
            "effective_to": "2030-01-01",
            "status": "verified",
        }
        scotland = validate_rule_dates(base, "2026-06-01", today="2026-12-22")
        self.assertIn("jurisdiction_mismatch", scotland["flag_codes"])
        self.assertEqual(scotland["status"], "flagged")
        uk = validate_rule_dates(dict(base, jurisdiction="United Kingdom"), "2026-06-01", today="2026-12-22")
        self.assertIn("jurisdiction_mismatch", uk["flag_codes"])
        missing = validate_rule_dates({k: v for k, v in base.items() if k != "jurisdiction"}, "2026-06-01", today="2026-12-22")
        self.assertIn("missing_jurisdiction", missing["flag_codes"])

    def test_invalid_as_of_and_invalid_rule_date(self):
        rule = {"id": "r-x", "jurisdiction": "England and Wales", "checked_on": "2026-01-15", "effective_from": "2020-01-01", "status": "verified"}
        for bad in ("2026-02-30", "2026-2-3", "not-a-date", "", None):
            with self.assertRaises(ValueError):
                validate_rule_dates(rule, bad, today="2026-12-22")
        with self.assertRaises(ValueError):
            validate_rule_dates(rule, "2027-01-01", today="2026-12-22")
        broken = dict(rule, effective_from="14/01/2020")
        result = validate_rule_dates(broken, "2026-06-01", today="2026-12-22")
        self.assertIn("invalid_effective_from", result["flag_codes"])
        self.assertEqual(result["status"], "invalid")

    def test_check_currentness_on_canonical_rules_reports_unverified(self):
        summary = check_currentness(RULES, "2026-12-01", today="2026-12-22")
        self.assertEqual(summary["counts"]["total"], 34)
        self.assertEqual(summary["counts"]["in_force"], 0)
        self.assertEqual(summary["counts"]["unverified"], 34)
        self.assertTrue(summary["review_required"])
        self.assertFalse(summary["all_in_force"])
        self.assertEqual(len(summary["results"]), 34)


class ConflictMapTests(unittest.TestCase):
    def test_canonical_conflict_map_is_valid(self):
        result = validate_conflict_map(CONFLICTS)
        self.assertEqual(result["status"], "ok", result["errors"])
        self.assertEqual(result["errors"], [])
        self.assertGreaterEqual(result["counts"]["conflicts"], 2)
        data = json.loads(CONFLICTS.read_text(encoding="utf-8"))
        for entry in data["conflicts"]:
            self.assertEqual(entry["review_status"], "unverified_at_point_of_use")
            self.assertIn("review trigger", entry["review_note"].lower())
            self.assertIn("not a legal conclusion", entry["review_note"].lower())

    def test_invalid_conflict_maps_are_rejected(self):
        valid_entry = {
            "id": "CONFLICT-X",
            "topic": "Topic",
            "description": "Description",
            "resolution": "Unresolved",
            "source_ids": ["src-limitation-s5"],
            "rule_ids": ["r-limitation-simple"],
            "review_status": "unverified_at_point_of_use",
            "review_note": "This entry is a review trigger, not a legal conclusion.",
        }
        base = {"version": 1, "note": "Review trigger only; not a legal conclusion.", "conflicts": [valid_entry]}
        self.assertEqual(validate_conflict_map(base)["status"], "ok")
        wrong_status = json.loads(json.dumps(base))
        wrong_status["conflicts"][0]["review_status"] = "verified"
        self.assertEqual(validate_conflict_map(wrong_status)["status"], "invalid")
        missing_phrase = json.loads(json.dumps(base))
        missing_phrase["conflicts"][0]["review_note"] = "Reviewed."
        self.assertEqual(validate_conflict_map(missing_phrase)["status"], "invalid")
        unknown_source = json.loads(json.dumps(base))
        unknown_source["conflicts"][0]["source_ids"] = ["src-does-not-exist"]
        self.assertEqual(validate_conflict_map(unknown_source)["status"], "invalid")
        unknown_rule = json.loads(json.dumps(base))
        unknown_rule["conflicts"][0]["rule_ids"] = ["r-does-not-exist"]
        self.assertIn("unknown rule", " ".join(validate_conflict_map(unknown_rule)["errors"]))
        missing_note = {"version": 1, "conflicts": [valid_entry]}
        self.assertEqual(validate_conflict_map(missing_note)["status"], "invalid")
        duplicate = json.loads(json.dumps(base))
        duplicate["conflicts"].append(dict(valid_entry))
        self.assertIn("duplicates", " ".join(validate_conflict_map(duplicate)["errors"]))
        unknown_source_ids = validate_conflict_map(base, known_source_ids={"src-other"}, known_rule_ids={"r-other"})
        self.assertEqual(unknown_source_ids["status"], "invalid")
        self.assertIn("unknown source", " ".join(unknown_source_ids["errors"]))


class CrossBorderRouterTests(unittest.TestCase):
    def test_foreign_governing_law(self):
        result = route_cross_border(
            {
                "jurisdiction": "England and Wales",
                "documents": [
                    {
                        "document_id": "D1",
                        "text": "Clause 12. This agreement is governed by the laws of Singapore. The parties submit to the courts of England and Wales.",
                    }
                ],
            }
        )
        self.assertEqual(result["status"], "specialist_review_required")
        self.assertTrue(result["has_foreign_flag"])
        categories = [flag["category"] for flag in result["flags"]]
        self.assertIn("foreign_governing_law", categories)
        law_flags = [flag for flag in result["flags"] if flag["category"] == "foreign_governing_law"]
        self.assertIn("laws of Singapore", law_flags[0]["quote"])
        self.assertEqual(law_flags[0]["document_id"], "D1")
        self.assertTrue(result["human_approval_required"])
        self.assertFalse(result["external_action_authorised"])
        self.assertTrue(result["draft_only"])

    def test_foreign_forum_and_arbitration_seat(self):
        court = route_cross_border({"documents": [{"document_id": "D1", "text": "The courts of New York have exclusive jurisdiction."}]})
        self.assertIn("foreign_forum", [flag["category"] for flag in court["flags"]])
        seat = route_cross_border({"documents": [{"document_id": "D2", "text": "The seat of arbitration shall be Paris."}]})
        self.assertIn("foreign_forum", [flag["category"] for flag in seat["flags"]])
        self.assertIn("Paris", seat["flags"][0]["quote"])

    def test_foreign_party_address_in_metadata_and_text(self):
        metadata = route_cross_border(
            {
                "jurisdiction": "England and Wales",
                "parties": [
                    {"id": "P1", "name": "Acme Ltd", "address": "100 Main Street, New York, NY 10001"},
                    {"id": "P2", "name": "Beta Ltd", "address": "1 High Street, London SW1A 1AA", "country": "United Kingdom"},
                ],
            }
        )
        self.assertEqual(metadata["status"], "specialist_review_required")
        address_flags = [flag for flag in metadata["flags"] if flag["category"] == "foreign_party_address"]
        self.assertEqual(len(address_flags), 1)
        self.assertIn("New York", address_flags[0]["quote"])
        in_text = route_cross_border(
            {"documents": [{"document_id": "D1", "text": "Notices Address: 88 Market Street, Singapore 048948\nRegistered office: 1 High Street, London SW1A 1AA"}]}
        )
        self.assertIn("foreign_party_address", [flag["category"] for flag in in_text["flags"]])
        country = route_cross_border({"parties": [{"id": "P1", "country": "France"}]})
        self.assertIn("foreign_party_address", [flag["category"] for flag in country["flags"]])

    def test_non_gbp_currency(self):
        result = route_cross_border(
            {
                "documents": [
                    {
                        "document_id": "D1",
                        "text": "The fee is USD 50,000. Expenses are capped at €10,000. Sterling amounts are shown as £5,000 or GBP 7,000.",
                    }
                ]
            }
        )
        currency_flags = [flag for flag in result["flags"] if flag["category"] == "non_gbp_currency"]
        self.assertGreaterEqual(len(currency_flags), 2)
        self.assertEqual(result["status"], "specialist_review_required")

    def test_clean_england_and_wales_case_has_no_flag(self):
        result = route_cross_border(
            {
                "jurisdiction": "England and Wales",
                "documents": [
                    {
                        "document_id": "D1",
                        "text": (
                            "This agreement is governed by English law. The courts of England and Wales have exclusive jurisdiction. "
                            "The seat of arbitration shall be London. Notices Address: 1 High Street, London SW1A 1AA. "
                            "The fee is £50,000 (GBP)."
                        ),
                    }
                ],
                "parties": [
                    {"id": "P1", "name": "Acme Ltd", "address": "10 Old Street, London EC1V 9AB", "country": "United Kingdom"}
                ],
            }
        )
        self.assertEqual(result["status"], "no_cross_border_flag")
        self.assertFalse(result["has_foreign_flag"])
        self.assertEqual(result["flags"], [])
        self.assertEqual(result["counts"]["total_flags"], 0)
        self.assertEqual(result["counts"]["by_category"], {category: 0 for category in result["counts"]["by_category"]})
        self.assertTrue(result["draft_only"])
        self.assertFalse(result["external_action_authorised"])

    def test_mixed_case_returns_multiple_flag_categories(self):
        result = route_cross_border(
            {
                "jurisdiction": "England and Wales",
                "documents": [
                    {
                        "document_id": "D1",
                        "text": (
                            "This agreement is governed by the laws of Singapore. The courts of Singapore have exclusive jurisdiction. "
                            "Fees are payable in USD 100,000. The parties acknowledge the laws of England and Wales for background."
                        ),
                    }
                ],
                "parties": [{"id": "P1", "address": "9 Marina Boulevard, Singapore 018983"}],
            }
        )
        self.assertEqual(result["status"], "specialist_review_required")
        categories = {flag["category"] for flag in result["flags"]}
        self.assertTrue({"foreign_governing_law", "foreign_forum", "foreign_party_address", "non_gbp_currency"} <= categories)
        self.assertTrue(all(flag.get("locator") for flag in result["flags"]))
        self.assertTrue(all(flag.get("reason") for flag in result["flags"]))
        self.assertGreaterEqual(result["counts"]["total_flags"], 4)

    def test_invalid_payload_is_rejected(self):
        with self.assertRaises(ValueError):
            route_cross_border([])  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
