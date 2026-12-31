from base64 import b64encode, b64decode
from hashlib import sha256
from io import BytesIO
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from docx import Document
from reportlab.pdfgen.canvas import Canvas

from contract_intelligence.document_studio import document


def upload(ext, raw):
    return {"name": "Sample." + ext, "content": b64encode(raw).decode()}


def word():
    f = BytesIO()
    d = Document()
    d.add_paragraph("Payment terms")
    p = d.add_table(rows=1, cols=1).cell(0, 0).paragraphs[0]
    p.add_run("30").bold = True
    p.add_run(" days")
    d.add_paragraph("30 days")
    d.save(f)
    return upload("docx", f.getvalue())


class DocumentStudioTests(unittest.TestCase):
    def test_line_and_hash_scope(self):
        data = upload("txt", "Café\r\nPay 30 days\r\nPay 30 days\r\n".encode())
        with patch("socket.socket.connect", side_effect=AssertionError):
            digest = document(data)["sha256"]
            request = dict(data, sha256=digest, quote="30 days", replacement="45 days")
            self.assertEqual(document(request)["quote_status"], "ambiguous")
            result = document(dict(request, locator="line 2"))
        clean = b64decode(result["clean"])
        self.assertEqual(clean.decode(), "Café\r\nPay 45 days\r\nPay 30 days\r\n")
        self.assertEqual(result["clean_sha256"], sha256(clean).hexdigest())
        self.assertEqual(result["comparison"]["change_count"], 1)
        self.assertFalse(result["external_action_authorised"])
        for override in ({"locator": "line 4"}, {"locator": "line 2", "sha256": "stale"},
                         {"quote": "Café ", "replacement": "X"}, {}):
            blocked = document({**request, **override})
            self.assertEqual(blocked["status"], "blocked")
            self.assertNotIn("clean", blocked)

    def test_normalisation_is_evidence_only(self):
        data = upload("txt", b"1. Pay  30 days")
        check = document(dict(data, quote="Pay 30 days"))
        self.assertEqual(check["quote_status"], "matched_normalized")
        result = document(dict(data, quote="Pay 30 days", sha256=check["sha256"], replacement="Immediately"))
        self.assertIn("exact_quote_required", result["blockers"])
        self.assertNotIn("clean", result)
        self.assertEqual(document(dict(upload("txt", b"aaa"), quote="aa"))["quote_status"], "ambiguous")

    def test_word_table_edit(self):
        data = word()
        check = document(dict(data, quote="30"))
        self.assertEqual(check["matches"], ["paragraph 2", "paragraph 3"])
        payload = dict(data, locator="paragraph 2", sha256=check["sha256"], quote="30", replacement="45")
        result = document(payload)
        doc = Document(BytesIO(b64decode(result["clean"])))
        self.assertEqual(doc.tables[0].cell(0, 0).text, "45 days")
        self.assertTrue(doc.tables[0].cell(0, 0).paragraphs[0].runs[0].bold)
        self.assertEqual(doc.paragraphs[1].text, "30 days")
        with ZipFile(BytesIO(b64decode(result["redline"]))) as package:
            root = ET.fromstring(package.read("word/document.xml"))
            self.assertEqual(root.findtext(".//{*}tc/{*}p/{*}del/{*}r/{*}delText"), "30")
            self.assertEqual(root.findtext(".//{*}tc/{*}p/{*}ins/{*}r/{*}t"), "45")
        with self.assertRaisesRegex(ValueError, "one Word run"):
            document(dict(payload, quote="30 days"))
        with self.assertRaisesRegex(ValueError, "existing revisions"):
            document(dict(data, content=result["redline"]))

    def test_external_word_links_are_refused(self):
        from docx.opc.constants import RELATIONSHIP_TYPE as RT
        stream = BytesIO()
        doc = Document()
        doc.add_paragraph("Pay within 30 days.")
        doc.part.relate_to("https://example.invalid/", RT.HYPERLINK, is_external=True)
        doc.save(stream)
        with self.assertRaisesRegex(ValueError, "External relationships"):
            document(upload("docx", stream.getvalue()))

    def test_read_only_pdf(self):
        f = BytesIO()
        c = Canvas(f)
        c.drawString(50, 100, "Payment details")
        c.showPage()
        c.drawString(50, 100, "Within 30 days")
        c.showPage()
        c.showPage()
        c.save()
        request = dict(upload("pdf", f.getvalue()), quote="Within 30 days", locator="page 2")
        result = document(request)
        self.assertEqual(result["quote_status"], "matched_exact")
        self.assertEqual(result["matches"], ["page 2"])
        self.assertTrue(result["blockers"][0].startswith("page 3:"))
        self.assertEqual(document(dict(request, locator="page 1"))["quote_status"], "missing")
        attempt = document(dict(request, sha256=result["sha256"], replacement="Due now"))
        self.assertIn("pdf_read_only", attempt["blockers"])
        self.assertNotIn("clean", attempt)

    def test_malformed_upload_and_unsafe_fields(self):
        data = upload("txt", b"Example")
        for override in [{"name": "../bad.txt"}, {"name": "sample.pdf"}, {"name": "a.docx"},
                         {"name": "a.exe"}, {"content": "!!!"}, {"quote": "a"*501},
                         {"replacement": "x"}, {"url": "ignored"}, {"content": "A" * 1000000}]:
            with self.assertRaises(ValueError):
                document({**data, **override})
