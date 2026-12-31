"""Run synthetic requests in the standalone archive without site packages."""
from base64 import b64encode
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from contract_intelligence.jurisdiction import assess
from contract_intelligence.role_library import LIBRARY
from contract_intelligence.studio_forms import FORMS


class Standalone(unittest.TestCase):
    def test_review_links(self):
        for row in assess({"action": "catalogue"})["modules"]:
            result = assess({"id": row["id"], "answer": "unknown", "before": "a", "after": "b"})
            impact = result["impact"]
            self.assertLessEqual(set(impact["candidate_clauses"]), set(LIBRARY))
            self.assertEqual(impact["candidate_forms"], sorted(
                key for key, form in FORMS.items()
                if any("PB-" + term in impact["candidate_clauses"] for term in form.optional.split())))
            self.assertFalse(impact["automatic_updates"])
            self.assertTrue(result["blockers"])

    def test_portable_catalogue_sync(self):
        repo = Path(__file__).resolve().parents[1]
        subprocess.run([sys.executable, str(repo/"tools/build_portable.py"), "--check"], check=True)

    def test_standalone(self):
        repo = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as temp:
            root = Path(temp)
            subprocess.run([sys.executable, "-I", str(repo/"tools/build_services_app.py"), "app.pyz"], cwd=root, check=True)

            def check(command, body, code=0):
                (root/"input.json").write_text(json.dumps(body), encoding="utf-8")
                p = subprocess.run([sys.executable, "-I", "-S", "app.pyz", command, "input.json"],
                                   cwd=root, capture_output=True, text=True)
                self.assertEqual(p.returncode, code, p.stderr)
                return json.loads(p.stdout)

            self.assertEqual(len(check("studio", {"action": "catalogue"})["forms"]), 16)
            packs = check("agreement", {"action": "catalogue"})["forms"]
            self.assertEqual(len(packs), 10)
            self.assertTrue(check("agreement", packs[0]["example"])["text"])
            forms = check("precedents", {"action": "catalogue"})["forms"]
            self.assertEqual(len(forms), 171)
            self.assertTrue(check("precedents", forms[-1]["example"])["text"])
            families = check("clause-bank", {"action": "catalogue"})["families"]
            self.assertGreaterEqual(len(families), 150)
            self.assertTrue(check("clause-bank", {"action": "select", "id": families[-1]["id"], "role": "customer"})["wording"])
            for name in ("execution-intake", "source-monitor", "lifecycle", "obligations", "executed", "closing"):
                sample = check(name, {"action": "example"})
                report = check(name, sample, int(name in ("lifecycle", "closing")))
                self.assertIn("status", report)
            for tool in ("counsel", "exposure", "transaction", "page-check"):
                sample = check(tool, {"action": "example"})
                self.assertIn("status", check(tool, sample, int(tool == "page-check")))
            self.assertEqual(check("counsel-eval", {"action": "run", "mode": "full"})["passed"], 40)
            record = check("source-review", {"action": "example"})
            self.assertFalse(check("source-review", record)["current_law_verified"])
            record["source"]["extract"] += " changed"
            self.assertIn("review_fingerprint_mismatch", check("source-review", record, 1)["blockers"])
            pack = check("pack", {"action": "example"})
            self.assertTrue(check("pack", pack)["complete"])
            pack["documents"].pop()
            self.assertNotIn("text", check("pack", pack, 1))
            example = check("custom", {"action": "example"})
            self.assertTrue(check("custom", example)["complete"])
            example["answers"].pop("fee")
            self.assertFalse(check("custom", example, 1)["complete"])
            self.assertFalse(check("jurisdiction", {"id": "india", "answer": "unknown"}, 1)["current_law_verified"])
            source = {"name": "sample.txt", "content": b64encode(b"Fee GBP 30").decode()}
            digest = check("document", source)["sha256"]
            change = check("document", dict(source, sha256=digest, quote="30", replacement="45"))
            self.assertEqual(change["clean"], b64encode(b"Fee GBP 45").decode())
