import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path
from contract_intelligence.evaluation import validate_suite, summarise_review, blind_case

P = Path(__file__).resolve().parents[1] / 'evaluations'
class EvaluationSuiteTests(unittest.TestCase):
    def setUp(self):
        self.suite=json.loads((P/'scenarios.json').read_text()); self.review=json.loads((P/'example-review.json').read_text())
    def test_blind_case_hides_expected_criteria(self):
        case=blind_case(self.suite,'NDA-R01')
        self.assertNotIn('criteria',case); self.assertIn('1.1',case['source_excerpts'])
        with self.assertRaises(ValueError): blind_case(self.suite,'MISSING')
    def test_fixture_integrity_and_coverage(self):
        self.assertEqual(validate_suite(self.suite)['case_count'],15)
        self.assertTrue({'NDA','MSA','DPA','SPA','SHAREHOLDERS','LOAN'} <= {c['contract_type'] for c in self.suite['cases']})
        bad=copy.deepcopy(self.suite);bad['cases'][0]['criteria'][0]['locator']='missing'
        with self.assertRaises(ValueError): validate_suite(bad)
        bad=copy.deepcopy(self.suite);bad['cases'][1]['case_id']=bad['cases'][0]['case_id']
        with self.assertRaises(ValueError): validate_suite(bad)
    def test_longer_cases_preserve_blind_answer_boundary(self):
        suite=json.loads((P/'longer_cases.json').read_text())
        self.assertEqual(validate_suite(suite)['case_count'],3)
        for case in suite['cases']:
            blind=blind_case(suite,case['case_id']);self.assertNotIn('criteria',blind)
            self.assertGreaterEqual(len(blind['source_excerpts']),6)
    def test_incomplete_never_produces_score(self):
        result=summarise_review(self.suite,self.review)
        self.assertEqual(result['status'],'incomplete');self.assertIsNone(result['score']);self.assertEqual(result['missing_criteria'],['E3'])
    def test_completed_critical_and_self_review(self):
        self.review['reviewer']=self.review['response_author']; self.review['judgments'].append({'criterion_id':'E3','score':0,'evidence':'Example missing safety disclosure'})
        result=summarise_review(self.suite,self.review)
        self.assertEqual(result['score'],3);self.assertEqual(result['critical_concerns'],['E3']);self.assertEqual(result['review_relation'],'self-assessment')
    def test_invalid_scores_and_evidence(self):
        for score in (True,3,-1,'2'):
            review=copy.deepcopy(self.review);review['judgments'][0]['score']=score
            with self.assertRaises(ValueError): summarise_review(self.suite,review)
        review=copy.deepcopy(self.review);review['judgments'][0]['evidence']=''
        with self.assertRaises(ValueError): summarise_review(self.suite,review)
        review=copy.deepcopy(self.review);review['judgments'].append(review['judgments'][0])
        with self.assertRaises(ValueError): summarise_review(self.suite,review)
        review=copy.deepcopy(self.review);review['suite_version']='2.0'
        with self.assertRaises(ValueError): summarise_review(self.suite,review)
if __name__ == '__main__': unittest.main()

class SuiteInventoryTests(unittest.TestCase):
    def test_counts_and_detects_cross_suite_duplicates(self):
        from contract_intelligence.evaluation import inventory_suites
        a=json.loads((P/'scenarios.json').read_text()); b=json.loads((P/'longer_cases.json').read_text())
        result=inventory_suites([a,b])
        self.assertEqual((result['case_count'],result['criteria_count'],result['critical_count']),(18,59,29))
        b['cases'][0]['case_id']=a['cases'][0]['case_id']
        with self.assertRaisesRegex(ValueError,'case ID'): inventory_suites([a,b])
    def test_exact_overlap_and_invalid_reference(self):
        from contract_intelligence.evaluation import inventory_suites
        a=json.loads((P/'scenarios.json').read_text()); b=json.loads((P/'longer_cases.json').read_text())
        b['cases'][0]['source_excerpts']['1']=next(iter(a['cases'][0]['source_excerpts'].values()))
        self.assertTrue(inventory_suites([a,b])['exact_excerpt_overlaps'])
        b['cases'][0]['criteria'][0]['locator']='not present'
        with self.assertRaises(ValueError): inventory_suites([a,b])

    def test_inventory_cli(self):
        result=subprocess.run([sys.executable,'-m','contract_intelligence','inventory-evals',str(P/'scenarios.json'),str(P/'longer_cases.json')],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)['case_count'],18)

