import copy
from hashlib import sha256
import unittest

from contract_intelligence.executed import reconcile
from contract_intelligence.execution_intake import prepare


class ExecutionIntakeTests(unittest.TestCase):
    def setUp(self):
        self.data = prepare({"action": "example"})

    def test_reusable_and_detached(self):
        original = copy.deepcopy(self.data)
        result = prepare(self.data)
        self.assertEqual(self.data, original)
        self.assertEqual(result["status"], "draft")
        self.assertEqual(result["report"], reconcile(result["request"]))
        self.assertEqual(result["report"]["operative"]["text"], self.data["executed_text"])
        self.assertFalse(result["execution_authenticated"])
        self.assertFalse(result["legal_effect_verified"])
        self.assertFalse(result["external_action_authorised"])
        self.assertFalse(result["baseline_digest_supplied"])
        self.data["changes"].clear()
        self.assertEqual(result["request"]["execution"]["changes"], original["changes"])

    def test_unchanged_execution_and_pinned_baseline(self):
        text = self.data["executed_text"]
        result = prepare(dict(self.data, changes=[], baseline_text=text, baseline_sha256=sha256(text.encode()).hexdigest()))
        self.assertTrue(result["baseline_digest_supplied"])
        self.assertEqual(result["report"]["operative"]["text"], text)

    def test_no_self_certification_or_guessed_delta(self):
        for edit in [{"changes": []}, {"baseline_sha256": "0"*64}, {"executed_on": "2027-01-03"},
                     {"register_statement": ""}, {"register_statement": "Not signed."},
                     {"executed_text": self.data["executed_text"] + " "}, {"baseline_text": "Undeclared\n" + self.data["baseline_text"]},
                     {"as_of": "2027-01-04"}, {"executed_version": "later"}]:
            result = prepare(dict(self.data, **edit))
            self.assertEqual(result["status"], "blocked")
            self.assertTrue(result["blockers"])
            self.assertIsNone(result["request"])
            self.assertIsNone(result["report"]["operative"])

    def test_invalid_shape(self):
        for edit in [{"action": "sign"}, {"amendments": []}, {"register_id": self.data["id"]},
                     {"baseline_sha256": "x"}, {"register_statement": "x" * 501}]:
            with self.assertRaises(ValueError):
                prepare(dict(self.data, **edit))
