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

class MatterDecisionTests(unittest.TestCase):
    setUp = DecisionTests.setUp
    def matter(self):
        return {'schema_version':'1','matter_id':'fictional','documents':[{'id':'D1','status':'received','owner':'reviewer','current_version':'v1','versions':[{'id':'v1','sha256':'a'*64,'coverage':'reviewed','reviewer':'R','review_evidence':'E'}]}], 'issues':[{'id':'I1','document_id':'D1'}]}
    def test_current_source_and_stale_source(self):
        from contract_intelligence.decisions import check_matter_decisions
        matter=self.matter()
        self.assertEqual(check_matter_decisions(matter,self.record)['result'],'no structural blockers found')
        matter['documents'][0]['versions'].append({'id':'v2','sha256':'b'*64,'coverage':'outstanding'})
        matter['documents'][0]['current_version']='v2'
        blockers=check_matter_decisions(matter,self.record)['blockers']
        self.assertIn('change source is not current: C1',blockers);self.assertIn('matter source outstanding: D1',blockers)
    def test_cross_matter_and_wrong_issue(self):
        from contract_intelligence.decisions import check_matter_decisions
        matter=self.matter();matter['matter_id']='other'
        with self.assertRaisesRegex(ValueError,'matter IDs differ'): check_matter_decisions(matter,self.record)
        matter=self.matter();matter['issues'][0]['id']='other'
        with self.assertRaisesRegex(ValueError,'unknown issue'): check_matter_decisions(matter,self.record)
    def test_linked_cli_blocks_stale_version(self):
        matter=self.matter();matter['documents'][0]['versions'].append({'id':'v2','sha256':'b'*64,'coverage':'outstanding'});matter['documents'][0]['current_version']='v2'
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);mp=root/'matter.json';hp=root/'history.json';mp.write_text(json.dumps(matter));hp.write_text(json.dumps(self.record))
            result=subprocess.run([sys.executable,'-m','contract_intelligence','check-matter-decisions',str(mp),str(hp)],capture_output=True,text=True)
            self.assertEqual(result.returncode,1,result.stderr);self.assertIn('change source is not current',result.stdout)

class TextChangeTests(unittest.TestCase):
    def setUp(self):
        import hashlib
        self.source=b'The fee is 100.';self.target=b'The fee is 200.'
        self.record={'matter_id':'fictional','changes':[{'id':'C1','issue_id':'I1','document_id':'D1','source_version':'v1','source_sha256':hashlib.sha256(self.source).hexdigest(),'target_version':'v2','target_sha256':hashlib.sha256(self.target).hexdigest(),'source_locator':'clause 1','scope':'wording','incorporated':True,'source_text':'fee is 100','proposed_text':'fee is 200'}], 'decisions':[]}
        c=self.record['changes'][0];self.record['decisions']=[{'id':'A1','change_id':'C1','owner':'client','scope':'wording','source_version':'v1','source_sha256':c['source_sha256'],'target_version':'v2','target_sha256':c['target_sha256'],'disposition':'approve_wording','evidence_reference':'record'}]
    def test_exact_match_and_changed_bytes(self):
        from contract_intelligence.decisions import check_text_changes
        result=check_text_changes(self.record,self.source,self.target)
        self.assertEqual(result['changes'][0]['flags'],[])
        flags=check_text_changes(self.record,self.source,self.target+b' altered')['changes'][0]['flags']
        self.assertIn('target_hash_mismatch',flags)
    def test_unapproved_or_ambiguous_text_is_flagged(self):
        from contract_intelligence.decisions import check_text_changes
        self.record['changes'][0]['incorporated']=False
        result=check_text_changes(self.record,self.source,self.target)
        self.assertIn('unclaimed_proposal_present',result['changes'][0]['flags'])
        self.record['changes'][0]['incorporated']=True
        result=check_text_changes(self.record,self.source,self.target+b' fee is 200')
        self.assertIn('target_text_ambiguous',result['changes'][0]['flags'])
    def test_cli_detects_missing_approval_target_hash(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);history=root/'history.json';source=root/'source.txt';target=root/'target.txt'
            history.write_text(json.dumps(self.record));source.write_bytes(self.source);target.write_bytes(self.target)
            command=[sys.executable,'-m','contract_intelligence','check-text-changes',str(history),str(source),str(target)]
            result=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            del self.record['decisions'][0]['target_sha256'];history.write_text(json.dumps(self.record))
            result=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(result.returncode,1,result.stderr);self.assertIn('approval_target_hash_missing_or_mismatch',result.stdout)
