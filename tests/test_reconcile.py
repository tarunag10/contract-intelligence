import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from reportlab.pdfgen import canvas
from contract_intelligence.reconcile import reconcile_pack

class ReconcileTests(unittest.TestCase):
    def test_pack_and_missing_schedule(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); pdf=root/'draft.pdf'
            doc=canvas.Canvas(str(pdf)); doc.drawString(72,720,'Fictional contract'); doc.showPage(); doc.showPage(); doc.save()
            manifest={'documents':[{'id':'D1','version':'v1','path':'draft.pdf'},{'id':'D2','version':'v1','path':'missing.pdf'}]}
            result=reconcile_pack(manifest,root)
            self.assertEqual(result['extractions'][0]['document_version'],'v1')
            self.assertEqual(result['extractions'][0]['source_sha256'],result['inventory']['documents'][0]['sha256'])
            self.assertEqual(result['extractions'][0]['pages'][1]['status'],'empty_or_image_review_required')
            self.assertIn('source_missing',result['inventory']['documents'][1]['flags'])
    def test_changed_source_is_not_returned_as_matching(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); pdf=root/'draft.pdf'; doc=canvas.Canvas(str(pdf)); doc.drawString(72,720,'First'); doc.save()
            manifest={'documents':[{'id':'D1','version':'v1','path':'draft.pdf'}]}
            from contract_intelligence.reconcile import extract_pdf_bytes
            def changed(data, doc_id):
                result=extract_pdf_bytes(data,doc_id); result['source_sha256']='0'*64; return result
            with patch('contract_intelligence.reconcile.extract_pdf_bytes',side_effect=changed): result=reconcile_pack(manifest,root)
            self.assertEqual(result['extractions'],[])
            self.assertIn('snapshot_mismatch',result['inventory']['documents'][0]['flags'])

    def test_cli_flags_missing_and_preserves_report(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); manifest=root/'manifest.json'; output=root/'out.json'
            manifest.write_text(json.dumps({'documents':[{'id':'D1','version':'v1','path':'missing.pdf'}]}))
            result=subprocess.run([sys.executable,'-m','contract_intelligence','reconcile-pack',str(manifest),'--source-root',str(root),'--output',str(output),'--strict'],capture_output=True,text=True)
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertIn('source_missing',json.loads(output.read_text())['inventory']['documents'][0]['flags'])
            self.assertEqual(output.stat().st_mode & 0o777,0o600)

    def test_inventory_and_extraction_use_identical_snapshot(self):
        from unittest.mock import patch
        from contract_intelligence.reconcile import extract_pdf_bytes
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); pdf=root/'draft.pdf'; doc=canvas.Canvas(str(pdf)); doc.drawString(72,720,'Original'); doc.save()
            manifest={'documents':[{'id':'D1','version':'v1','path':'draft.pdf'}]}
            def mutate(data, doc_id):
                pdf.write_bytes(b'changed after snapshot')
                return extract_pdf_bytes(data,doc_id)
            with patch('contract_intelligence.reconcile.extract_pdf_bytes',side_effect=mutate): result=reconcile_pack(manifest,root)
            self.assertEqual(result['extractions'][0]['source_sha256'],result['inventory']['documents'][0]['sha256'])
            self.assertIn('Original',result['extractions'][0]['pages'][0]['text'])
