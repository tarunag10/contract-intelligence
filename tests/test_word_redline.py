import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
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
            self.assertGreater(redline_word(old,new), 0)
            self.assertFalse(out.exists())
            self.assertGreater(redline_word(old,new,out), 0)
            self.assertEqual(out.stat().st_mode & 0o777,0o600)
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
    def test_multiple_paragraphs_tables_and_formatting(self):
        with tempfile.TemporaryDirectory() as td:
            a,b,o = [Path(td) / f for f in ('a.docx','b.docx','o.docx')]
            for file, first, cell in ((a,'Old text','£100'),(b,'New text','£200')):
                d=Document();d.add_paragraph().add_run(first).bold=True
                d.add_paragraph('Unchanged clause'); d.add_table(rows=1,cols=1).cell(0,0).text=cell; d.save(file)
            self.assertEqual(redline_word(a,b,o), 4)
            with ZipFile(o) as z: root=etree.fromstring(z.read('word/document.xml'))
            accepted=''.join((t.text or '') for t in root.iter(w('t')) if t.getparent().getparent().tag != w('del'))
            rejected=''.join((t.text or '') for t in root.iter() if t.tag in (w('t'),w('delText')) and t.getparent().getparent().tag != w('ins'))
            self.assertEqual(accepted,'New textUnchanged clause£200')
            self.assertEqual(rejected,'Old textUnchanged clause£100')
            self.assertGreaterEqual(len(root.findall('.//' + w('b'))), 2)
    def test_reconstruction_preserves_paragraph_and_table_positions(self):
        def paragraphs(root, accepted):
            result=[]
            for para in root.findall('.//' + w('body') + '//' + w('p')):
                text=''
                for child in para:
                    if accepted and child.tag == w('del'): continue
                    if not accepted and child.tag == w('ins'): continue
                    text += ''.join((node.text or '') for node in child.iter() if node.tag in (w('t'), w('delText')))
                result.append(text)
            return result
        with tempfile.TemporaryDirectory() as folder:
            a,b,out = [Path(folder)/n for n in ('old.docx','new.docx','out.docx')]
            for file, amount in ((a,'£100'),(b,'£200')):
                doc=Document();doc.add_paragraph('Repeated clause');doc.add_paragraph('Repeated clause')
                doc.add_table(rows=1,cols=2).cell(0,0).text=amount
                doc.tables[0].cell(0,1).text='Café';doc.save(file)
            redline_word(a,b,out)
            with ZipFile(a) as old, ZipFile(b) as new, ZipFile(out) as result:
                old_xml=etree.fromstring(old.read('word/document.xml'));new_xml=etree.fromstring(new.read('word/document.xml'));result_xml=etree.fromstring(result.read('word/document.xml'))
                self.assertEqual(paragraphs(result_xml,True),paragraphs(new_xml,True))
                self.assertEqual(paragraphs(result_xml,False),paragraphs(old_xml,False))
                for name in old.namelist():
                    if name != 'word/document.xml': self.assertEqual(old.read(name),result.read(name))
                insertion=result_xml.find('.//' + w('ins'))
                insertion.getparent().remove(insertion)
                self.assertNotEqual(paragraphs(result_xml,True),paragraphs(new_xml,True))

    def test_rejects_changed_structure_and_existing_revisions(self):
        with tempfile.TemporaryDirectory() as td:
            a,b,o = [Path(td) / f for f in ('a.docx','b.docx','o.docx')]
            self.create(a,'one'); d=Document();d.add_paragraph('two');d.add_paragraph('extra');d.save(b)
            with self.assertRaisesRegex(ValueError, 'structure'): redline_word(a,b,o)
            self.assertFalse(o.exists())

    def test_changed_run_boundaries_preserve_style(self):
        with tempfile.TemporaryDirectory() as td:
            a,b,o = [Path(td) / f for f in ('a.docx','b.docx','o.docx')]
            d=Document(); p=d.add_paragraph(); p.add_run('The customer pays '); p.add_run('100').bold=True; p.add_run(' monthly.'); d.save(a)
            d=Document(); p=d.add_paragraph(); p.add_run('The customer '); p.add_run('pays '); p.add_run('200').bold=True; p.add_run(' monthly.'); d.save(b)
            self.assertGreater(redline_word(a,b,o), 0)
            with ZipFile(o) as z: root=etree.fromstring(z.read('word/document.xml'))
            accepted=''.join((t.text or '') for t in root.iter(w('t')))
            rejected=''.join((t.text or '') for t in root.iter() if t.tag in (w('t'),w('delText')) and t.getparent().getparent().tag != w('ins'))
            self.assertEqual(accepted,'The customer pays 200 monthly.')
            self.assertEqual(rejected,'The customer pays 100 monthly.')
            self.assertTrue(root.findall('.//' + w('ins') + '/' + w('r') + '/' + w('rPr') + '/' + w('b')))
    def test_unchanged_headers_and_footers_are_preserved(self):
        with tempfile.TemporaryDirectory() as td:
            a,b,o = [Path(td) / f for f in ('a.docx','b.docx','o.docx')]
            for file, text, header in ((a, 'Old', 'Header'), (b, 'New', 'Header')):
                d=Document(); d.add_paragraph(text)
                d.sections[0].header.paragraphs[0].text=header
                d.sections[0].footer.paragraphs[0].text='Footer'; d.save(file)
            self.assertGreater(redline_word(a,b,o), 0)
            with ZipFile(a) as source, ZipFile(o) as result:
                for name in ('word/header1.xml', 'word/footer1.xml'):
                    self.assertEqual(source.read(name), result.read(name))
            o.unlink()
            d=Document(); d.add_paragraph('New'); d.sections[0].header.paragraphs[0].text='Different'
            d.sections[0].footer.paragraphs[0].text='Footer'; d.save(b)
            with self.assertRaisesRegex(ValueError, 'unsupported package'): redline_word(a,b,o)
            self.assertFalse(o.exists())

    def test_rejects_prior_revision_in_unchanged_header(self):
        with tempfile.TemporaryDirectory() as td:
            a,b,o = [Path(td) / f for f in ('a.docx','b.docx','o.docx')]
            for path,text in ((a,'Old'),(b,'New')):
                d=Document(); d.add_paragraph(text); d.sections[0].header.paragraphs[0].text='Header'; d.save(path)
                with ZipFile(path) as archive: parts={name:archive.read(name) for name in archive.namelist()}
                root=etree.fromstring(parts['word/header1.xml']); para=root.find('.//' + w('p'))
                revision=etree.SubElement(para,w('ins')); revision.set(w('id'),'1')
                parts['word/header1.xml']=etree.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True)
                with ZipFile(path,'w',ZIP_DEFLATED) as archive:
                    for name,data in parts.items(): archive.writestr(name,data)
            with self.assertRaisesRegex(ValueError, 'headers and footers'): redline_word(a,b,o)
            self.assertFalse(o.exists())

    def test_failed_write_removes_partial_output(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as td:
            a,b,o = [Path(td) / f for f in ('a.docx','b.docx','o.docx')]
            self.create(a,'one'); self.create(b,'two')
            original=ZipFile.writestr
            def fail(archive, name, data, *args, **kwargs):
                if name == 'word/document.xml': raise OSError('synthetic failure')
                return original(archive,name,data,*args,**kwargs)
            with patch.object(ZipFile,'writestr',fail):
                with self.assertRaises(OSError): redline_word(a,b,o)
            self.assertFalse(o.exists())
            self.assertTrue(a.exists()); self.assertTrue(b.exists())

    def test_rejects_moved_unique_paragraphs(self):
        with tempfile.TemporaryDirectory() as folder:
            a,b,out=[Path(folder)/n for n in ('a.docx','b.docx','out.docx')]
            for path, texts in ((a,['Alpha clause','Beta clause']),(b,['Beta clause','Alpha clause'])):
                doc=Document()
                for text in texts: doc.add_paragraph(text)
                doc.save(path)
            with self.assertRaisesRegex(ValueError,'moved paragraph'): redline_word(a,b,out)
            self.assertFalse(out.exists())

    def test_rejects_excess_total_comparison_work(self):
        with tempfile.TemporaryDirectory() as folder:
            a,b,out=[Path(folder)/n for n in ('a.docx','b.docx','out.docx')]
            for path, char in ((a,'a'),(b,'b')):
                doc=Document()
                for _ in range(3): doc.add_paragraph(char*2000)
                doc.save(path)
            with self.assertRaisesRegex(ValueError,'work limit'): redline_word(a,b,out)
            self.assertFalse(out.exists())

    def test_rejects_large_paragraph(self):
        with tempfile.TemporaryDirectory() as td:
            a,b,o = [Path(td) / f for f in ('a.docx','b.docx','o.docx')]
            self.create(a,'a'*4001); self.create(b,'b'*4001)
            with self.assertRaisesRegex(ValueError, '4000'): redline_word(a,b,o)
            self.assertFalse(o.exists())

    def test_preflight_cli_rejects_structure_without_writing(self):
        with tempfile.TemporaryDirectory() as td:
            a,b = [Path(td) / f for f in ('a.docx','b.docx')]
            self.create(a,'one'); d=Document();d.add_paragraph('two');d.add_paragraph('extra');d.save(b)
            result=subprocess.run([sys.executable, '-m', 'contract_intelligence', 'preflight-word', str(a), str(b)], cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True)
            self.assertEqual(result.returncode,2); self.assertIn('structure', result.stderr)
            self.assertEqual(sorted(p.name for p in Path(td).iterdir()), ['a.docx','b.docx'])

    def test_rejects_prior_revisions_and_format_change(self):
        with tempfile.TemporaryDirectory() as td:
            a,b,o = [Path(td) / f for f in ('a.docx','b.docx','o.docx')]
            self.create(a,'one'); self.create(b,'two',True)
            with self.assertRaisesRegex(ValueError, 'formatting'): redline_word(a,b,o)
            self.create(b,'two'); redline_word(a,b,o)
            with self.assertRaisesRegex(ValueError, 'existing revisions'): redline_word(o,b,Path(td)/'new.docx')

    def test_rejects_different_section_and_output_is_input(self):
        with tempfile.TemporaryDirectory() as td:
            a,b,o = [Path(td) / f for f in ('a.docx','b.docx','o.docx')]
            self.create(a,'one'); self.create(b,'two')
            with self.assertRaisesRegex(ValueError, 'differ from'): redline_word(a,b,a)
            d=Document();d.add_paragraph('two');d.sections[0].page_width=5000000;d.save(b)
            with self.assertRaisesRegex(ValueError, 'layout'): redline_word(a,b,o)
            self.assertFalse(o.exists())
if __name__ == '__main__': unittest.main()
