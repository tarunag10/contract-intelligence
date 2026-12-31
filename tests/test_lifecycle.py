import unittest

from contract_intelligence.lifecycle import example, review


class Lifecycle(unittest.TestCase):
    def test_execution_is_required(self):
        req = example()
        req["instruments"][0]["text"] += " undeclared"
        result = review(req)
        self.assertEqual(result["status"], "blocked")
        self.assertNotIn("obligations", result)
        self.assertNotIn("conditions", result)

    def test_stale_anchors(self):
        req = example()
        before = review(req)
        self.assertEqual(before["obligations"]["rows"][0]["state"], "reminder_due")
        self.assertEqual(before["obligations"]["rows"][0]["due_date"], "2027-05-22")
        self.assertIn("conditions · insurance: event_overdue", before["blockers"])
        req["as_of"] = "2027-07-20"
        after = review(req)
        self.assertIn("14 days", after["execution"]["operative"]["text"])
        self.assertIsNone(after["obligations"]["rows"][0]["due_date"])
        self.assertTrue(after["obligations"]["blockers"])

    def test_register_and_shadow_docs(self):
        req = example()
        req["evidence"][0]["text"] += " changed"
        with self.assertRaises(ValueError):
            review(req)
        req = example()
        req["obligations"][0]["execution_source"]["quote"] = "fabricated event"
        with self.assertRaises(ValueError):
            review(req)
