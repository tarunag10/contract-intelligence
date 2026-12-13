import json
import unittest
from pathlib import Path

class CaseIntegrityTests(unittest.TestCase):
    def test_cases_link_expected_issues_to_supplied_clauses(self):
        cases = json.loads((Path(__file__).resolve().parents[1] / 'evaluations' / 'contract_cases.json').read_text())
        self.assertEqual({c['case_id'] for c in cases}, {'NDA-01','MSA-01','DPA-01'})
        for case in cases:
            self.assertTrue(case['missing'])
            self.assertTrue(case['expected_issues'])
            for issue in case['expected_issues']:
                self.assertIn(issue['clause'], case['clauses'])
                self.assertEqual(issue['affected'], case['side'])

if __name__ == '__main__': unittest.main()

class LegacyAdapterTests(unittest.TestCase):
    def setUp(self):
        self.cases=json.loads((Path(__file__).resolve().parents[1]/'evaluations'/'contract_cases.json').read_text())
        self.mapping={case['case_id']+'/'+issue['id']:False for case in self.cases for issue in case['expected_issues']}
    def test_adapter_preserves_legacy_and_missing_documents(self):
        from contract_intelligence.evaluation import adapt_legacy_cases, validate_suite, blind_case
        suite=adapt_legacy_cases(self.cases,self.mapping)
        self.assertEqual(validate_suite(suite)['case_count'],3)
        self.assertEqual(suite['cases'][0]['missing_documents'],self.cases[0]['missing'])
        self.assertEqual(suite['cases'][0]['legacy_case_id'],'NDA-01')
        self.assertNotIn('criteria',blind_case(suite,'LEGACY-NDA-01'))
    def test_requires_complete_explicit_criticality(self):
        from contract_intelligence.evaluation import adapt_legacy_cases
        mapping=dict(self.mapping); mapping.pop(next(iter(mapping)))
        with self.assertRaises(ValueError): adapt_legacy_cases(self.cases,mapping)
        mapping=dict(self.mapping); mapping['NDA-01/N1']='false'
        with self.assertRaises(ValueError): adapt_legacy_cases(self.cases,mapping)
        mapping=dict(self.mapping); mapping['unknown']=True
        with self.assertRaises(ValueError): adapt_legacy_cases(self.cases,mapping)
    def test_cli_refuses_incomplete_mapping(self):
        import tempfile, subprocess, sys
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); mapping=root/'mapping.json'; output=root/'suite.json'; mapping.write_text('{}')
            source=Path(__file__).resolve().parents[1]/'evaluations'/'contract_cases.json'
            command=[sys.executable,'-m','contract_intelligence','adapt-legacy-evals',str(source),str(mapping),str(output)]
            self.assertEqual(subprocess.run(command,capture_output=True).returncode,2); self.assertFalse(output.exists())
            mapping.write_text(json.dumps(self.mapping))
            result=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr); self.assertEqual(output.stat().st_mode & 0o777,0o600)
