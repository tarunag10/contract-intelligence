import copy
import unittest
from contract_intelligence.evaluation import score_issue_findings

class IssueScoringTests(unittest.TestCase):
    def setUp(self):
        self.record={'case_id':'fictional','reviewer':'reviewer','response_reference':'response','review_complete':True,
            'expected_issues':[{'id':'I1','evidence':'clause 1','critical':False},{'id':'I2','evidence':'clause 2','critical':True}],
            'findings':[{'id':'F1','evidence':'response 1','judgment':'matched','issue_id':'I1'},{'id':'F2','evidence':'response 2','judgment':'false_positive'}]}
    def test_precision_recall_and_critical_miss(self):
        result=score_issue_findings(self.record)
        self.assertEqual((result['true_positives'],result['false_positives'],result['false_negatives']),(1,1,1))
        self.assertEqual((result['precision'],result['recall']),(0.5,0.5));self.assertEqual(result['critical_misses'],['I2'])
    def test_duplicates_incomplete_and_zero_denominators(self):
        duplicate=copy.deepcopy(self.record['findings'][0]);duplicate['id']='F3';self.record['findings'].append(duplicate)
        self.assertEqual(score_issue_findings(self.record)['duplicate_findings'],['F3'])
        self.record['findings'].append({'id':'F4','evidence':'response 4','judgment':'ungraded'})
        result=score_issue_findings(self.record);self.assertEqual(result['status'],'incomplete');self.assertIsNone(result['recall']);self.assertIsNone(result['false_negatives'])
        self.record.update(findings=[],expected_issues=[])
        result=score_issue_findings(self.record);self.assertIsNone(result['precision']);self.assertIsNone(result['recall'])
    def test_unknown_and_duplicate_ids_rejected(self):
        self.record['findings'][0]['issue_id']='unknown'
        with self.assertRaises(ValueError): score_issue_findings(self.record)
        self.record['findings'][0]['issue_id']='I1';self.record['findings'].append(copy.deepcopy(self.record['findings'][0]))
        with self.assertRaises(ValueError): score_issue_findings(self.record)
    def test_cli_critical_miss_is_nonzero(self):
        import json, subprocess, sys, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'review.json';path.write_text(json.dumps(self.record))
            result=subprocess.run([sys.executable,'-m','contract_intelligence','score-issue-findings',str(path)],capture_output=True,text=True)
            self.assertEqual(result.returncode,1,result.stderr);self.assertEqual(json.loads(result.stdout)['critical_misses'],['I2'])
