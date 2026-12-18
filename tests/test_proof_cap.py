import copy
import json
import subprocess
import sys
import unittest
from contract_intelligence import proof_cap
from contract_intelligence.assurance import capped_claim


class ProofCapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = proof_cap.cases()
        cls.good = proof_cap.load(proof_cap.ROOT / 'evaluations/proof_cap/illustrative-correct.json')
        cls.bad = proof_cap.load(proof_cap.ROOT / 'evaluations/proof_cap/deliberately-incorrect.json')

    def test_blind_allowlist_excludes_answers(self):
        blind = proof_cap.blind(self.suite)
        self.assertNotIn('reference', json.dumps(blind))
        self.assertEqual(len(blind), 9)

    def test_calculator_properties_over_boundaries(self):
        # Finite regression evidence, not a proof of Python/Lean equivalence.
        record = copy.deepcopy(self.suite[0]['reference']['calculator_record'])
        for cap in (0, 1, 100000, 10**30):
            previous = -1
            for claim in (0, 1, 99999, 100000, 100001, 10**30):
                record.update(claim_minor_units=claim, cap_minor_units=cap)
                result = capped_claim(record)['modelled_amount_minor_units']
                self.assertLessEqual(result, cap)
                self.assertLessEqual(result, claim)
                if claim <= cap:
                    self.assertEqual(result, claim)
                record['claim_minor_units'] = result
                self.assertEqual(capped_claim(record)['modelled_amount_minor_units'], result)
                self.assertGreaterEqual(result, previous)
                previous = result

    def test_comparison_detects_bad_math_and_wrong_assumptions(self):
        good, bad = proof_cap.compare(self.suite, [self.good, self.bad])
        self.assertEqual(good['mechanical_passes'], 9)
        self.assertEqual(bad['mechanical_passes'], 5)
        by_id = {r['case_id']: r for r in bad['cases']}
        self.assertEqual(by_id['PC-04']['calculation']['status'], 'fail')
        self.assertFalse(by_id['PC-07']['classification_reference_match'])
        self.assertFalse(by_id['PC-08']['classification_reference_match'])
        self.assertEqual(by_id['PC-09']['calculation']['status'], 'fail')
        self.assertEqual(by_id['PC-07']['review']['citation_accuracy'], 'human_review_required')

    def test_missing_duplicate_and_unknown_responses(self):
        partial = copy.deepcopy(self.good)
        partial['responses'].pop()
        self.assertEqual(proof_cap.compare(self.suite, [partial])[0]['missing_case_ids'], ['PC-09'])
        partial['responses'].append(partial['responses'][0])
        with self.assertRaises(ValueError): proof_cap.compare(self.suite, [partial])
        partial['responses'][-1] = dict(partial['responses'][-1], case_id='UNKNOWN')
        with self.assertRaises(ValueError): proof_cap.compare(self.suite, [partial])

    def test_bad_amount_rejected_and_false_citation_not_validated(self):
        response = copy.deepcopy(self.good['responses'][0])
        response['amount_minor_units'] = True
        with self.assertRaises(ValueError): proof_cap.evaluate(self.suite[0], response)
        response['amount_minor_units'] = 0
        response['citations'] = ['invented']
        report = proof_cap.evaluate(self.suite[0], response)
        self.assertTrue(report['mechanical_checks_passed'])
        self.assertEqual(report['review']['citation_accuracy'], 'human_review_required')

    def test_cli_blind_and_comparison(self):
        result = subprocess.run([sys.executable, '-m', 'contract_intelligence.proof_cap', 'blind'], capture_output=True, text=True, check=True)
        self.assertEqual(len(json.loads(result.stdout)), 9)
        result = subprocess.run([sys.executable, '-m', 'contract_intelligence.proof_cap', 'compare', 'evaluations/proof_cap/deliberately-incorrect.json'], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout)[0]['mechanical_passes'], 5)


if __name__ == '__main__': unittest.main()
