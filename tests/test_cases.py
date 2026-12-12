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
