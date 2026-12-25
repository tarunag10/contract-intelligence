import copy
import hashlib
import unittest

from contract_intelligence.round_diff import compare_rounds
from contract_intelligence.services_pack import assemble_pack


class RoundDiffTests(unittest.TestCase):
    def setUp(self):
        self.base = assemble_pack(dict(customer="Fictional Café", supplier="Sample B", start_date="2027-01-01",
                                       monthly_fee_gbp=10000, term_months=12))
        self.offer = dict(self.base, MSA=self.base["MSA"].replace("the Charges actually paid", "GBP 60,000 or the Charges paid"))
        self.counter = dict(self.base, SLA=self.base["SLA"].replace("They do not extinguish other remedies.",
                                                                  "They are the exclusive remedy."))

    def test_reversion_and_exclusivity(self):
        snapshot = copy.deepcopy((self.base, self.offer, self.counter))
        result = compare_rounds(self.base, self.offer, self.counter)
        self.assertEqual(result["blockers"], [])
        self.assertEqual([(row["unit"], row["state"]) for row in result["changes"]],
                         [("MSA:8.1", "reverted"), ("SLA:2.2", "new")])
        for row in result["changes"]:
            doc, label = row["unit"].split(":")
            for version, pack in zip(("v1", "v2", "v3"), snapshot, strict=False):
                self.assertIn(row[version], pack[doc].splitlines())
                self.assertTrue(row[version].startswith(label + " "))
        self.assertEqual([d["document"] for d in result["comparisons"]["v1_to_v3"]], ["SLA"])
        self.assertEqual([d["document"] for d in result["comparisons"]["v2_to_v3"]], ["MSA", "SLA"])
        self.assertEqual(result["hashes"]["v1"]["MSA"], hashlib.sha256(self.base["MSA"].encode()).hexdigest())
        self.assertEqual(snapshot, (self.base, self.offer, self.counter))

    def test_retained_countered_and_unchanged(self):
        self.assertFalse(compare_rounds(self.base, self.base, self.base)["changes"])
        for state, text in (("retained", self.offer["MSA"]), ("countered", self.offer["MSA"].replace("60,000", "35,000"))):
            result = compare_rounds(self.base, self.offer, dict(self.base, MSA=text))
            self.assertEqual(result["blockers"], [])
            self.assertEqual(result["changes"][0]["state"], state)

    def test_out_of_scope_edits_in_either_round(self):
        for doc in self.base:
            illegal = dict(self.offer)
            illegal[doc] = illegal[doc].replace("1.1 ", "1.1 Amended ", 1)
            for packs in [(self.base, illegal, self.base), (self.base, self.offer, illegal)]:
                result = compare_rounds(*packs)
                self.assertTrue(result["blockers"])
                self.assertIn(doc + ":1.1", {change["unit"] for change in result["changes"]})
        self.assertTrue(compare_rounds(self.base, self.counter, self.counter)["blockers"])

    def test_missing_extra_document_in_every_version(self):
        for index in range(3):
            for key in ("MSA", "PRICE", "EXTRA"):
                packs = [self.base.copy() for _ in range(3)]
                if key == "EXTRA":
                    packs[index][key] = "Unlisted"
                else:
                    del packs[index][key]
                result = compare_rounds(*packs)
                self.assertTrue(any(key in reason for reason in result["blockers"]))
                self.assertTrue(any(d["document"] == key for pair in result["comparisons"].values() for d in pair))

    def test_shape_drift_even_in_identically_damaged_snapshots(self):
        for doc, label in (("MSA", "8.1"), ("SLA", "2.2")):
            lines = self.base[doc].splitlines()
            index = next(i for i, line in enumerate(lines) if line.startswith(label + " "))
            swapped = lines.copy()
            swapped[index], swapped[index - 1] = swapped[index - 1], swapped[index]
            for altered in (lines[1:], lines + [lines[index]], lines[:index] + lines[index+1:], swapped,
                            ["Changed title"] + lines[1:], lines + [""], lines[:index] + [label + " "] + lines[index+1:]):
                pack = {**self.base, doc: "\n".join(altered)}
                self.assertTrue(compare_rounds(pack, pack, pack)["blockers"])

    def test_invisible_line_change_is_evidenced(self):
        text = self.counter["SLA"].replace("exclusive remedy.\n", "exclusive remedy.\r\n")
        result = compare_rounds(self.base, self.offer, dict(self.counter, SLA=text))
        self.assertTrue(result["blockers"])
        self.assertTrue(result["comparisons"]["v1_to_v3"][0]["after"].endswith("\r\n"))

    def test_terminal_unicode_line_break_is_blocked(self):
        altered = dict(self.base, PRICE=self.base["PRICE"] + "\u2028")
        result = compare_rounds(self.base, self.base, altered)
        self.assertTrue(result["blockers"])
        self.assertEqual(result["comparisons"]["v1_to_v3"][0]["document"], "PRICE")
