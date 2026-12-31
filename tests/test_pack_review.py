"""Synthetic cross-document decisions and source fidelity."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from contract_intelligence.pack_review import review
from contract_intelligence.template_compiler import studio


class PackTests(TestCase):
    def setUp(self):
        self.body = review({"action": "example"})
        self.docs = {doc["form_id"]: doc for doc in self.body["documents"]}

    def assert_blocked(self, code):
        report = review(self.body)
        self.assertFalse(report["complete"])
        self.assertNotIn("text", report)
        self.assertTrue(report["blockers"])
        issue = next(item for item in report["findings"] if item["code"] == code)
        self.assertTrue(issue["decision"])
        return issue

    def test_full_ledger_quotes_and_no_input_mutation(self):
        before = deepcopy(self.body)
        with patch("socket.socket.connect", side_effect=AssertionError("network")):
            result = review(self.body)
        self.assertEqual(self.body, before)
        self.assertTrue(result["complete"], result["blockers"])
        self.assertFalse(result["external_action_authorised"])
        self.assertEqual(result["sha256"], sha256(result["text"].encode()).hexdigest())
        for key, doc in self.docs.items():
            rendered = studio(dict(action="render", **doc))
            self.assertIn(rendered["text"], result["text"])
            rows = [row for row in result["coverage"] if row["form_id"] == key]
            self.assertEqual(len(rows), len(rendered["text"].split("\n\n")) - 1)
            for row in rows:
                self.assertEqual(row["sha256"], rendered["sha256"])
                self.assertIn(row["quote"], rendered["text"])
                self.assertTrue(row["quote"].startswith(f"{row['number']}. "))
        self.assertTrue(result["dependencies"])
        self.assertIn("duplicate_position", [f["code"] for f in result["findings"]])
        self.body["documents"].reverse()
        self.assertEqual(review(self.body), result)

    def test_conflicting_commercial_terms(self):
        for name, value, code in (("price", 1, "price_conflict"), ("scope", "different", "scope_conflict"),
                                  ("customer", "Different Co", "customer_conflict"),
                                  ("start", "2027-01-02", "start_conflict")):
            answers = self.docs["COM-20"]["answers"]
            old = answers[name]
            answers[name] = value
            issue = self.assert_blocked(code)
            self.assertEqual({r["form_id"] for r in issue["evidence"]}, {"COM-20", "COM-01"})
            for item in issue["evidence"]:
                source = studio(dict(action="render", **self.docs[item["form_id"]]))
                self.assertIn(item["quote"], source["text"])
            answers[name] = old

    def test_missing_and_unranked(self):
        doc = self.docs["DAT-10"]
        self.body["documents"].remove(doc)
        self.assert_blocked("missing_document")
        self.body["precedence"].remove("DAT-10")
        self.assert_blocked("required_schedule")
        self.body["documents"].append(doc)
        self.assert_blocked("unranked_document")

    def test_duplicate_scope_and_variant(self):
        self.docs["COM-20"]["variants"] = {"PB-IP": "supplier"}
        self.assert_blocked("position_conflict")
        self.body["documents"].append(self.docs["COM-20"])
        with self.assertRaises(ValueError):
            review(self.body)

    def test_dates_missing_and_incorrect_parent(self):
        answers = self.docs["COM-20"]["answers"]
        answers["delivery"] = "2028-01-01"
        self.assert_blocked("delivery_outside_term")
        del answers["delivery"]
        self.assert_blocked("incomplete_form")
        answers["parent"] = "other terms"
        self.assert_blocked("parent_mismatch")

    def test_malformed(self):
        for obj in ([], {}, dict(self.body, approved=True), dict(self.body, precedence=["COM-01", "COM-01"]),
                    dict(self.body, documents=[]), dict(self.body, documents=[{"form_id": "ZZ"}]),
                    dict(self.body, precedence=[None, "DAT-01"])):
            with self.assertRaises(ValueError):
                review(obj)

    def test_synthetic_fixtures(self):
        root = Path(__file__).parent / "fixtures" / "studio_pack"
        for name, expected in (("complete", True), ("conflicts", False)):
            item = json.loads((root / (name + ".json")).read_text(encoding="utf-8"))
            self.assertEqual(review(item)["complete"], expected)

    def test_backup_retention_versus_processor_deletion(self):
        self.docs["LIF-12"]["variants"]["PB-RETURN"] = "supplier"
        issue = self.assert_blocked("retention_conflict")
        self.assertEqual([item["form_id"] for item in issue["evidence"]], ["DAT-01", "LIF-12"])

    def test_same_pack_new_precedence_changes_snapshot(self):
        old = review(self.body)
        self.body["precedence"][1], self.body["precedence"][2] = self.body["precedence"][2], self.body["precedence"][1]
        new = review(self.body)
        self.assertTrue(new["complete"])
        self.assertNotEqual(old["snapshot_sha256"], new["snapshot_sha256"])
        self.assertNotEqual(old["sha256"], new["sha256"])

    def test_saas_cross_family_credit_and_suspension(self):
        forms = {item["id"]: item["example"] for item in studio({"action": "catalogue"})["forms"]}
        order = ["TEC-01", "TEC-07", "TEC-08"]
        docs = [{"form_id": key, "answers": forms[key]} for key in order]
        for doc in docs[1:]:
            doc["answers"]["parent"] = "TEC-01"
        self.body.update(documents=docs, precedence=order)
        self.assertTrue(review(self.body)["complete"])
        docs[0]["variants"] = {"PB-PAYMENT": "customer", "PB-DISPUTE": "customer", "PB-SUSPEND": "supplier"}
        self.assert_blocked("credit_timing")
        self.assert_blocked("suspension_conflict")
