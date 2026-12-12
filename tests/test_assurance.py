import json
import unittest
from pathlib import Path
from contract_intelligence.assurance import capped_claim, check_handoff, check_transition

P = Path(__file__).resolve().parents[1] / 'examples' / 'formal'
class AssuranceTests(unittest.TestCase):
    def fixture(self, name): return json.loads((P / name).read_text())
    def test_cap_and_invalid_inputs(self):
        record = self.fixture('cap.json')
        self.assertEqual(capped_claim(record)['modelled_amount_minor_units'], 100000000)
        record['claim_minor_units'] = 2
        self.assertEqual(capped_claim(record)['modelled_amount_minor_units'], 2)
        for bad in (-1, True, 1.2, None):
            record['cap_minor_units'] = bad
            with self.assertRaises(ValueError): capped_claim(record)
        record = self.fixture('cap.json'); record['cap_applicable'] = False
        with self.assertRaises(ValueError): capped_claim(record)
        record = self.fixture('cap.json'); record['clause_locator'] = ''
        with self.assertRaises(ValueError): capped_claim(record)
    def test_handoff_evidence_and_independence(self):
        record = self.fixture('handoff.json'); self.assertEqual(check_handoff(record)['result'], 'structurally valid')
        record['findings'][0]['source_id'] = 'missing'
        with self.assertRaises(ValueError): check_handoff(record)
        record = self.fixture('handoff.json'); record['review_mode'] = 'independent'
        with self.assertRaises(ValueError): check_handoff(record)
        record['independent_reviewer'] = record['originator']; record['independent_review_evidence'] = 'Example'
        with self.assertRaises(ValueError): check_handoff(record)
    def test_transition_is_simulated_and_guarded(self):
        record = self.fixture('transition.json'); self.assertEqual(check_transition(record)['result'], 'structurally allowed')
        record['proposed_state'] = 'effective'
        with self.assertRaises(ValueError): check_transition(record)
        record = self.fixture('transition.json'); record['evidence'] = ''
        with self.assertRaises(ValueError): check_transition(record)
if __name__ == '__main__': unittest.main()
