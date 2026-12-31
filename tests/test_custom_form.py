from copy import deepcopy
from hashlib import sha256
import unittest

from contract_intelligence.custom_form import compile_custom, example
from contract_intelligence.readiness import BLOCKED, DRAFT


class CustomFormTests(unittest.TestCase):
    def test_number_after_selection(self):
        payload = example()
        initial = deepcopy(payload)
        full = compile_custom(payload)
        self.assertEqual(initial, payload)
        self.assertEqual(full["status"], DRAFT)
        self.assertIn("under clause 3.", full["text"])
        self.assertFalse(full["external_action_authorised"])
        self.assertEqual(full["sha256"], sha256(full["text"].encode()).hexdigest())
        payload["answers"]["migrate"] = False
        del payload["answers"]["days"]
        shorter = compile_custom(payload)
        self.assertEqual(shorter["excluded"], ["transfer"])
        self.assertIn("under clause 2.", shorter["text"])
        self.assertTrue(shorter["complete"])
        self.assertEqual(full["blueprint_sha256"], shorter["blueprint_sha256"])
        self.assertNotEqual(full["sha256"], shorter["sha256"])

    def test_forward_reference_and_missing_target(self):
        payload = example()
        payload["blueprint"]["clauses"][0]["text"] += " See clause {ref:transfer}."
        self.assertIn("See clause 2.", compile_custom(payload)["text"])
        payload["answers"]["migrate"] = False
        report = compile_custom(payload)
        self.assertIn("Unavailable clause transfer", report["blockers"])
        self.assertIn("[ref:transfer]", report["text"])
        self.assertEqual(report["status"], BLOCKED)

    def test_missing_is_not_false_and_fields_remain_visible(self):
        payload = example()
        payload["answers"] = {"supplier": "", "fee": None}
        result = compile_custom(payload)
        self.assertEqual(result["unresolved"], ["transfer"])
        self.assertEqual(result["excluded"], [])
        self.assertIn("[supplier]", result["text"])
        self.assertIn("[fee]", result["text"])
        self.assertFalse(result["complete"])
        self.assertEqual(result["status"], BLOCKED)

    def test_invalid_values_even_when_branch_inactive(self):
        for name, value in (("days", True), ("days", 0), ("fee", 1.2), ("migrate", 1),
                            ("start", "2027-02-29"), ("supplier", "{fee}"), ("unknown", "x"),
                            ("supplier", "Example\n2. Inserted."), ("supplier", "<script>")):
            with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                payload = example()
                payload["answers"]["migrate"] = False
                payload["answers"][name] = value
                compile_custom(payload)

    def test_inactive_branch_still_validated(self):
        for source in ("{__class__}", "{missing}", "{fee.real}", "{ref:transfer}", "{ref:absent}",
                       "{{fee}}", "{fee", "{1+1}", "{fee}" * 25, "x" * 2001):
            with self.subTest(source=source[:20]), self.assertRaises(ValueError):
                payload = example()
                payload["answers"]["migrate"] = False
                payload["blueprint"]["clauses"][1]["text"] = source
                compile_custom(payload)

    def test_strict_shape_and_limits(self):
        for name in ("fields", "clauses"):
            payload = example()
            rows = payload["blueprint"][name]
            rows.append(rows[0])
            with self.assertRaises(ValueError):
                compile_custom(payload)
        with self.assertRaises(ValueError):
            compile_custom(dict(example(), code="ignored"))
        payload = example()
        payload["blueprint"]["clauses"] = [{"id": "row_" + str(i), "text": "{supplier}" * 24} for i in range(15)]
        payload["answers"]["supplier"] = "x" * 300
        with self.assertRaisesRegex(ValueError, "100,000"):
            compile_custom(payload)

    def test_all_clauses_excluded(self):
        payload = example()
        payload["blueprint"]["clauses"] = payload["blueprint"]["clauses"][1:2]
        payload["answers"]["migrate"] = False
        self.assertIn("No clauses selected", compile_custom(payload)["blockers"])
