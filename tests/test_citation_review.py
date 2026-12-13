import copy
import json
import unittest
from pathlib import Path
from contract_intelligence.evaluation import score_citations, compare_reviewers

class CitationReviewTests(unittest.TestCase):
    def test_citation_counts_and_incomplete(self):
        record={'case_id':'X','reviewer':'R','response_reference':'response','review_complete':True,'citations':[{'id':'C1','response_locator':'p1','judgment':'supported','assessment_evidence':'source 1'},{'id':'C2','response_locator':'p2','judgment':'unsupported','assessment_evidence':'source absent'}]}
        result=score_citations(record);self.assertEqual(result['supported_rate'],0.5)
        record['citations'].append({'id':'C3','response_locator':'p3','judgment':'ungraded'})
        self.assertIsNone(score_citations(record)['supported_rate'])
        record['citations'].append(copy.deepcopy(record['citations'][0]))
        with self.assertRaises(ValueError):score_citations(record)
    def test_reviewer_disagreement_and_missing(self):
        root=Path(__file__).resolve().parents[1]/'evaluations'
        suite=json.loads((root/'scenarios.json').read_text());a=json.loads((root/'example-review.json').read_text());b=copy.deepcopy(a)
        b['reviewer']='second';b['judgments'][0]['score']=0
        result=compare_reviewers(suite,a,b)
        self.assertEqual(result['disagreements'],['E1']);self.assertTrue(result['adjudication_required']);self.assertEqual(result['first_missing'],['E3'])
        b['reviewer']=a['reviewer'].upper()
        with self.assertRaises(ValueError): compare_reviewers(suite,a,b)
    def test_cli_incomplete_and_unsupported_exit(self):
        import subprocess,sys,tempfile
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'citations.json'
            record={'case_id':'X','reviewer':'R','response_reference':'response','review_complete':True,'citations':[{'id':'C1','response_locator':'p1','judgment':'unsupported','assessment_evidence':'no support'}]}
            path.write_text(json.dumps(record))
            result=subprocess.run([sys.executable,'-m','contract_intelligence','score-citations',str(path)],capture_output=True,text=True)
            self.assertEqual(result.returncode,1,result.stderr);self.assertEqual(json.loads(result.stdout)['counts']['unsupported'],1)
