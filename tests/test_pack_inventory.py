import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from pypdf import PdfWriter
from contract_intelligence.pack_inventory import inspect_pack

class PackTests(unittest.TestCase):
    def test_missing_integrity_and_duplicate_sources(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'a.pdf';w=PdfWriter();w.add_blank_page(width=72,height=72)
            with p.open('wb') as f:w.write(f)
            (root/'copy.pdf').write_bytes(p.read_bytes()); h=hashlib.sha256(p.read_bytes()).hexdigest()
            m={'documents':[{'id':'D1','path':'a.pdf','version':'v1','expected_sha256':h,'expected_pages':1},{'id':'D2','path':'copy.pdf','version':'v1'},{'id':'D3','path':'missing.pdf','version':'v1'}]}
            out=inspect_pack(m,root); self.assertEqual(out['documents'][0]['status'],'inventoried_unreviewed')
            self.assertEqual(out['documents'][0]['coverage'],'not reviewed')
            self.assertIn('duplicate_bytes_with:D1',out['documents'][1]['flags']);self.assertIn('source_missing',out['documents'][2]['flags'])
            m['documents'][0]['expected_sha256']='0'*64;m['documents'][0]['expected_pages']=2
            flags=inspect_pack(m,root)['documents'][0]['flags'];self.assertIn('hash_mismatch',flags);self.assertIn('page_count_mismatch',flags)
    def test_rejects_path_escape_and_duplicate_id(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m={'documents':[{'id':'D1','path':'../outside.pdf','version':'v1'}]}
            with self.assertRaises(ValueError): inspect_pack(m,root)
            m['documents'][0]['path']='one.pdf';m['documents'].append({'id':'D1','path':'two.pdf','version':'v1'})
            with self.assertRaises(ValueError): inspect_pack(m,root)
    def test_cli_private_output_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); source=root/'source.pdf'; manifest=root/'manifest.json'; output=root/'report.json'
            writer=PdfWriter(); writer.add_blank_page(width=72,height=72)
            with source.open('wb') as stream: writer.write(stream)
            original=source.read_bytes()
            manifest.write_text(json.dumps({'documents':[{'id':'D1','path':'source.pdf','version':'v1'}]}))
            command=[sys.executable,'-m','contract_intelligence','inspect-pack',str(manifest),'--source-root',str(root),'--output',str(output)]
            result=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(output.stat().st_mode & 0o777,0o600)
            self.assertEqual(json.loads(output.read_text())['documents'][0]['coverage'],'not reviewed')
            self.assertNotEqual(subprocess.run(command,capture_output=True).returncode,0)
            self.assertNotEqual(subprocess.run(command[:-1]+[str(source)],capture_output=True).returncode,0)
            self.assertEqual(source.read_bytes(),original)

    def test_symlink_escape(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as other:
            root=Path(d);(root/'escape.pdf').symlink_to(Path(other)/'not-here.pdf')
            m={'documents':[{'id':'D1','path':'escape.pdf','version':'v1'}]}
            with self.assertRaises(ValueError): inspect_pack(m,root)
if __name__ == '__main__': unittest.main()
