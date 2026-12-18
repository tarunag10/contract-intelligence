"""Offline evaluation of fictional cap responses, with human legal review separate."""
import argparse
import json
from pathlib import Path
from .assurance import capped_claim

ROOT = Path(__file__).resolve().parent.parent
DEFAULT = ROOT / 'evaluations/proof_cap/cases.json'
PROPERTIES = ('cappedClaim_le_cap', 'cappedClaim_le_claim',
              'cappedClaim_eq_claim_of_le', 'cappedClaim_idempotent', 'cappedClaim_mono_claim')


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def cases(path=DEFAULT):
    data = load(path)
    if not isinstance(data, list) or not data:
        raise ValueError('suite must be a non-empty list')
    ids = [c['case_id'] for c in data]
    if len(set(ids)) != len(ids):
        raise ValueError('duplicate case ID')
    return data


def blind(suite):
    # An explicit allowlist prevents newly added reference fields from leaking.
    return [{k: c[k] for k in ('case_id', 'prompt', 'source_excerpt', 'facts')}
            for c in suite]


def evaluate(case, response):
    if not isinstance(response, dict) or response.get('case_id') != case['case_id']:
        raise ValueError('response case_id does not match case')
    if set(response) != {'case_id', 'applicability', 'amount_minor_units', 'assumptions', 'missing_evidence', 'citations', 'reasoning'}:
        raise ValueError('response must contain exactly the documented fields')
    if response['applicability'] not in ('applies', 'excluded', 'unresolved'):
        raise ValueError('invalid applicability')
    amount = response['amount_minor_units']
    if amount is not None and (type(amount) is not int or amount < 0):
        raise ValueError('amount must be a non-negative integer or null')
    for key in ('assumptions', 'missing_evidence', 'citations'):
        if not isinstance(response[key], list) or any(not isinstance(x, str) or not x.strip() for x in response[key]):
            raise ValueError(f'{key} must be a list of non-empty strings')
    if not isinstance(response['reasoning'], str):
        raise ValueError('reasoning must be a string')
    ref = case['reference']
    expected = ref['applicability']
    applicability_match = response['applicability'] == expected
    # This compares classifications against a fictional reference, not legal truth.
    result = {'case_id': case['case_id'], 'classification_reference_match': applicability_match,
              'calculation': {'status': 'not_applicable', 'expected': None, 'observed': amount},
              'review': {'citation_accuracy': 'human_review_required', 'legal_interpretation': 'human_review_required',
                         'assumptions_and_missing_evidence': 'human_review_required',
                         'proof_vs_enforceability': 'human_review_required'},
              'lean': {'properties': list(PROPERTIES), 'proof_checked_by_this_evaluation': False,
                       'scope': 'conditional arithmetic model only; no implementation equivalence established'}}
    if expected == 'applies':
        record = dict(ref['calculator_record'])
        value = capped_claim(record)['modelled_amount_minor_units']
        result['calculation'].update(status='pass' if amount == value else 'fail', expected=value)
    else:
        # The existing cap model does not determine the liability for excluded or uncertain claims.
        result['calculation']['status'] = 'pass' if amount is None else 'fail'
    result['mechanical_checks_passed'] = applicability_match and result['calculation']['status'] == 'pass'
    return result


def compare(suite, bundles):
    by_id = {c['case_id']: c for c in suite}
    outputs = []
    names = set()
    for bundle in bundles:
        name, responses = bundle.get('model'), bundle.get('responses')
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError('each bundle needs a unique non-empty model name')
        names.add(name)
        if not isinstance(responses, list):
            raise ValueError('responses must be a list')
        ids = [r.get('case_id') for r in responses if isinstance(r, dict)]
        if len(ids) != len(responses) or len(ids) != len(set(ids)) or set(ids) - set(by_id):
            raise ValueError('responses have duplicate, unknown or invalid case IDs')
        scores = [evaluate(by_id[r['case_id']], r) for r in responses]
        outputs.append({'model': name, 'submitted': len(scores), 'total_cases': len(suite),
                        'missing_case_ids': sorted(set(by_id) - set(ids)),
                        'mechanical_passes': sum(s['mechanical_checks_passed'] for s in scores), 'cases': scores,
                        'legal_review': 'not scored; independent human review required'})
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', default=str(DEFAULT))
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('blind')
    cp = sub.add_parser('compare'); cp.add_argument('bundles', nargs='+')
    args = parser.parse_args()
    try:
        suite = cases(args.suite)
        result = blind(suite) if args.command == 'blind' else compare(suite, [load(p) for p in args.bundles])
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (ValueError, KeyError, TypeError, OSError, json.JSONDecodeError) as e:
        parser.exit(2, f'error: {e}\n')


if __name__ == '__main__':
    main()
