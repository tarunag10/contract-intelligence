"""Validate recorded decisions about proposed changes without asserting authority."""
import re


def _text(item, field):
    value = item.get(field) if isinstance(item, dict) else None
    if not isinstance(value, str) or not value.strip(): raise ValueError(field + ' is required')
    return value


def check_decision_history(record):
    _text(record, 'matter_id')
    changes=record.get('changes'); decisions=record.get('decisions')
    if not isinstance(changes,list) or not isinstance(decisions,list): raise ValueError('changes and decisions must be lists')
    indexed={}; blockers=[]
    for change in changes:
        key=_text(change,'id')
        if key in indexed: raise ValueError('duplicate change ID')
        for field in ('issue_id','document_id','source_version','target_version','source_locator','scope'):
            _text(change,field)
        digest=_text(change,'source_sha256')
        if not re.fullmatch(r'[0-9a-f]{64}',digest): raise ValueError('invalid source SHA-256')
        if type(change.get('incorporated')) is not bool: raise ValueError('incorporated must be boolean')
        indexed[key]=change
    seen={}; superseded=set()
    for decision in decisions:
        key=_text(decision,'id'); change_id=_text(decision,'change_id')
        if key in seen: raise ValueError('duplicate decision ID')
        if change_id not in indexed: raise ValueError('unknown change ID')
        for field in ('owner','scope','source_version','source_sha256','target_version','disposition'):
            _text(decision,field)
        disposition=decision['disposition']
        if disposition not in ('pending','approve_wording','reject','withdraw','accept_risk'):
            raise ValueError('invalid disposition')
        if disposition != 'pending':
            _text(decision,'evidence_reference')
            if disposition in ('reject','withdraw','accept_risk'): _text(decision,'rationale')
        predecessor=decision.get('supersedes')
        if predecessor is not None:
            if predecessor not in seen or seen[predecessor]['change_id'] != change_id or predecessor in superseded:
                raise ValueError('invalid superseded decision')
            superseded.add(predecessor)
        seen[key]=decision
    active={key:[] for key in indexed}
    for key, decision in seen.items():
        if key not in superseded: active[decision['change_id']].append(decision)
    for key, change in indexed.items():
        choices=active[key]
        if len(choices) != 1:
            blockers.append(('no active decision: ' if not choices else 'conflicting active decisions: ')+key); continue
        decision=choices[0]
        if decision['source_version'] != change['source_version'] or decision['source_sha256'] != change['source_sha256'] or decision['target_version'] != change['target_version'] or decision['scope'] != change['scope']:
            blockers.append('decision source or scope changed: '+key)
        if decision['disposition'] == 'pending': blockers.append('decision pending: '+key)
        if change['incorporated'] and decision['disposition'] != 'approve_wording': blockers.append('incorporated wording lacks approval: '+key)
        if decision['disposition'] == 'approve_wording' and not change['incorporated']: blockers.append('approved wording not recorded as incorporated: '+key)
    return {'result':'blocked' if blockers else 'no structural blockers found','blockers':blockers,
            'limitation':'Recorded decisions and authority are not authenticated; actual draft content is not inspected.'}
