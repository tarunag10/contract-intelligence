"""Multi-edit regressions on synthetic text and Word packages."""
from base64 import b64decode, b64encode
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from docx import Document

from contract_intelligence.document_studio import document


def request(raw, edits, ext="txt"):
    return dict(name="sample." + ext, sha256=sha256(raw).hexdigest(), content=b64encode(raw).decode(), edits=edits)


def edit(locator, quote, replacement):
    return dict(locator=locator, quote=quote, replacement=replacement)


def word(mixed=False):
    f = BytesIO()
    doc = Document()
    para = doc.add_paragraph()
    para.add_run("Within 10 days of signing, ").italic = True
    para.add_run("pay GBP 100.")
    cell = doc.add_table(rows=1, cols=2).cell(0, 0)
    p = cell.paragraphs[0]
    for i, part in enumerate(("Within 3", "0 da", "ys of invoice.")):
        run = p.add_run(part)
        run.bold = True
        if mixed and i == 1:
            run.italic = True
    doc.tables[0].cell(0, 1).text = "Within 30 days of invoice."
    doc.save(f)
    return f.getvalue()


def projection(raw, accept):
    with ZipFile(BytesIO(raw)) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    result = []
    for p in root.findall(".//{*}p"):
        text = ""
        for child in p:
            if child.tag.endswith("}del" if accept else "}ins"):
                continue
            for node in child.iter():
                if node.tag.endswith(("}t", "}delText")):
                    text += node.text or ""
        result.append(text)
    return result


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.edits = [edit("paragraph 2", "30 days", "45 days"),
                      edit("paragraph 1", "100", "12,000"),
                      edit("paragraph 1", "10 days", "8 days"),
                      edit("paragraph 2", "invoice", "receipt")]

    def test_original_offsets_preserve_line_endings_and_order(self):
        raw = "Café\r\nA B C\nA B C\r".encode()
        edits = [edit("line 2", "B", "A"), edit("line 2", "A", "Longer"), edit("line 3", "C", "D")]
        r = document(request(raw, edits))
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["comparison"]["change_count"], 2)
        self.assertEqual(b64decode(r["clean"]), "Café\r\nLonger A C\nA B D\r".encode())
        self.assertEqual(document(request(raw, edits[::-1]))["clean"], r["clean"])

    def test_cross_run_table_and_multiple_paragraph_edits(self):
        original = word()
        r = document(request(original, self.edits, "docx"))
        tracked, clean = b64decode(r["redline"]), b64decode(r["clean"])
        expected = ["Within 8 days of signing, pay GBP 12,000.", "Within 45 days of receipt.", "Within 30 days of invoice."]
        self.assertEqual(projection(tracked, True), expected)
        self.assertEqual(projection(tracked, False), projection(original, False))
        self.assertEqual(projection(clean, True), expected)
        doc = Document(BytesIO(clean))
        self.assertTrue(doc.paragraphs[0].runs[0].italic)
        self.assertTrue(all(run.bold for run in doc.tables[0].cell(0, 0).paragraphs[0].runs))
        self.assertEqual(len(r["edit_checks"]), 4)
        self.assertEqual(r["comparison"]["change_count"], 2)

    def test_verification_failure_withholds_both_files(self):
        with patch("contract_intelligence.word_check.verify",
                   return_value={"status": "blocked", "blockers": ["control_structure_changed"]}):
            result = document(request(word(), self.edits, "docx"))
        self.assertEqual(result["status"], "blocked")
        self.assertIn("word_check_failed", result["blockers"])
        self.assertFalse({"clean", "redline", "comparison"} & result.keys())

    def test_batch_is_atomic_on_failed_checks(self):
        raw = word()
        for bad in (edit("paragraph 1", "days", "weeks"), self.edits[0],
                    edit("paragraph 2", "unavailable", "weeks"), edit("paragraph 2", "30  days", "60 days")):
            r = document(request(raw, self.edits + [bad], "docx"))
            self.assertEqual(r["status"], "blocked")
            self.assertFalse({"clean", "redline", "comparison"} & r.keys())
        stale = document(dict(request(raw, self.edits, "docx"), sha256="0"*64))
        self.assertIn("source_hash_missing_or_stale", stale["blockers"])
        self.assertNotIn("clean", stale)

    def test_mixed_styles_and_writer_failure_remove_all_artifacts(self):
        with TemporaryDirectory() as folder, patch("tempfile.tempdir", folder):
            with self.assertRaisesRegex(ValueError, "one Word run"):
                document(request(word(mixed=True), self.edits, "docx"))
            self.assertEqual(list(Path(folder).iterdir()), [])
            with patch("contract_intelligence.word_redline.redline_word", side_effect=ValueError("failed")):
                with self.assertRaisesRegex(ValueError, "failed"):
                    document(request(word(), self.edits, "docx"))
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_strict_batch_input(self):
        for edits in (None, [], self.edits * 9, [{"quote": "A"}], [dict(self.edits[0], locator="")]):
            with self.assertRaises(ValueError):
                document(request(b"A", edits))
        with self.assertRaises(ValueError):
            document(dict(request(b"A", self.edits), quote="A"))
