import copy
from hashlib import sha256
from pathlib import Path
import re
import unittest

from contract_intelligence.precedents import compile_form
from contract_intelligence.precedent_terms import BARGAINS
from contract_intelligence.readiness import BLOCKED, DRAFT


class PrecedentTests(unittest.TestCase):
    def setUp(self):
        self.forms = compile_form({"action": "catalogue"})["forms"]

    def test_pinned_backlog_and_independent_wording(self):
        source = Path(__file__).resolve().parents[1] / "docs/build/03-forms.md"
        ids = re.findall(r"^- ([A-Z]{3}-\d{2}) · (.+)$", source.read_text(encoding="utf8"), re.M)
        self.assertEqual(171, len(ids))
        self.assertEqual(dict(ids), {f["id"]: f["title"] for f in self.forms})
        clauses = set()
        for form in self.forms:
            with self.subTest(key=form["id"]):
                case = form["example"]
                case["answers"]["term"] = "TEST-VALUE"
                result = compile_form(case)
                wording = result["clauses"][0]["text"]
                self.assertEqual(1, wording.count("TEST-VALUE"))
                self.assertNotIn("@", wording)
                clauses.add(wording)
        self.assertEqual(171, len(clauses))

    def test_all_examples_and_role_switches(self):
        for form in self.forms:
            with self.subTest(key=form["id"]):
                case = form["example"]
                self.assertEqual(case, compile_form({"action": "example", "form_id": form["id"]}))
                saved = copy.deepcopy(case)
                result = compile_form(case)
                self.assertEqual(saved, case)
                self.assertEqual(result["status"], DRAFT)
                self.assertEqual(result["sha256"], sha256(result["text"].encode()).hexdigest())
                self.assertFalse(result["external_action_authorised"])
                self.assertFalse(result["legal_sources_checked"])
                self.assertTrue(result["human_approval_required"])
                self.assertNotIn(case["answers"]["objective"], result["text"])
                self.assertIn(form["review_dependency"], result["decisions"][-3])
                for role in form["roles"][1:]:
                    other = compile_form(dict(case, role=role))
                    self.assertEqual(other["text"], result["text"])
                    self.assertNotEqual(other["negotiation"], result["negotiation"])
                    if form["id"] in BARGAINS:
                        self.assertNotEqual(other["negotiation"][0]["fallback"], result["negotiation"][0]["fallback"])

    def test_every_required_field_and_ambiguous_party(self):
        for form in self.forms:
            case = form["example"]
            for field in form["fields"]:
                with self.subTest(key=form["id"], field=field["id"]):
                    answers = case["answers"].copy()
                    del answers[field["id"]]
                    result = compile_form(dict(case, answers=answers))
                    self.assertEqual(result["status"], BLOCKED)
                    self.assertTrue(result["blockers"])
                    self.assertFalse(result["text"] or result["sha256"] or result["clauses"])
            case["answers"]["party_2"] = case["answers"]["party_1"].upper()
            self.assertEqual(compile_form(case)["status"], BLOCKED)

    def test_no_dispatch_or_unsupported_overrides(self):
        for key in ("LIF-08", "LIF-09", "LIF-10", "LIF-11"):
            case = compile_form({"action": "example", "form_id": key})
            self.assertIn("Do not serve", compile_form(case)["decisions"][0])
            for override in ({"action": "send"}, {"role": "CEO"}, {"form_id": "X"}, {"approve": True},
                             {"answers": dict(case["answers"], override="yes")}):
                with self.assertRaises(ValueError):
                    compile_form({**case, **override})

    def test_literal_values_and_invalid_text(self):
        case = compile_form({"action": "example"})
        for term in ("", "unknown", "x\ny", "x\u202ey", "x" * 1001, [], 7):
            case["answers"]["term"] = term
            self.assertEqual(compile_form(case)["status"], BLOCKED)
        case["answers"]["term"] = "{objective} and @"
        self.assertIn("{objective} and @", compile_form(case)["text"])
