"""Regression examples for document-qualified and attachment-local numbering."""
import hashlib
import unittest

from contract_intelligence.clause_dependencies import clause_impact


def record(name, text):
    return {"id": name, "text": text, "sha256": hashlib.sha256(text.encode()).hexdigest(), "version": "v1"}


def check(msa, sla, changed="MSA:8.1", stale=False):
    documents = [record("MSA", msa), record("SLA", sla)]
    if stale:
        documents[0]["text"] += " changed"
    return clause_impact({"expected": ["MSA", "SLA"], "documents": documents, "changed": [changed], "terms": []})


class CrossDocumentTests(unittest.TestCase):
    def test_explicit_reference_and_transitive_impact(self):
        text = "8.1 Local.\r\n9 Credits under clause 8.1 of MSA.\r\n10 Follow clause 9."
        result = check("8.1 Ceiling.", text)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["impacted"], ["SLA:9", "SLA:10"])
        edge = result["edges"][0]
        self.assertEqual(edge["target"], "MSA:8.1")
        self.assertEqual(edge["token"], "clause 8.1 of MSA")
        self.assertTrue(text.startswith(edge["token"], edge["offset"]))

    def test_unknown_or_malformed_does_not_match_local(self):
        for qualifier in ["of Missing", "of msa", "of MSA-other", "of MSA/other", "of the", "of"]:
            with self.subTest(qualifier=qualifier):
                result = check("8.1 Ceiling.", "8.1 Local.\n9 See clause 8.1 " + qualifier + ".")
                self.assertEqual(result["status"], "review_required")
                self.assertFalse(result["edges"])

    def test_stale_ambiguous_and_missing(self):
        for msa, stale in [("8.1 Fee.", True), ("8.1 A\n8.1 B", False), ("2 Other.", False)]:
            result = check(msa, "8.1 Local.\n9 See section 8.1 of the MSA.", stale=stale)
            self.assertFalse(result["edges"])
            self.assertFalse(result["impacted"])
            self.assertEqual(result["status"], "review_required")

    def test_scoped_numbers(self):
        text = ("1 Root.\nSchedule 1 - Credits\n1 Credit.\n2 See paragraph 1.\n"
                "Schedule 2 - Pricing\n1 Price.\n2 See paragraph 1.\n3 See clause 8.1 of the MSA.")
        result = check("8.1 Scope.", text, "SLA:schedule 1:1")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["impacted"], ["SLA:schedule 1:2"])
        self.assertEqual([e["target"] for e in result["edges"]], ["SLA:schedule 1:1", "SLA:schedule 2:1", "MSA:8.1"])

    def test_missing_attachment_number_never_resolves_main(self):
        result = check("8.1 Scope.", "1 Main.\nSchedule 1\n2 See paragraph 1.")
        self.assertFalse(result["edges"])
        self.assertEqual(result["findings"][0]["code"], "broken_reference")

    def test_named_qualification_and_exact_nested_token(self):
        text = "2 See paragraph 1 of Schedule 1 of MSA.\n3 See Schedule 1 of MSA.\nSchedule 1\n1 Local."
        result = check("Schedule 1\n1 Credit.", text, "MSA:schedule 1:1")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["impacted"], ["SLA:2"])
        self.assertEqual([e["target"] for e in result["edges"]], ["MSA:schedule 1:1", "MSA:schedule 1"])
        self.assertEqual(result["edges"][0]["token"], "paragraph 1 of Schedule 1 of MSA")

    def test_duplicate_parent_cannot_supply_child(self):
        result = check("Schedule 1\n1 A.\nSchedule 1\n2 B.", "1 See paragraph 1 of Schedule 1 of MSA.", "MSA:schedule 1:1")
        self.assertEqual(result["status"], "review_required")
        self.assertFalse(result["edges"])
        self.assertFalse(result["impacted"])

    def test_leading_reference_is_not_heading(self):
        result = check("8.1 Ceiling.", "1 Credits.\nClause 8.1 of MSA applies.")
        self.assertEqual(result["impacted"], ["SLA:1"])
        self.assertEqual(result["status"], "ok")
