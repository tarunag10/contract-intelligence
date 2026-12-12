import json
import unittest
from pathlib import Path
from contract_intelligence.traceability import check_trace

class TraceTests(unittest.TestCase):
    def setUp(self):
        self.record=json.loads((Path(__file__).resolve().parents[1]/'examples/formal/trace.json').read_text())
    def test_gaps_block_and_decisions_are_not_verified(self):
        result=check_trace(self.record);self.assertEqual(result['result'],'blocked');self.assertEqual(len(result['blockers']),3)
        self.record['documents'][0].update({'coverage':'reviewed','reviewer':'fictional reviewer','review_evidence':'fictional record'});self.record['issues'][0]['status']='resolved';self.record['decisions'][0].update({'status':'approved','evidence_reference':'fictional decision'})
        result=check_trace(self.record);self.assertEqual(result['result'],'no structural blockers found');self.assertIn('not verified',result['limitation'])
    def test_review_and_resolution_require_recorded_evidence(self):
        self.record['documents'][0]['coverage']='reviewed'
        with self.assertRaises(ValueError): check_trace(self.record)
        self.record['documents'][0].update({'reviewer':'reviewer','review_evidence':'record'})
        self.record['issues'][0]['status']='resolved'; self.record['decisions']=[]
        self.assertIn('resolved issue has no recorded decision: I1',check_trace(self.record)['blockers'])

    def test_bad_references_and_pages(self):
        self.record['issues'][0]['page']=4
        with self.assertRaises(ValueError): check_trace(self.record)
        self.record['issues'][0]['page']=True
        with self.assertRaises(ValueError): check_trace(self.record)
        self.record['issues'][0]['page']=2;self.record['changes'][0]['issue_id']='MISSING'
        with self.assertRaises(ValueError): check_trace(self.record)
    def test_invalid_digest_and_duplicate(self):
        self.record['documents'][0]['sha256']='bad'
        with self.assertRaises(ValueError): check_trace(self.record)
        self.record['documents'][0]['sha256']='a'*64;self.record['documents'].append(self.record['documents'][0])
        with self.assertRaises(ValueError): check_trace(self.record)
if __name__ == '__main__': unittest.main()
