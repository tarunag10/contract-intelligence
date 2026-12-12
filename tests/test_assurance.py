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

class EvaluationTests(unittest.TestCase):
    def test_interval_conflict_and_overlap(self):
        from contract_intelligence.assurance import check_intervals
        record = json.loads((P / 'intervals.json').read_text())
        self.assertEqual(check_intervals(record)['result'], 'no overlap')
        record['intervals'][1]['maximum'] = 40
        self.assertEqual(check_intervals(record)['intersection'], [30, 40])
        record['intervals'][0]['minimum'] = True
        with self.assertRaises(ValueError): check_intervals(record)
    def test_qa_blocks_gaps_conflicts_and_absent_independent_review(self):
        from contract_intelligence.assurance import qa_check
        record = json.loads((P / 'qa_incomplete.json').read_text())
        result = qa_check(record)
        self.assertEqual(result['result'], 'blocked'); self.assertEqual(len(result['blockers']), 3)
        record['documents'][1]['coverage']='complete'; record['issues'][0]['status']='resolved'
        record['independent_qa']={'performed':True,'reviewer':record['lead_reviewer'],'evidence':'record'}
        with self.assertRaises(ValueError): qa_check(record)
        record['independent_qa']['reviewer']='fictional-reviewer-2'
        self.assertEqual(qa_check(record)['result'], 'no structural blockers found')

class AgentPlanTests(unittest.TestCase):
    def test_waves_and_missing_evidence(self):
        from contract_intelligence.assurance import agent_plan
        record = json.loads((P / 'agent_plan.json').read_text())
        result = agent_plan(record)
        self.assertEqual(result['waves'][-1], ['contract-quality'])
        self.assertEqual(result['scope'], record['scope']); self.assertEqual(result['sources'][0]['version'], 'draft-1')
        self.assertTrue(any('incomplete' in x for x in result['warnings']))
        record['independent_qa'] = False
        self.assertNotIn(['contract-quality'], agent_plan(record)['waves'])
        record['sources'][0]['status'] = 'GUESS'
        with self.assertRaises(ValueError): agent_plan(record)

if __name__ == '__main__': unittest.main()
