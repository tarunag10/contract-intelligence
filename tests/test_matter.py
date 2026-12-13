import copy
import unittest
from contract_intelligence.matter import validate_matter

class MatterTests(unittest.TestCase):
    def setUp(self):
        self.record={'schema_version':'1','matter_id':'fictional','documents':[{'id':'D1','status':'received','owner':'reviewer','versions':[{'id':'v1','sha256':'a'*64,'coverage':'partial'}]},{'id':'schedule','status':'expected','owner':'reviewer','versions':[]}]}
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
