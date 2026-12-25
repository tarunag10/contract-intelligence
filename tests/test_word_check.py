from base64 import b64encode
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZIP_DEFLATED

from docx import Document
from lxml import etree

from contract_intelligence.word_check import verify
from contract_intelligence.word_redline import D, redline_word, w


def mutate(raw, operation):
    with ZipFile(BytesIO(raw)) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    root = etree.fromstring(files[D])
    operation(root, files)
    files[D] = etree.tostring(root)
    result = BytesIO()
    with ZipFile(result, "w", ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return result.getvalue()


class WordCheckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as folder:
            paths = {k: Path(folder) / (k + ".docx") for k in ("original", "clean", "tracked")}
            for key, amount in (("original", "30"), ("clean", "45")):
                doc = Document()
                doc.add_paragraph("Synthetic agreement. Keep this wording.")
                doc.sections[0].header.paragraphs[0].text = "Synthetic fixture"
                table = doc.add_table(rows=1, cols=2)
                cell = table.cell(0, 0).paragraphs[0]
                for s in amount:
                    cell.add_run(s).bold = True
                cell.add_run(" days")
                table.cell(0, 1).text = "Unaffected"
                doc.save(paths[key])
            redline_word(paths["original"], paths["clean"], paths["tracked"])
            cls.files = {key: path.read_bytes() for key, path in paths.items()}

    def check(self, **changes):
        payload = {k: b64encode(data).decode() for k, data in {**self.files, **changes}.items()}
        with patch("socket.socket.connect", side_effect=AssertionError("network")), \
                patch("contract_intelligence.word_redline.redline_word", side_effect=AssertionError("writer")):
            result = verify(payload)
        self.assertFalse(result["external_action_authorised"])
        self.assertNotIn("Keep this wording", str(result))
        self.assertEqual(result["status"], "blocked" if result["blockers"] else "ok")
        return result

    def test_both_controls_and_table(self):
        result = self.check()
        self.assertEqual(result["blockers"], [])
        self.assertEqual(result["revision_count"], 2)
        self.assertEqual(result["changed_paragraphs"], [2])
        self.assertTrue(result["accepted_matches_clean"])
        self.assertTrue(result["rejected_matches_original"])

    def test_selective_tampering_and_missing_revisions(self):
        for tag, baseline in (("t", "accepted"), ("delText", "rejected")):
            def tamper(root, files, tag=tag):
                root.find(".//" + w("ins" if tag == "t" else "del") + "/" + w("r") + "/" + w(tag)).text = "999"
            result = self.check(tracked=mutate(self.files["tracked"], tamper))
            self.assertEqual(result["blockers"], [baseline + "_projection_mismatch"])
        self.assertIn("no_text_revisions", self.check(tracked=self.files["clean"])["blockers"])

    def test_changed_format_and_layout(self):
        def style(root, files):
            root.find(".//" + w("b")).set(w("val"), "0")

        def layout(root, files):
            root.find(".//" + w("tcW")).set(w("w"), "333")

        self.assertIn("rejected_projection_mismatch", self.check(tracked=mutate(self.files["tracked"], style))["blockers"])
        result = self.check(tracked=mutate(self.files["tracked"], layout))
        self.assertFalse(result["rejected_matches_original"])
        self.assertFalse(result["accepted_matches_clean"])

    def test_package_change_and_invalid_ids(self):
        def header(root, files):
            files["word/header1.xml"] += b" "

        def duplicate(root, files):
            root.find(".//" + w("ins")).set(w("id"), root.find(".//" + w("del")).get(w("id")))

        self.assertIn("tracked_package_changed", self.check(tracked=mutate(self.files["tracked"], header))["blockers"])
        self.assertIn("unsupported_or_malformed_docx", self.check(tracked=mutate(self.files["tracked"], duplicate))["blockers"])

    def test_malformed_and_unsupported(self):
        self.assertTrue(self.check(tracked=b"not DOCX")["blockers"])
        self.assertTrue(self.check(original=self.files["tracked"])["blockers"])
        with self.assertRaises(ValueError):
            verify({"tracked": "invalid"})
        with self.assertRaises(ValueError):
            self.check(clean=b"x" * (700 * 1024 + 1))
