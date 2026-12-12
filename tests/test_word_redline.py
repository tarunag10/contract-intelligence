import hashlib
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from lxml import etree
from docx import Document
from contract_intelligence.word_redline import redline_word, w

class WordRedlineTests(unittest.TestCase):
    def create(self, path, text, bold=False):
        d = Document(); p = d.add_paragraph(); run = p.add_run(text)
        if bold: run.bold = True
        d.save(path)
    def test_accept_reject_reconstructs_and_preserves_sources(self):
        with tempfile.TemporaryDirectory() as td:
            old, new, out = [Path(td) / f for f in ('old.docx','new.docx','out.docx')]
            self.create(old, 'Fees are £100 per month.'); self.create(new, 'Fees are £200 per month.')
            hashes = [hashlib.sha256(p.read_bytes()).hexdigest() for p in (old,new)]
            self.assertGreater(redline_word(old,new,out), 0)
            with ZipFile(out) as z:
                root = etree.fromstring(z.read('word/document.xml'))
            p = root.find('.//' + w('body') + '/' + w('p'))
            accepted, rejected = '', ''
            for node in p:
                if node.tag != w('del'): accepted += ''.join(t.text or '' for t in node.iter(w('t')))
                if node.tag != w('ins'): rejected += ''.join(t.text or '' for t in node.iter(w('t'))) + ''.join(t.text or '' for t in node.iter(w('delText')))
            self.assertEqual(accepted, 'Fees are £200 per month.')
            self.assertEqual(rejected, 'Fees are £100 per month.')
            self.assertEqual(hashes, [hashlib.sha256(p.read_bytes()).hexdigest() for p in (old,new)])
            with self.assertRaises(FileExistsError): redline_word(old,new,out)
    def test_rejects_formatting_and_multiple_paragraphs(self):
        with tempfile.TemporaryDirectory() as td:
            a,b,o = [Path(td) / f for f in ('a.docx','b.docx','o.docx')]
            self.create(a,'one',True); self.create(b,'two',True)
            with self.assertRaisesRegex(ValueError, 'unformatted'): redline_word(a,b,o)
            d=Document();d.add_paragraph('one');d.add_paragraph('two');d.save(a)
            with self.assertRaisesRegex(ValueError, 'single paragraph'): redline_word(a,b,o)
            self.assertFalse(o.exists())
    def test_rejects_different_section_and_output_is_input(self):
        with tempfile.TemporaryDirectory() as td:
            a,b,o = [Path(td) / f for f in ('a.docx','b.docx','o.docx')]
            self.create(a,'one'); self.create(b,'two')
            with self.assertRaisesRegex(ValueError, 'differ from'): redline_word(a,b,a)
            d=Document();d.add_paragraph('two');d.sections[0].page_width=5000000;d.save(b)
            with self.assertRaisesRegex(ValueError, 'layout'): redline_word(a,b,o)
            self.assertFalse(o.exists())
if __name__ == '__main__': unittest.main()
