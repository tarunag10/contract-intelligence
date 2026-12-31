import re
import unittest

from contract_intelligence.services_pack import assemble_pack


ANSWERS = dict(customer="Northstar Sample Customer", supplier="Lantern Sample Supplier",
               start_date="2027-01-01", monthly_fee_gbp=10000, term_months=12)


class ServicesPackTests(unittest.TestCase):
    def test_m01_numbering_and_incorporation(self):
        answers = ANSWERS.copy()
        pack = assemble_pack(answers)
        self.assertEqual(ANSWERS, answers)
        self.assertEqual(pack, assemble_pack(dict(reversed(list(answers.items())))))
        self.assertEqual(set(pack), set("MSA SLA SOW NDA SAAS DPA SECURITY PRICE CHANGE EXIT".split()))
        for key, text in pack.items():
            self.assertRegex(pack["MSA"], rf"\b{key}\b")
            labels = []
            for line in text.splitlines()[1:]:
                self.assertRegex(line, r"^\d+\.\d+ \S")
                labels.append(line.split()[0])
            self.assertEqual(len(labels), len(set(labels)))
            for number, target in re.findall(r"clause (\d+\.\d+) of ([A-Z]+)", text):
                self.assertIn("\n" + number + " ", pack[target])
        self.assertIn('1.1 "Charges" means', pack["MSA"])
        self.assertIn("8.1 The Supplier's total aggregate liability under this Agreement shall not exceed "
                      "the Charges actually paid in the twelve months preceding the event giving rise to the claim.",
                      pack["MSA"].splitlines())
        self.assertIn("Schedule 1", pack["MSA"])
        self.assertTrue(pack["SLA"].startswith("Schedule 1 - Service levels\n"))
        for key in ("MSA", "SLA"):
            self.assertIn("clause 8.1 of MSA", pack[key])
        self.assertIn("GBP 10,000", pack["PRICE"])

    def test_variable_inputs_do_not_change_fixed_drafting(self):
        original = assemble_pack(ANSWERS)
        revised = assemble_pack(dict(ANSWERS, customer="Café & Co", supplier="Sample B",
                                     start_date="2028-02-29", monthly_fee_gbp=2500, term_months=1))
        self.assertEqual({"PRICE", "MSA"}, {key for key in revised if revised[key] != original[key]})
        self.assertIn("Café & Co", revised["MSA"])
        self.assertIn("Sample B", revised["MSA"])
        self.assertIn("1 month unless", revised["MSA"])
        self.assertIn("GBP 2,500", revised["PRICE"])
        for key in ("MSA", "PRICE"):
            self.assertIn("2028-02-29", revised[key])
            self.assertNotIn("2027-01-01", revised[key])

    def test_refuse_incomplete_or_malformed_answers(self):
        bad = [None, [], dict(ANSWERS, extra=1)]
        for key in ANSWERS:
            bad.append({k: v for k, v in ANSWERS.items() if k != key})
        for key, values in {
            "supplier": ["", "  ", 123, "A\n8.1 inserted text", "A\u202eB", "B" * 121, "northstar  sample customer"],
            "customer": [None, "{customer}", "123"],
            "start_date": [True, "2027-02-29", "20270101", "2027-1-1"],
            "monthly_fee_gbp": [True, 0, -1, 2.1, "10000", 1_000_000_001],
            "term_months": [True, 0, -1, 121, 12.0],
        }.items():
            bad.extend(dict(ANSWERS, **{key: value}) for value in values)
        for value in bad:
            with self.subTest(value=value), self.assertRaises(ValueError):
                assemble_pack(value)
