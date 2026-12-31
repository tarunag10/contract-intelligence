import hashlib
import json
import unittest
from pathlib import Path

from contract_intelligence.clause_dependencies import clause_impact


def record(name, text):
    return {"id": name, "version": "v1", "text": text,
            "sha256": hashlib.sha256(text.encode()).hexdigest()}


class ImpactTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((Path(__file__).resolve().parents[1] / "examples/clause-impact.json").read_text())

    def test_transitive(self):
        result = clause_impact(self.data)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["impacted"], ["MSA:8.1", "MSA:8.2", "MSA:9.1"])
        self.assertEqual(result["edges"][0]["kind"], "uses_term")
        self.assertFalse(result["external_action_authorised"])
        self.assertFalse(result["review_complete"])

    def test_missing_and_stale(self):
        self.data["documents"][1]["text"] += " amended"
        result = clause_impact(self.data)
        self.assertIn("hash_mismatch", {f["code"] for f in result["findings"]})
        self.assertNotIn("SLA:schedule 1", {u["id"] for u in result["units"]})
        self.data["documents"].pop()
        result = clause_impact(self.data)
        self.assertEqual(result["status"], "review_required")
        self.assertIn("missing_document", {f["code"] for f in result["findings"]})

    def test_ambiguous(self):
        self.data["documents"][0] = record("MSA", '1.1 "Charges" means fees.\n1.1 "Charges" means costs.\n8.1 Pay Charges.')
        result = clause_impact(self.data)
        self.assertIn("duplicate_unit", {f["code"] for f in result["findings"]})
        self.assertEqual(result["impacted"], [])

    def test_scope_cycles_and_offsets(self):
        text = "Preamble\r\n1.1 See clause 2.1.\r\n2.1 See clause 1.1.\r\n3.1 Pay Charges."
        self.data["documents"][0] = record("MSA", text)
        result = clause_impact(self.data)
        self.assertEqual(result["impacted"], ["MSA:2.1"])
        self.assertEqual({f["code"] for f in result["findings"]}, {"cycle", "undefined_term"})
        units = [u for u in result["units"] if u["document_id"] == "MSA"]
        self.assertEqual("".join(text[u["start"]:u["end"]] for u in units), text)
        self.assertEqual(units[0]["kind"], "preamble")

    def test_multiple_versions_and_unknown_target(self):
        self.data["documents"].append(dict(self.data["documents"][0], version="v2"))
        with self.assertRaises(ValueError):
            clause_impact(self.data)
        self.data["documents"].pop()
        self.data["changed"] = ["MSA:4.9"]
        self.assertIn("unknown_change", {f["code"] for f in clause_impact(self.data)["findings"]})

    def test_repeated_definition_and_broken_ref(self):
        self.data["documents"][0] = record("MSA", '1.1 "Charges" means fees.\n1.2 "Charges" means costs.\n8.1 Pay Charges under clause 6.')
        result = clause_impact(self.data)
        self.assertIn("ambiguous_term", {f["code"] for f in result["findings"]})
        self.assertIn("broken_reference", {f["code"] for f in result["findings"]})
        self.assertFalse(result["impacted"])

    def test_schedule_change_and_ambiguous_schedule(self):
        self.data["changed"] = ["SLA:schedule 1"]
        result = clause_impact(self.data)
        self.assertEqual(result["impacted"], ["MSA:9.1"])
        self.data["expected"].append("OTHER")
        self.data["documents"].append(record("OTHER", "Schedule 1\r\nUnrelated credits"))
        result = clause_impact(self.data)
        self.assertFalse(result["impacted"])
        self.assertIn("ambiguous_reference", {x["code"] for x in result["findings"]})

    def test_document_scoped_terms_and_exact_edge_tokens(self):
        self.data["documents"][1] = record("SLA", "Schedule 1\nPayment of Charges.")
        result = clause_impact(self.data)
        self.assertIn("undefined_term", {x["code"] for x in result["findings"]})
        self.assertNotIn("SLA:schedule 1", result["impacted"])
        for edge in result["edges"]:
            text = self.data["documents"][0]["text"]
            self.assertTrue(text.startswith(edge["token"], edge["offset"]))

    def test_invalid_inventory(self):
        for value in ([], ["MSA", "MSA"], ["unlisted"], [True]):
            with self.assertRaises(ValueError):
                clause_impact(dict(self.data, expected=value))
