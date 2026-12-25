import itertools
import unittest

from contract_intelligence.exposure import calculate


class ExposureTests(unittest.TestCase):
    def setUp(self):
        self.req = calculate({"action": "example"})

    def test_example(self):
        result = calculate(self.req)
        self.assertEqual([r["applied"] for r in result["allocations"]], [30000, None, 30000])
        self.assertEqual(result["fee_total"], 10000)
        self.assertEqual(result["excluded_total"], 45000)
        self.assertEqual(result["notice_cutoff"], 335)
        self.assertFalse(result["external_action_authorised"])

    def test_exhaustive_small_pools_against_unit_consumption(self):
        kinds = ("ordinary", "nested", "excluded")
        for cap, sub, first, second in itertools.product(range(4), range(4), kinds, kinds):
            claims = [{"kind": first, "amount": 2}, {"kind": second, "amount": 3}]
            result = calculate(dict(self.req, fees=[], floor=cap, subcap=sub, claims=claims))
            overall, category = list(range(cap)), list(range(sub))
            outside = 0
            for claim, row in zip(claims, result["allocations"], strict=False):
                if claim["kind"] == "excluded":
                    outside += claim["amount"]
                    self.assertIsNone(row["applied"])
                    continue
                before = len(overall)
                for _ in range(claim["amount"]):
                    if not overall or (claim["kind"] == "nested" and not category):
                        break
                    overall.pop()
                    if claim["kind"] == "nested":
                        category.pop()
                self.assertEqual(row["applied"], before - len(overall))
            self.assertEqual((len(overall), len(category), outside),
                             (result["remaining"], result["subcap_remaining"], result["excluded_total"]))

    def test_windows_and_cutoffs(self):
        fees = [{"day": d, "amount": 2**d} for d in range(6)]
        r = calculate(dict(self.req, window_start=1, window_end=4, fees=fees, floor=1, notice_days=365))
        self.assertEqual(r["aggregate"], 14)
        self.assertEqual(r["notice_cutoff"], 0)
        r = calculate(dict(self.req, notice_days=366))
        self.assertEqual(r["status"], "blocked")
        self.assertIsNone(r["notice_cutoff"])

    def test_invalid_data(self):
        for override in ({"claims": [{"kind": "unknown", "amount": 0}]}, {"floor": True},
                         {"window_end": 0}, {"currency": "gbp"}, {"subcap": 0.5}, {"fees": [{}]},
                         {"fees": [{"day": 365, "amount": -1}]}, {"notice_days": -1},
                         {"claims": self.req["claims"] * 34}, {"unexpected": 0}):
            with self.assertRaises(ValueError):
                calculate(dict(self.req, **override))
