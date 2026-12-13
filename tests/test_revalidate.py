import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from reportlab.pdfgen import canvas
from contract_intelligence.pack_inventory import inspect_pack
from contract_intelligence.reconcile import revalidate_pack

class RevalidateTests(unittest.TestCase):
    def test_unchanged_changed_and_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); source=root/'draft.pdf'
            def write(text):
                pdf=canvas.Canvas(str(source));pdf.drawString(72,720,text);pdf.save()
            write('Original')
            manifest={'documents':[{'id':'D1','version':'v1','path':'draft.pdf'}]}
            prior=inspect_pack(manifest,root)
            self.assertEqual(revalidate_pack(manifest,root,prior)['documents'][0]['flags'],[])
            write('Changed')
            self.assertIn('source_changed',revalidate_pack(manifest,root,prior)['documents'][0]['flags'])
            source.unlink()
            self.assertIn('source_missing',revalidate_pack(manifest,root,prior)['documents'][0]['flags'])
    def test_identity_and_missing_metadata(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);manifest={'documents':[{'id':'D1','version':'v2','path':'missing.pdf'}]}
            prior={'documents':[{'id':'D1','version':'v1','path':'missing.pdf','sha256':None,'page_count':None}]}
            flags=revalidate_pack(manifest,root,prior)['documents'][0]['flags']
            self.assertIn('identity_changed',flags);self.assertIn('prior_hash_unavailable',flags)
            prior['documents'][0]['id']='D2'
            with self.assertRaises(ValueError): revalidate_pack(manifest,root,prior)

    def test_cli_reports_changed_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); source=root/'draft.pdf'; pdf=canvas.Canvas(str(source));pdf.drawString(72,720,'Original');pdf.save()
            manifest={'documents':[{'id':'D1','version':'v1','path':'draft.pdf'}]}; prior=inspect_pack(manifest,root)
            manifest_path=root/'manifest.json';prior_path=root/'prior.json';manifest_path.write_text(json.dumps(manifest));prior_path.write_text(json.dumps(prior))
            command=[sys.executable,'-m','contract_intelligence','revalidate-pack',str(manifest_path),str(prior_path),'--source-root',str(root)]
            self.assertEqual(subprocess.run(command,capture_output=True).returncode,0)
            source.write_bytes(b'changed')
            result=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(result.returncode,1,result.stderr);self.assertIn('source_changed',result.stdout)
