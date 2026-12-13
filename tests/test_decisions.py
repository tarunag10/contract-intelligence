import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from contract_intelligence.decisions import check_decision_history

class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.record={'matter_id':'fictional','changes':[{'id':'C1','issue_id':'I1','document_id':'D1','source_version':'v1','source_sha256':'a'*64,'target_version':'v2','source_locator':'clause 1','scope':'wording','incorporated':False}], 'decisions':[{'id':'A1','change_id':'C1','owner':'client','scope':'wording','source_version':'v1','source_sha256':'a'*64,'target_version':'v2','disposition':'reject','evidence_reference':'record','rationale':'not required'}]}
    def test_rejected_wording_and_no_change(self):
        self.assertEqual(check_decision_history(self.record)['result'],'no structural blockers found')
        self.record['changes'][0]['incorporated']=True
        self.assertIn('incorporated wording lacks approval: C1',check_decision_history(self.record)['blockers'])
    def test_new_version_reopens_and_superseding_decision(self):
        change=self.record['changes'][0];change.update(source_version='v2',source_sha256='b'*64,incorporated=True)
        self.assertIn('decision source or scope changed: C1',check_decision_history(self.record)['blockers'])
        decision=copy.deepcopy(self.record['decisions'][0]);decision.update(id='A2',supersedes='A1',source_version='v2',source_sha256='b'*64,disposition='approve_wording')
        self.record['decisions'].append(decision)
        self.assertEqual(check_decision_history(self.record)['result'],'no structural blockers found')
    def test_conflict_and_invalid_history(self):
        decision=copy.deepcopy(self.record['decisions'][0]);decision['id']='A2';self.record['decisions'].append(decision)
        self.assertIn('conflicting active decisions: C1',check_decision_history(self.record)['blockers'])
        decision['supersedes']='missing'
        with self.assertRaises(ValueError): check_decision_history(self.record)
        decision['supersedes']='A1';del decision['rationale']
        with self.assertRaises(ValueError): check_decision_history(self.record)

    def test_cli_exit_and_no_sensitive_text_in_output(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'record.json';path.write_text(json.dumps(self.record))
            command=[sys.executable,'-m','contract_intelligence','check-decisions',str(path)]
            result=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr);self.assertNotIn('not required',result.stdout)
            self.record['changes'][0]['incorporated']=True;path.write_text(json.dumps(self.record))
            self.assertEqual(subprocess.run(command,capture_output=True).returncode,1)
