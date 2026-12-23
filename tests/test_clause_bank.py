import unittest
from hashlib import sha256
from unittest.mock import patch

from contract_intelligence.clause_bank import lookup
from contract_intelligence.role_library import LIBRARY


class ClauseBankTests(unittest.TestCase):
    def setUp(self):
        self.quote = "4.2 No materials shall be deposited."
        self.text = "4.1 General.\n" + self.quote + "\n4.3 Continuity."
        self.source = dict(id="A", version="v2", quote=self.quote, text=self.text,
                           sha256=sha256(self.text.encode()).hexdigest())
        self.payload = dict(action="author", id="CB-SOURCE-ESCROW", role="customer", source=self.source)

    def test_entries_and_variants(self):
        result = lookup({"action": "catalogue"})
        self.assertEqual(result["count"], 150)
        ids = {r["id"] for r in result["families"]}
        self.assertEqual(len(ids - LIBRARY.keys()), 105)
        self.assertEqual(len({r["title"] for r in result["families"]}), 150)
        wording = set()
        for code in ids:
            for role in ("balanced", "supplier", "customer"):
                output = lookup(dict(action="select", id=code, role=role))
                self.assertEqual(output["wording"], output[role])
                self.assertFalse(output["external_action_authorised"])
                self.assertTrue(output["evidence_required"] and output["trade_off"] and output["escalation"])
                wording.add(output["wording"])
        self.assertEqual(len(wording), 450)

    def test_literal_evidence_search(self):
        hits = lookup(dict(action="search", query="escrow"))
        self.assertIn("CB-SOURCE-ESCROW", [h["id"] for h in hits["families"]])
        for hit in hits["families"]:
            self.assertIn("escrow", hit["quote"].lower())
            selected = lookup(dict(action="select", id=hit["id"]))
            self.assertEqual(hit["quote"], selected[hit["field"]])
        self.assertFalse(lookup(dict(action="search", query=".*"))["families"])

    def test_anchored_proposal_offline(self):
        with patch("socket.socket.connect", side_effect=AssertionError("network")):
            item = lookup(self.payload)
        patch_data = item["proposal"]
        self.assertEqual(self.text[patch_data["start"]:patch_data["end"]], self.quote)
        self.assertEqual(patch_data["replacement"], "4.2 " + item["customer"])
        self.assertEqual(self.source["text"], self.text)
        self.assertFalse(item["mandate_confirmed"])

    def test_refuse_changed_or_ambiguous_anchors(self):
        for reason, text, quote in (("missing_quote", self.text, "missing"),
                                   ("ambiguous_quote", self.text + "\n" + self.quote, self.quote),
                                   ("require_one_complete_line", self.text, "materials")):
            change = dict(self.source, text=text, quote=quote, sha256=sha256(text.encode()).hexdigest())
            result = lookup(dict(self.payload, source=change))
            self.assertEqual(result["blockers"], [reason])
            self.assertNotIn("proposal", result)
        self.source["text"] += " altered"
        self.assertEqual(lookup(self.payload)["blockers"], ["hash_mismatch"])

    def test_untrusted_authority(self):
        for bad in (dict(self.payload, approved=True), dict(self.payload, id="unknown"),
                    dict(self.payload, role="lawyer"), dict(action="search", query=None),
                    dict(self.payload, source=dict(self.source, quote=""))):
            with self.assertRaises(ValueError):
                lookup(bad)
