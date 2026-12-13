import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from contract_intelligence.reconcile import reconcile_ocr_batches

class OCRReconcileTests(unittest.TestCase):
    def setUp(self):
        self.extraction={'document_id':'D1','source_sha256':'a'*64,'page_count':3,'extractor':'pypdf','pages':[{'page':1,'text':'pay 100','status':'text_extracted_unverified'},{'page':3,'text':'','status':'empty_or_image_review_required'}]}
        self.batch={'document_id':'D1','source_sha256':'a'*64,'source_page_count':3,'selected_page_range':[1,2],'extractor':'tesseract_local','language':'eng','pages':[{'page':1,'text':'pay 100','status':'ocr_text_unverified'},{'page':2,'text':'pay 900','status':'ocr_text_unverified'}]}
    def test_preserves_batches_and_conflicts(self):
        other=copy.deepcopy(self.batch); other['selected_page_range']=[2,2]; other['pages']=[{'page':2,'text':'pay 100','status':'ocr_text_unverified'}]
        result=reconcile_ocr_batches(self.extraction,[self.batch,other])
        self.assertEqual([p['status'] for p in result['pages']],['review_required','conflicting_readings','review_required'])
        self.assertEqual([r['text'] for r in result['pages'][1]['readings']],['pay 900','pay 100'])
    def test_rejects_stale_and_incomplete_batches(self):
        bad=copy.deepcopy(self.batch); bad['source_sha256']='b'*64
        with self.assertRaises(ValueError): reconcile_ocr_batches(self.extraction,[bad])
        bad=copy.deepcopy(self.batch); bad['pages'].pop()
        with self.assertRaises(ValueError): reconcile_ocr_batches(self.extraction,[bad])
        result=reconcile_ocr_batches(self.extraction,[])
        self.assertEqual(result['pages'][1]['status'],'missing_page')

    def test_cli_writes_private_report_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); extraction=root/'extraction.json'; batches=root/'batches.json'; output=root/'result.json'
            extraction.write_text(json.dumps(self.extraction)); batches.write_text(json.dumps([self.batch]))
            command=[sys.executable,'-m','contract_intelligence','reconcile-ocr',str(extraction),str(batches),str(output)]
            result=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr); self.assertEqual(output.stat().st_mode & 0o777,0o600)
            self.assertNotEqual(subprocess.run(command,capture_output=True).returncode,0)
            self.assertEqual(json.loads(output.read_text())['pages'][1]['status'],'review_required')
