import copy
import hashlib
import unittest
from itertools import product

from contract_intelligence.transaction_drafts import draft


class TransactionDraftTests(unittest.TestCase):
    def setUp(self):
        self.forms = {row["id"]: row for row in draft({"action": "catalogue"})["forms"]}

    def test_every_option_and_role(self):
        self.assertEqual(set(self.forms), {"COR-01", "COR-03", "FIN-01", "FIN-06", "JVT-02"})
        for form in self.forms.values():
            texts = set()
            left, right = form["options"]
            for a, b in product(left["choices"], right["choices"]):
                data = copy.deepcopy(form["example"])
                data["variants"] = {left["id"]: a, right["id"]: b}
                if a == "retention":
                    data["answers"].update(retained=30000, release_date="2028-02-29")
                before = copy.deepcopy(data)
                x = draft(data)
                y = draft(dict(data, role=form["roles"][1]))
                self.assertEqual(data, before)
                self.assertEqual(x["status"], "draft")
                self.assertFalse(x["blockers"])
                self.assertFalse(x["external_action_authorised"])
                self.assertEqual(x["sha256"], hashlib.sha256(x["text"].encode()).hexdigest())
                self.assertEqual(x["text"], y["text"])
                self.assertNotIn("DRAFT_FOR", x["text"])
                self.assertEqual(x["counterparty"], y["role"])
                self.assertEqual([c["number"] for c in x["clauses"]], list(range(1, len(x["clauses"])+1)))
                for p, q in zip(x["negotiation"], y["negotiation"], strict=False):
                    self.assertEqual(p["position"], q["counterparty"])
                    self.assertNotEqual(p["position"], q["position"])
                    self.assertTrue(p["escalation"] and p["fallback"])
                texts.add(x["text"])
            self.assertEqual(len(texts), 4)

    def test_missing_answers_and_elections(self):
        for form in self.forms.values():
            request = form["example"]
            for key in ["answers", "variants"]:
                for field in request[key]:
                    invalid = copy.deepcopy(request)
                    del invalid[key][field]
                    result = draft(invalid)
                    self.assertTrue(result["blockers"])
                    self.assertFalse(result["text"] or result["sha256"] or result["clauses"])
            with self.assertRaises(ValueError):
                draft(dict(request, role="customer"))

    def test_conditional_price_and_dates(self):
        request = draft({"action": "example"})
        request["variants"]["payment"] = "retention"
        self.assertEqual(len(draft(request)["blockers"]), 2)
        request["answers"].update(retained=45000, release_date="2028-01-10")
        self.assertIn("GBP 255,000", draft(request)["text"])
        for amount, day in [(300000, "2028-01-01"), (10, "2027-12-31"), (1, "2028-02-31"), (True, "2028-01-01")]:
            request["answers"].update(retained=amount, release_date=day)
            self.assertEqual(draft(request)["status"], "blocked")
        request["variants"]["payment"] = "cash"
        self.assertEqual(draft(request)["status"], "blocked")

    def test_cross_field_and_numeric_controls(self):
        for key, edits in [("COR-03", {"majority_pct": 50}), ("COR-01", {"cap": 9999999}),
                           ("JVT-02", {"share_a": 100}), ("FIN-01", {"rate_bps": -1}),
                           ("FIN-06", {"debtor": "Sample Creditor Ltd"}), ("FIN-01", {"principal": True}),
                           ("FIN-01", {"law": "Trial\nClause 7.1"}), ("FIN-01", {"start": "2028-01-01"})]:
            req = copy.deepcopy(self.forms[key]["example"])
            req["answers"].update(edits)
            self.assertEqual(draft(req)["status"], "blocked")
        self.assertIn("5.25%", draft(self.forms["FIN-01"]["example"])["text"])
        self.assertIn("45% to Partner B", draft(self.forms["JVT-02"]["example"])["text"])
