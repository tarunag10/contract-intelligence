"""Test every variant, both represented parties, clean text and actual OOXML revision projections."""
from base64 import b64decode
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import re
import unittest

from docx import Document
from contract_intelligence.agreement import compile_pack as run


FORMS = run({"action": "catalogue"})["forms"]


class Agreements(unittest.TestCase):
    def test_catalogue(self):
        self.assertEqual(len(FORMS), 10)
        self.assertEqual({f["id"] for f in FORMS}, set("PRE-01 PRE-02 PRE-04 COM-01 COM-02 COM-13 TEC-01 TEC-02 TEC-03 CON-02".split()))

    def test_all_elections_and_roles(self):
        for f in FORMS:
            seen = set()
            for choices in product(*(opt["choices"] for opt in f["options"])):
                with self.subTest(form=f["id"], choices=choices):
                    variants = {o["id"]: x for o, x in zip(f["options"], choices, strict=True)}
                    a, b = [run(dict(f["example"], variants=variants, role=r)) for r in f["roles"]]
                    self.assertFalse(a["blockers"] or b["blockers"])
                    self.assertEqual(a["text"], b["text"])
                    self.assertNotIn(a["sha256"], seen)
                    seen.add(a["sha256"])
                    self.assertEqual(a["sha256"], sha256(a["text"].encode()).hexdigest())
                    self.assertTrue(a["human_approval_required"])
                    self.assertFalse(a["external_action_authorised"] or a["legal_approval"])
                    self.assertNotRegex(a["text"], r"[{}]|DRAFT_FOR_|BLOCKED_OR_|\bTBD\b")
                    self.assertGreaterEqual(len(a["sections"]), 17)
                    ids = [x["id"] for x in a["sections"]]
                    self.assertEqual(ids[-2:], ["signature-a", "signature-b"])
                    self.assertIn("schedule-2", ids)
                    for kind, number in re.findall(r"(?i)\b(clause|schedule) (\d+)", a["text"]):
                        self.assertIn(f"{kind.lower()}-{number}", ids)
                    self.assertGreaterEqual(len(a["negotiation"]), 2)
                    for first, second in zip(a["negotiation"], b["negotiation"], strict=True):
                        self.assertEqual(first["position"], second["counterparty"])
                        self.assertNotIn(first["escalation"], a["text"])

    def test_empty_terms_and_invalid_dates(self):
        for f in FORMS:
            for key in ("answers", "variants"):
                for name in f["example"][key]:
                    req = deepcopy(f["example"])
                    del req[key][name]
                    blocked = run(req)
                    self.assertTrue(blocked["blockers"], (f["id"], name))
                    self.assertFalse(blocked["text"] or blocked["sections"])
            for patch in ({"party_b": "FICTIONAL   Rowan Ltd"}, {"law": "TBD"}, {"forum": "[country]"},
                          {"end_date": "2026-12-31"}, {"start_date": "2027-02-29"}, {"address_a": "x\ny"}):
                req = deepcopy(f["example"])
                req["answers"].update(patch)
                result = run(dict(action="word", draft=req))
                self.assertTrue(result["blockers"])
                self.assertNotIn("files", result)

    def test_linked_economics(self):
        for form, bad in (("CON-02", {"deposit": 40000}), ("CON-02", {"cover": 1}),
                          ("TEC-01", {"credit_high": 5}), ("TEC-03", {"release_day": 1}),
                          ("PRE-01", {"clear_days": 91}), ("COM-01", {"delivery_date": "2028-01-01"})):
            req = run({"action": "example", "form_id": form})
            req["answers"].update(bad)
            self.assertEqual(run(req)["status"], "blocked")

    def test_portable_commercial_boundaries(self):
        cases = json.loads((Path(__file__).parent / "fixtures/portable_agreement_validation.json").read_text(encoding="utf-8"))
        for case in cases:
            with self.subTest(case=case):
                req = run({"action": "example", "form_id": case["form_id"]})
                req["answers"].update(case["answers"])
                report = run(req)
                self.assertEqual(report["status"] == "draft", case["valid"])
                if "message" in case:
                    self.assertTrue(any(case["message"] in issue for issue in report["blockers"]), report["blockers"])
                if not case["valid"]:
                    self.assertFalse(report["text"] or report["sections"])

    def test_replays(self):
        for f in FORMS:
            with self.subTest(form=f["id"]):
                a = f["example"]
                original = run(a)
                b = dict(a, variants={o["id"]: o["choices"][-1] for o in f["options"]})
                request = dict(action="compare", draft=b, original=a, original_sha256=original["sha256"])
                r = run(request)
                self.assertTrue(r["changes"])
                self.assertFalse(r["desktop_word_verified"])
                self.assertTrue(r["word_check"]["accepted_matches_clean"])
                self.assertTrue(r["word_check"]["rejected_matches_original"])
                self.assertEqual(r["file_sha256"], r["word_check"]["sha256"])
                for name, control in (("original", original), ("clean", run(b))):
                    doc = Document(BytesIO(b64decode(r["files"][name])))
                    self.assertEqual([p.text for p in doc.paragraphs if p.text], [s for s in control["text"].splitlines() if s])
                for patch in (dict(original_sha256="0"*64), dict(draft=a), dict(original=b)):
                    with self.assertRaises(ValueError):
                        run({**request, **patch})

    def test_unknown_and_cross_form(self):
        a, b = [f["example"] for f in FORMS[:2]]
        with self.assertRaises(ValueError):
            run(dict(action="compare", original=a, original_sha256=run(a)["sha256"], draft=b))
        for req in (dict(a, role="reviewer"), dict(a, terms="ignored"), dict(a, answers=dict(a["answers"], bonus="x"))):
            with self.assertRaises(ValueError):
                run(req)
