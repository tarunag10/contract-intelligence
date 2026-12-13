import copy
import json
import subprocess
import sys
from pathlib import Path
import unittest
from contract_intelligence.matter import validate_matter

class MatterTests(unittest.TestCase):
    def setUp(self):
        self.record={'schema_version':'1','matter_id':'fictional','documents':[{'id':'D1','status':'received','owner':'reviewer','current_version':'v1','versions':[{'id':'v1','sha256':'a'*64,'coverage':'partial'}]},{'id':'schedule','status':'expected','owner':'reviewer','versions':[]}]}
    def test_missing_schedule_and_version_replacement(self):
        self.assertEqual(validate_matter(self.record)['outstanding'],['D1','schedule'])
        self.record['documents'][0]['versions'].append({'id':'v2','sha256':'b'*64,'coverage':'outstanding'})
        self.assertEqual(validate_matter(self.record)['document_count'],2)
    def test_invalid_duplicate_and_status(self):
        bad=copy.deepcopy(self.record); bad['documents'].append(bad['documents'][0])
        with self.assertRaises(ValueError): validate_matter(bad)
        bad=copy.deepcopy(self.record); bad['documents'][1]['status']='unknown'
        with self.assertRaises(ValueError): validate_matter(bad)
        bad=copy.deepcopy(self.record); bad['documents'][1]['versions']=[{'id':'v1','sha256':'a'*64,'coverage':'reviewed'}]
        with self.assertRaises(ValueError): validate_matter(bad)

    def test_current_version_and_review_evidence(self):
        doc=self.record['documents'][0]; doc['versions'][0].update(coverage='reviewed',reviewer='R',review_evidence='E')
        doc['versions'].append({'id':'v2','sha256':'b'*64,'coverage':'outstanding'}); doc['current_version']='v2'
        self.assertIn('D1',validate_matter(self.record)['outstanding'])
        doc['current_version']='v1'; self.assertNotIn('D1',validate_matter(self.record)['outstanding'])
        del doc['versions'][0]['review_evidence']
        with self.assertRaises(ValueError): validate_matter(self.record)
        doc['current_version']='missing'
        with self.assertRaises(ValueError): validate_matter(self.record)

    def test_cli_reports_current_version_and_missing_schedule(self):
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run([sys.executable,'-m','contract_intelligence','check-matter','examples/formal/matter.json'],cwd=root,capture_output=True,text=True)
        self.assertEqual(result.returncode,1,result.stderr)
        self.assertEqual(json.loads(result.stdout)['outstanding'],['D1','schedule'])
