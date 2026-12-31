import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from contract_intelligence.cli import main
from contract_intelligence.services_workflow import assemble_review, check_pack, export_pack

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/matters/M01/request.json"


class ServicesWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.payload = json.loads(EXAMPLE.read_text())
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.dest = Path(work.name) / "private"

    def test_offline_scope(self):
        with patch("socket.socket.connect", side_effect=AssertionError("network")):
            report = export_pack(self.payload, self.dest)
        self.assertEqual(report["status"], "ok")
        self.assertFalse(report["external_action_authorised"])
        self.assertEqual(len(list((self.dest / "drafts").glob("*.txt"))), 10)
        data = json.loads((self.dest / "review.json").read_text())
        self.assertIn("MSA:8.2", data["impact"]["impacted"])
        self.assertTrue(any(x.startswith("SLA:") for x in data["impact"]["impacted"]))
        self.assertIn("60,000", (self.dest / "review.html").read_text())
        self.assertEqual(check_pack(self.payload, self.dest)["status"], "ok")
        with self.assertRaises(FileExistsError):
            export_pack(self.payload, self.dest)

    def test_both_sides(self):
        first = assemble_review(self.payload)
        self.payload["scenario"]["role"] = "supplier"
        other = assemble_review(self.payload)
        self.assertNotEqual(first["proposal"], other["proposal"])
        self.assertEqual(first["drafts"], other["drafts"])
        for review in (first, other):
            original, revised = review["drafts"]["MSA"], review["proposal"]
            self.assertEqual([a for a,b in zip(original.splitlines(), revised.splitlines(), strict=False) if a != b],
                             [review["original"]])

    def test_missing_and_unrelated_edit(self):
        export_pack(self.payload, self.dest)
        (self.dest / "drafts/SLA.txt").unlink()
        (self.dest / "proposal.txt").write_text("altered notice clause")
        result = check_pack(self.payload, self.dest)
        self.assertEqual(result["status"], "review_required")
        self.assertEqual(set(result["mismatches"]), {"drafts/SLA.txt", "proposal.txt"})

    def test_no_partial_export(self):
        with patch("contract_intelligence.services_workflow._word", side_effect=ValueError("unsupported")):
            with self.assertRaises(ValueError):
                export_pack(self.payload, self.dest, word=True)
        self.assertFalse(self.dest.exists())

    def test_word_projections(self):
        export_pack(self.payload, self.dest, word=True)
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        with ZipFile(self.dest / "redline.docx") as f:
            root = ET.fromstring(f.read("word/document.xml"))
        self.assertTrue(list(root.iter(ns+"ins")))
        for accept in (False, True):
            expected = (self.dest / ("proposal.txt" if accept else "drafts/MSA.txt")).read_text()
            texts = []
            for para in root.iter(ns+"p"):
                texts.append("".join(x.text or "" for part in para
                                     if part.tag != ns+("del" if accept else "ins")
                                     for x in part.iter() if x.tag in (ns+"t",ns+"delText")))
            self.assertEqual(texts, expected.splitlines())

    def test_cli(self):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            args = ["services-workflow", str(EXAMPLE), str(self.dest)]
            self.assertEqual(main(args), 0)
            self.assertEqual(main(args+["--check"]), 0)
            (self.dest / "drafts/MSA.txt").unlink()
            self.assertEqual(main(args+["--check"]), 1)
            self.assertEqual(main(args), 2)
