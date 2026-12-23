from base64 import b64encode
from copy import deepcopy
import unittest

from contract_intelligence.counsel import advise
from contract_intelligence.jurisdiction import MODULES
from contract_intelligence.review_files import inspect_files
from contract_intelligence.role_library import LIBRARY
from contract_intelligence.source_review import review


class Integration(unittest.TestCase):
    def setUp(self):
        self.p = advise({"action": "example"})
        self.q = self.p["questions"][0]
        self.docs = self.p["commercial"]["documents"]

    def test_routes(self):
        self.p["questions"] = [dict(self.q, id=m, event_date="2026-05-30") for m in MODULES]
        r = advise(self.p)
        self.assertFalse(r["legal_approval"] or r["current_law_verified"])
        for row in r["questions"]:
            self.assertLessEqual(set(row["candidate_clauses"]), set(LIBRARY))
            self.assertIn("no_source_record", row["open_checks"])
            if row["id"] == "uae-mainland":
                self.assertIn("pre_commencement_review", row["open_checks"])
        self.p["questions"].append(self.q)
        with self.assertRaises(ValueError):
            advise(self.p)

    def test_anchors(self):
        record = review({"action": "example"})
        self.p["as_of"] = record["as_of"]
        self.q.update(answer="yes", event_date="1999-01-01", source_record=record,
                      fact={"document_id": "MSA", "version": "v1", "quote": "actually paid"})
        r = advise(self.p)["questions"][0]
        self.assertIn("event_outside_recorded_window", r["open_checks"])
        self.assertEqual(r["fact"]["start"], self.docs[0]["text"].index("actually paid"))
        for patch in ({"version": "v0"}, {"quote": "Fees Paid"}, {"quote": "the"}):
            p = deepcopy(self.p)
            p["questions"][0]["fact"].update(patch)
            with self.assertRaises(ValueError):
                advise(p)
        self.p["commercial"]["expected"] = ["SLA"]
        with self.assertRaises(ValueError):
            advise(self.p)
        self.p["commercial"]["expected"] = ["MSA", "SLA"]
        self.docs.append(self.docs[0])
        with self.assertRaises(ValueError):
            advise(self.p)
        self.docs.pop()
        self.docs[0]["sha256"] = "0"*64
        with self.assertRaises(ValueError):
            advise(self.p)

    def test_files(self):
        self.p.pop("action")
        self.p["files"] = [dict(id=d["id"], name=d["id"]+".txt", version=d["version"],
                                content=b64encode(d["text"].encode()).decode())
                           for d in self.p["commercial"].pop("documents")]
        report = inspect_files(self.p)
        ev = report["commercial"]["issues"][0]["evidence"][0]
        self.assertEqual(ev["locators"], ["line 2"])
        self.assertEqual(ev["file_sha256"], report["sources"]["MSA"]["file_sha256"])
        self.p["files"].pop()
        self.assertEqual(inspect_files(self.p)["status"], "blocked")
        for ext in (".docx", ".pdf"):
            self.p["files"][0]["name"] = "bad" + ext
            try:
                self.assertEqual(inspect_files(self.p)["status"], "blocked")
            except ValueError:
                pass
