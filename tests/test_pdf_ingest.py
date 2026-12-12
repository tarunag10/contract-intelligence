import hashlib
import json
import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from pypdf import PdfWriter
from reportlab.pdfgen import canvas
from contract_intelligence.pdf_ingest import extract_pdf, write_report

class PdfIngestTests(unittest.TestCase):
    def test_text_blank_pages_and_private_output(self):
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/'sample.pdf'; output=Path(folder)/'report.json'
            doc=canvas.Canvas(str(source)); doc.drawString(72,720,'Fictional clause 3: payment due.'); doc.showPage(); doc.showPage(); doc.save()
            original=hashlib.sha256(source.read_bytes()).hexdigest(); report=extract_pdf(source,'D1')
            self.assertEqual(report['source_sha256'],original); self.assertEqual(report['page_count'],2)
            self.assertIn('Fictional clause 3',report['pages'][0]['text'])
            self.assertEqual(report['pages'][0]['locator'],'D1, p.1')
            self.assertEqual(report['pages'][1]['status'],'empty_or_image_review_required')
            self.assertEqual(report['ocr'],'not_run'); write_report(report,source,output)
            self.assertEqual(json.loads(output.read_text())['page_count'],2)
            self.assertEqual(os.stat(output).st_mode & 0o777,0o600)
            with self.assertRaises(FileExistsError): write_report(report,source,output)
            with self.assertRaises(ValueError): write_report(report,source,source)
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),original)
    def test_oversize_content_stream_is_flagged_without_extraction(self):
        class Stream:
            def get_data(self): return b'x' * 11
        class Page:
            def get_contents(self): return Stream()
            def extract_text(self): raise AssertionError('must not extract oversized stream')
        class Reader:
            is_encrypted = False
            pages = [Page()]
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/'stub.pdf'; source.write_bytes(b'fixture')
            with patch('contract_intelligence.pdf_ingest.PdfReader', return_value=Reader()), patch('contract_intelligence.pdf_ingest.MAX_CONTENT_STREAM_BYTES', 10):
                report=extract_pdf(source, 'D1')
            self.assertEqual(report['pages'][0]['status'], 'content_stream_too_large_review_required')
    def test_encryption_and_bad_id_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/'locked.pdf'; writer=PdfWriter();writer.add_blank_page(width=72,height=72);writer.encrypt('secret')
            with source.open('wb') as stream: writer.write(stream)
            with self.assertRaisesRegex(ValueError,'encrypted'): extract_pdf(source,'D1')
            with self.assertRaisesRegex(ValueError,'document ID'): extract_pdf(source,'../bad')
if __name__ == '__main__': unittest.main()
