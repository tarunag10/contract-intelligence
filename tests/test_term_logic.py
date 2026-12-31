import unittest

from contract_intelligence.commercial_review import review


def assess(a, b, role="customer"):
    return review({"action": "review", "role": role, "objective": "Validate timing.",
                   "documents": [{"id": key, "version": "v2", "text": "1.1 " + text}
                                 for key, text in (("MSA", a), ("Order", b))]})


class Timing(unittest.TestCase):
    def test_bounds(self):
        for clause, strict in [
            ("Customer shall give notice of non-renewal at least {} calendar days before expiry.", 30),
            ("Supplier shall notify the Customer within {} hours after becoming aware of a security incident.", 10),
            ("Customer shall pay undisputed invoices within {} calendar days after receipt of an invoice.", 10),
            ("Supplier must delete all Customer Data within {} business days after termination.", 10),
            ("Customer must reject the Deliverables within {} calendar days after delivery.", 10)]:
            a, b = clause.format(30), clause.format(10)
            report = assess(a, b)
            self.assertEqual(report["status"], "blocked")
            self.assertEqual(report["recommendations"], [])
            row = report["timing"][0]
            self.assertEqual(row["stricter_candidate"], strict)
            self.assertEqual({e["quote"] for e in row["evidence"]}, {"1.1 " + a, "1.1 " + b})
            self.assertNotEqual(row["strategy"], assess(a, b, "supplier")["timing"][0]["strategy"])

    def test_no_assumed_equivalence(self):
        a = "The Customer shall pay undisputed invoices within 5 calendar days after receipt of an invoice."
        b = a.replace("5", "15")
        self.assertTrue(assess(a, b.replace("shall pay", "shall  pay"))["timing"])
        for other in (a, b.replace("Customer", "Supplier"), b.replace("calendar", "business"),
                      b.replace("receipt", "issue"), b.replace("shall", "shall not"), b + " Unless disputed."):
            self.assertFalse(assess(a, other)["timing"])
