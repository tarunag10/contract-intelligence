"""Fictional M01 role reversal and liability arithmetic."""
from itertools import product
import json
import unittest

from contract_intelligence.negotiation import negotiate_cap


M01 = {"role": "customer", "paid_gbp": 10000, "floor_gbp": 60000, "claim_gbp": 80000, "prior_gbp": 0}


class NegotiationTests(unittest.TestCase):
    def test_first_month_and_role_inversion(self):
        customer = negotiate_cap(M01)
        supplier = negotiate_cap(dict(M01, role="supplier"))
        scenarios = customer["calculations"]
        self.assertEqual(scenarios, supplier["calculations"])
        self.assertEqual(scenarios["paid_only"]["within_cap_gbp"], 10000)
        self.assertEqual(scenarios["paid_only"]["above_cap_gbp"], 70000)
        self.assertEqual(scenarios["with_floor"]["within_cap_gbp"], 60000)
        self.assertEqual(scenarios["with_floor"]["above_cap_gbp"], 20000)
        self.assertIn("greater of GBP 60,000", customer["wording"])
        self.assertNotIn("60,000", supplier["wording"])
        for key in ("preferred", "acceptable", "fallback", "walk_away", "rationale", "concession_sought", "wording"):
            self.assertNotEqual(customer[key], supplier[key])
        for result in (customer, supplier):
            self.assertTrue(result["wording"].startswith("8.1 "))
            self.assertIn("Charges actually paid", result["wording"])
            self.assertNotIn("approval", result["wording"])
            self.assertTrue(result["human_approval_required"])
            self.assertTrue(result["draft_only"])
            self.assertFalse(result["external_action_authorised"])
            self.assertFalse(result["mandate_confirmed"])
            self.assertEqual(json.loads(json.dumps(result)), result)

    def test_prior_exhaustion_is_visible_and_never_negative(self):
        result = negotiate_cap(dict(M01, prior_gbp=40000))
        paid = result["calculations"]["paid_only"]
        self.assertEqual(paid["prior_excess_gbp"], 30000)
        self.assertEqual(paid["remaining_gbp"], 0)
        self.assertEqual(result["calculations"]["with_floor"]["within_cap_gbp"], 20000)
        self.assertTrue(result["warnings"])

    def test_small_pools_against_counting_oracle(self):
        for paid, floor, claim, prior in product(range(4), repeat=4):
            data = dict(M01, paid_gbp=paid, floor_gbp=floor, claim_gbp=claim, prior_gbp=prior)
            result = negotiate_cap(data)
            for key, limit in (("paid_only", paid), ("with_floor", max(paid, floor))):
                row = result["calculations"][key]
                self.assertEqual(row["cap_gbp"], limit)
                self.assertEqual(row["remaining_gbp"], len(range(prior, limit)))
                absorbed = len(set(range(limit)).intersection(range(prior, prior + claim)))
                self.assertEqual(row["within_cap_gbp"], absorbed)
                self.assertEqual(row["above_cap_gbp"], claim - absorbed)

    def test_lower_floor_cannot_reduce_cap(self):
        result = negotiate_cap(dict(M01, paid_gbp=100000))
        self.assertEqual(result["calculations"]["paid_only"], result["calculations"]["with_floor"])
        self.assertIn("no increase", result["rationale"])

    def test_no_untrusted_authority_or_implicit_role(self):
        for bad in (None, [], {}, dict(M01, role="buyer"), dict(M01, role=None),
                    dict(M01, approved=True), dict(M01, currency="EUR"), dict(M01, external_action_authorised=True)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                negotiate_cap(bad)
        for field in set(M01) - {"role"}:
            for bad in (True, -1, 1.0, "100", None, 10**30):
                with self.subTest(field=field, bad=bad), self.assertRaises(ValueError):
                    negotiate_cap(dict(M01, **{field: bad}))
