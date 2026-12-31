"""Check offline routing boundaries, never the correctness of legal propositions."""
from hashlib import sha256
import unittest
from unittest.mock import patch

from contract_intelligence.jurisdiction import assess

EXPECTED = set("""england-wales singapore india uae-mainland difc european-union us-federal
us-new-york us-delaware us-california germany france australia canada adgm hong-kong
saudi-arabia netherlands switzerland""".split())


class JurisdictionTests(unittest.TestCase):
    def setUp(self):
        self.base = {"id": "uae-mainland", "answer": "yes", "evidence": "Synthetic formation record."}

    def check_flags(self, result):
        self.assertFalse(result["current_law_verified"])
        self.assertFalse(result["external_action_authorised"])
        self.assertTrue(result["draft_only"])
        self.assertTrue(result["human_approval_required"])
        self.assertEqual(result["review_status"], "independent_review_pending")

    def test_catalogue_and_scope_controls_for_every_module(self):
        with patch("socket.socket.connect", side_effect=AssertionError("network")):
            catalogue = assess({"action": "catalogue"})
            self.check_flags(catalogue)
            self.assertEqual(len(catalogue["modules"]), len(EXPECTED))
            self.assertEqual({m["id"] for m in catalogue["modules"]}, EXPECTED)
            ids = set()
            for module in catalogue["modules"]:
                with self.subTest(module=module["id"]):
                    for key in ("question", "scope", "pinpoint", "instruction"):
                        self.assertTrue(module[key].strip())
                    self.assertTrue(module["url"].startswith("https://"))
                    for answer, decision in (("yes", "research_required"), ("no", "outside_topic_on_supplied_facts"),
                                             ("contested", "facts_unresolved"), ("unknown", "facts_unresolved")):
                        result = assess(dict(self.base, id=module["id"], answer=answer, date="2028-02-29"))
                        self.check_flags(result)
                        self.assertEqual(result["decision"], decision)
                        self.assertTrue(result["blockers"])
                        self.assertEqual(result["module"], module)
                        if module["id"] != "uae-mainland":
                            self.assertEqual(result["transition"], "no_boundary_modelled")
                    ids.add(result["source_id"])
            self.assertEqual(len(ids), len(EXPECTED))

    def test_no_negative_inference_from_incomplete_facts(self):
        for answer in ("yes", "no", "unknown", "contested"):
            result = assess(dict(self.base, evidence="  ", answer=answer))
            self.assertEqual(result["decision"], "facts_unresolved")
            self.assertEqual(result["transition"], "unknown")
            self.assertIn("Supply the relevant event date", result["blockers"])

    def test_transition_does_not_decide_legal_treatment(self):
        for day, state in (("2026-05-31", "before"), ("2026-06-01", "on_or_after"), ("2026-06-02", "on_or_after")):
            for kind in ("new", "existing", "amendment", "unknown"):
                result = assess(dict(self.base, date=day, transaction=kind))
                self.assertEqual(result["transition"], state)
                self.assertEqual(result["decision"], "research_required")
                self.assertEqual("Check continuing obligations and transitional treatment" in result["blockers"],
                                 kind != "new")
                self.check_flags(result)

    def test_historical_and_secondary_material_stays_unverified(self):
        for module, kind in (("difc", "inactive"), ("us-california", "commentary"), ("adgm", "guidance"),
                             ("netherlands", "judgment"), ("switzerland", "judgment")):
            result = assess(dict(self.base, id=module, date="2099-12-31", before="Historic", after="Historic"))
            self.assertEqual(result["module"]["kind"], kind)
            self.assertIn("Obtain operative primary text and verify status", result["blockers"])
            self.check_flags(result)

    def test_snapshot_comparison_is_only_a_review_trigger(self):
        for after, event in (("Rule A", "unchanged"), ("Rule\n A ", "whitespace_only"),
                             ("", "unavailable"), ("Rule B", "substantive_candidate")):
            result = assess(dict(self.base, before="Rule A", after=after))
            change = result["source_change"]
            self.assertEqual(change["event"], event)
            self.assertEqual(change["after"], sha256(after.encode()).hexdigest())
            self.assertEqual(change["normalised_before"] == change["normalised_after"],
                             event in ("unchanged", "whitespace_only"))
            self.assertEqual("Recheck the source, version and affected drafting before reuse" in result["blockers"],
                             event != "unchanged")
            self.check_flags(result)

    def test_bad_inputs(self):
        for value in ({"id": "dubai"}, {"id": "us"}, {"answer": False}, {"answer": "maybe"},
                      {"transaction": "renewed"}, {"evidence": "x"*501}, {"date": "2026-02-29"},
                      {"date": "20260601"}, {"date": "2026-06-01T12:00:00"}, {"before": "text"},
                      {"after": "text"}, {"before": "", "after": "new"}, {"before": "old", "after": "x"*200001},
                      {"current_law_verified": True}, {"url": "https://example.invalid/"}):
            with self.subTest(case=tuple(value)), self.assertRaises(ValueError):
                assess({**self.base, **value})
