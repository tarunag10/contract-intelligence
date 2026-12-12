"""Deterministic structural checks for explicitly modelled, reviewed assumptions."""
import re


def _required(obj, fields):
    if not isinstance(obj, dict): raise ValueError('input must be a JSON object')
    for field in fields:
        if not isinstance(obj.get(field), str) or not obj[field].strip():
            raise ValueError(f'{field} must be a non-empty string')


def capped_claim(record):
    _required(record, ('document_id', 'document_version', 'clause_locator', 'source_excerpt', 'currency', 'interpretation', 'reviewer'))
    if not re.fullmatch(r'[A-Z]{3}', record['currency']): raise ValueError('currency must be a three-letter uppercase code')
    for key in ('claim_minor_units', 'cap_minor_units'):
        if type(record.get(key)) is not int or record[key] < 0: raise ValueError(f'{key} must be a non-negative integer')
    if record.get('cap_applicable') is not True: raise ValueError('explicit cap applicability is required; model unresolved')
    return {'modelled_amount_minor_units': min(record['claim_minor_units'], record['cap_minor_units']),
            'currency': record['currency'], 'document_id': record['document_id'], 'document_version': record['document_version'],
            'clause_locator': record['clause_locator'],
            'limitation': 'Arithmetic only; source, interpretation, applicability and legal outcome are not verified.'}


def check_handoff(record):
    _required(record, ('matter_id', 'originator', 'recipient', 'scope', 'review_mode'))
    if record['review_mode'] not in ('sequential', 'independent'):
        raise ValueError('review_mode must be sequential or independent')
    if record['review_mode'] == 'independent':
        _required(record, ('independent_reviewer', 'independent_review_evidence'))
        if record['independent_reviewer'] in (record['originator'], record['recipient']):
            raise ValueError('independent reviewer must be distinct from originator and recipient')
    sources = record.get('sources')
    if not isinstance(sources, list) or not sources: raise ValueError('at least one source record is required')
    ids = set()
    for source in sources:
        _required(source, ('id', 'version', 'locator', 'status'))
        if source['id'] in ids: raise ValueError('duplicate source id')
        ids.add(source['id'])
        if source['status'] not in ('NOT PROVIDED', 'UNREADABLE', 'ASSERTED', 'DOCUMENTED', 'CONFLICTING', 'CORROBORATED'):
            raise ValueError('invalid source status')
    findings = record.get('findings')
    if not isinstance(findings, list): raise ValueError('findings must be a list')
    seen = set()
    for finding in findings:
        _required(finding, ('id', 'source_id', 'summary', 'uncertainty', 'next_action'))
        if finding['id'] in seen: raise ValueError('duplicate finding id')
        seen.add(finding['id'])
        if finding['source_id'] not in ids: raise ValueError('finding references an unknown source')
    return {'result': 'structurally valid', 'limitation': 'Neither the evidence nor any independent review is verified.'}


TRANSITIONS = {'draft': 'agreed_subject_to_approval', 'agreed_subject_to_approval': 'approved_final',
               'approved_final': 'authorised_for_signature', 'authorised_for_signature': 'signed',
               'signed': 'human_execution_reviewed', 'human_execution_reviewed': 'effective'}


def check_transition(record):
    _required(record, ('current_state', 'proposed_state', 'evidence', 'decision_owner'))
    if TRANSITIONS.get(record['current_state']) != record['proposed_state']:
        raise ValueError('transition is not an allowed next step')
    return {'result': 'structurally allowed', 'limitation': 'Simulation only; evidence and decision authority have not been verified.'}