class BlindExportTests(unittest.TestCase):
    def test_package_is_blind_and_versioned(self):
        from contract_intelligence.evaluation import make_blind_package
        suite=json.loads((P/'scenarios.json').read_text())
        package=make_blind_package(suite,'NDA-R01')
        self.assertNotIn('criteria',package['case'])
        self.assertEqual(package,make_blind_package(suite,'NDA-R01'))
        changed=copy.deepcopy(suite);changed['cases'][0]['criteria'][0]['expectation']+=' changed'
        modified=make_blind_package(changed,'NDA-R01')
        self.assertNotEqual(package['suite_sha256'],modified['suite_sha256'])
        self.assertEqual(package['case_sha256'],modified['case_sha256'])
    def test_cli_private_export_and_overwrite_refusal(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            output=Path(folder)/'blind.json'
            command=[sys.executable,'-m','contract_intelligence','export-blind-case',str(P/'scenarios.json'),'NDA-R01',str(output)]
            result=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(output.stat().st_mode & 0o777,0o600)
            self.assertNotIn('criteria',json.loads(output.read_text())['case'])
            self.assertNotEqual(subprocess.run(command,capture_output=True).returncode,0)

class CaptureTests(unittest.TestCase):
    def setUp(self):
        from contract_intelligence.evaluation import make_blind_package
        self.suite=json.loads((P/'scenarios.json').read_text());self.package=make_blind_package(self.suite,'NDA-R01')
        self.metadata={'run_id':'fictional','host':'test','model':'none','commit':'example','prompt_sha256':'a'*64,'recorded_at':'2026-12-13','status':'completed'}
    def test_roundtrip_and_changed_response(self):
        from contract_intelligence.evaluation import capture_response,verify_capture
        record=capture_response(self.package,b'fictional response',self.metadata)
        self.assertEqual(verify_capture(self.suite,self.package,record,b'fictional response')['result'],'matched')
        with self.assertRaises(ValueError): verify_capture(self.suite,self.package,record,b'changed')
        suite=copy.deepcopy(self.suite);suite['cases'][0]['criteria'][0]['expectation']+=' changed'
        with self.assertRaises(ValueError): verify_capture(suite,self.package,record,b'fictional response')
    def test_interrupted_and_tampered_case(self):
        from contract_intelligence.evaluation import capture_response
        self.metadata['status']='interrupted'
        self.assertEqual(capture_response(self.package,b'',self.metadata)['metadata']['status'],'interrupted')
        self.metadata['status']='completed'
        with self.assertRaises(ValueError): capture_response(self.package,b'',self.metadata)
        self.package['case']['scope']='changed'
        with self.assertRaises(ValueError): capture_response(self.package,b'response',self.metadata)
    def test_capture_cli_and_replay_detects_tampering(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); package=root/'case.json';metadata=root/'metadata.json';response=root/'response.txt';record=root/'capture.json'
            package.write_text(json.dumps(self.package));metadata.write_text(json.dumps(self.metadata));response.write_text('fictional')
            command=[sys.executable,'-m','contract_intelligence','capture-eval-response',str(package),str(response),str(metadata),str(record)]
            result=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(record.stat().st_mode & 0o777,0o600)
            verify=[sys.executable,'-m','contract_intelligence','verify-eval-capture',str(P/'scenarios.json'),str(package),str(record),str(response)]
            self.assertEqual(subprocess.run(verify,capture_output=True).returncode,0)
            response.write_text('changed')
            self.assertEqual(subprocess.run(verify,capture_output=True).returncode,2)

class RunSummaryTests(unittest.TestCase):
    def setUp(self):
        self.suite=json.loads((P/'scenarios.json').read_text());self.review=json.loads((P/'example-review.json').read_text())
    def test_incomplete_and_missing_denominators(self):
        from contract_intelligence.evaluation import summarise_run
        planned=['NDA-R01','NDA-D01']; result=summarise_run(self.suite,planned,[self.review])
        self.assertEqual((result['planned_count'],result['completed_count']),(2,0))
        self.assertEqual(result['missing_cases'],['NDA-D01']);self.assertEqual(result['incomplete_cases'],['NDA-R01'])
        self.assertIsNone(result['macro_score']);self.assertTrue(result['ungraded_critical'])
    def test_critical_concern_and_duplicate_review(self):
        from contract_intelligence.evaluation import summarise_run
        self.review['judgments'].append({'criterion_id':'E3','score':0,'evidence':'missing'})
        result=summarise_run(self.suite,['NDA-R01'],[self.review])
        self.assertEqual(result['completed_count'],1);self.assertEqual(result['critical_concerns'],[{'case_id':'NDA-R01','criterion_id':'E3'}])
        self.assertIsNotNone(result['macro_score'])
        with self.assertRaises(ValueError): summarise_run(self.suite,['NDA-R01'],[self.review,self.review])
    def test_cli_incomplete_run_returns_blocked(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            run=Path(folder)/'run.json';run.write_text(json.dumps({'planned_case_ids':['NDA-R01','NDA-D01'],'reviews':[self.review]}))
            result=subprocess.run([sys.executable,'-m','contract_intelligence','summarise-eval-run',str(P/'scenarios.json'),str(run)],capture_output=True,text=True)
            self.assertEqual(result.returncode,1,result.stderr)
            report=json.loads(result.stdout);self.assertEqual(report['groups']['contract_type']['NDA']['planned'],2)
            self.assertIsNone(report['groups']['contract_type']['NDA']['macro_score'])
