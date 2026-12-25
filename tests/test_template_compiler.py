"""Exhaustive synthetic studio controls using the installed package API."""
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from contract_intelligence.readiness import BLOCKED, DRAFT
from contract_intelligence.template_compiler import studio


def render(form, **kw):
    return studio(dict({"action": "render", "form_id": form["id"], "answers": form["example"]}, **kw))


class StudioTests(unittest.TestCase):
    def setUp(self):
        data = studio({"action": "catalogue"})
        self.forms = {item["id"]: item for item in data["forms"]}
        self.families = {item["id"] for item in data["families"]}
        self.assertEqual(len(self.forms), len(data["forms"]))
        self.assertEqual(len(self.families), len(data["families"]))

    def test_all_variants_deterministic_and_offline(self):
        with patch("socket.socket.connect", side_effect=AssertionError("unexpected network")):
            for key, form in self.forms.items():
                with self.subTest(key=key):
                    self.assertEqual(len(set(form["clauses"])), len(form["clauses"]))
                    for side in ("customer", "balanced", "supplier"):
                        choices = dict.fromkeys(form["clauses"], side)
                        result = render(form, variants=choices)
                        self.assertEqual(result, render(form, variants=dict(reversed(list(choices.items())))))
                        self.assertEqual(result["sha256"], hashlib.sha256(result["text"].encode()).hexdigest())
                        self.assertTrue(result["complete"])
                        self.assertEqual(result["status"], DRAFT)
                        self.assertTrue(result["human_approval_required"])
                        self.assertFalse(result["external_action_authorised"])
                        self.assertNotIn("{", result["text"])
                        self.assertNotIn("[", result["text"])
                        self.assertNotIn(DRAFT, result["text"])
                        self.assertEqual([c["id"] for c in result["clauses"]], form["clauses"])
                        for item in result["clauses"]:
                            self.assertEqual(item["variant"], side)
                            self.assertIn(f"\n{item['number']}. ", result["text"])

    def test_one_answer_missing_never_uses_example(self):
        for form in self.forms.values():
            for key in form["example"]:
                answers = dict(form["example"])
                del answers[key]
                result = render(form, answers=answers)
                self.assertFalse(result["complete"])
                self.assertIn("Missing " + key, result["blockers"])
                self.assertIn(f"[{key}]", result["text"])
                self.assertEqual(result["status"], BLOCKED)

    def test_every_family_and_related_link(self):
        self.assertGreaterEqual(len(self.families), 40)
        self.assertEqual(self.families, {c for form in self.forms.values() for c in form["clauses"]})
        for code in self.families:
            customer, supplier = [studio(dict(action="options", clause_id=code, role=role))
                                  for role in ("customer", "supplier")]
            self.assertEqual(customer["counterparty_wording"], supplier["wording"])
            self.assertEqual(len({customer["wording"], supplier["wording"], customer["acceptable"]}), 3)
            for key in ("preferred", "fallback", "rationale", "concession_sought", "walk_away"):
                self.assertNotEqual(customer[key], supplier[key])
            self.assertTrue(set(customer["dependencies"]) <= self.families)
            self.assertFalse(customer["mandate_confirmed"])
            self.assertFalse(supplier["external_action_authorised"])

    def test_targeted_clause_only_changes_one_paragraph(self):
        form = self.forms["COM-01"]
        old = render(form)["text"].splitlines()
        new = render(form, variants={"PB-LIAB-CAP": "supplier"})["text"].splitlines()
        self.assertEqual(len(old), len(new))
        self.assertEqual(sum(a != b for a, b in zip(old, new, strict=False)), 1)
        self.assertIn("does not reset", "\n".join(new))

    def test_malformed_input_and_unsafe_markup(self):
        form = self.forms["COM-01"]
        for field, value in (("price", False), ("price", 2.5), ("price", -1), ("price", 10**20),
                             ("start", "2027-02-29"), ("scope", "ABC\n9. Do something"),
                             ("scope", "<script>alert()</script>"), ("scope", "{customer}"),
                             ("scope", "A" * 301), ("other", "a")):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                render(form, answers=dict(form["example"], **{field: value}))
        for kwargs in ({"variants": {"PB-TRAINING": "supplier"}}, {"variants": {"PB-LIAB-CAP": "client"}},
                       {"form_id": "../etc"}, {"approved": True}, {"answers": []}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                render(form, **kwargs)
        for bad in (None, {}, {"action": "catalogue", "path": "other"},
                    {"action": "options", "role": "neutral", "clause_id": "PB-LIAB-CAP"}):
            with self.assertRaises(ValueError):
                studio(bad)

    def test_cross_field_blockers_and_formatting(self):
        form = self.forms["COM-02"]
        answers = dict(form["example"], delivery="2026-01-01", customer="Sample Co", supplier="sample  co")
        self.assertEqual(len(render(form, answers=answers)["blockers"]), 2)
        self.assertIn("99.50%", render(self.forms["TEC-08"])["text"])
        self.assertIn("GBP 120,000", render(form)["text"])

    def test_examples(self):
        for path in (Path(__file__).parents[1] / "examples" / "studio").glob("*.json"):
            result = studio(json.loads(path.read_text(encoding="utf-8")))
            self.assertTrue(result["draft_only"])
