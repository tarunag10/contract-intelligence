"""Check references across a user-supplied evidence and decision record."""
import re


def _string(item, key):
    if not isinstance(item,dict) or not isinstance(item.get(key),str) or not item[key].strip():
        raise ValueError(f'{key} must be a non-empty string')
    return item[key]


def check_trace(record):
    _string(record,'matter_id')
    docs=record.get('documents'); issues=record.get('issues'); changes=record.get('changes'); decisions=record.get('decisions')
    if not isinstance(docs,list) or not docs: raise ValueError('documents must be a non-empty list')
    if not all(isinstance(v,list) for v in (issues,changes,decisions)): raise ValueError('issues, changes and decisions must be lists')
    blockers=[]; sources={}; issue_ids=set(); change_ids=set(); decision_ids=set()
    for doc in docs:
        key=_string(doc,'id');_string(doc,'version'); digest=_string(doc,'sha256');coverage=_string(doc,'coverage')
        if key in sources: raise ValueError('duplicate document id')
        if not re.fullmatch(r'[0-9a-f]{64}',digest): raise ValueError('invalid source SHA-256')
        if type(doc.get('page_count')) is not int or doc['page_count'] < 1: raise ValueError('invalid page count')
        if coverage not in ('outstanding','partial','reviewed'): raise ValueError('invalid coverage')
        if coverage!='reviewed': blockers.append('source coverage outstanding: '+key)
        else:
            _string(doc,'reviewer');_string(doc,'review_evidence')
        sources[key]=doc
    for issue in issues:
        key=_string(issue,'id');source=_string(issue,'document_id');status=_string(issue,'status')
        if key in issue_ids: raise ValueError('duplicate issue id')
        issue_ids.add(key)
        if source not in sources: raise ValueError('issue references unknown document')
        page=issue.get('page')
        if type(page) is not int or page < 1 or page > sources[source]['page_count']: raise ValueError('invalid issue page')
        if status not in ('open','resolved','not_applicable'): raise ValueError('invalid issue status')
        if status=='open': blockers.append('issue open: '+key)
    for change in changes:
        key=_string(change,'id'); linked=_string(change,'issue_id');_string(change,'draft_version');_string(change,'locator')
        if key in change_ids: raise ValueError('duplicate change id')
        change_ids.add(key)
        if linked not in issue_ids: raise ValueError('change references unknown issue')
    decided_issues=set()
    for decision in decisions:
        key=_string(decision,'id');linked=_string(decision,'issue_id');_string(decision,'owner');state=_string(decision,'status')
        if key in decision_ids: raise ValueError('duplicate decision id')
        decision_ids.add(key)
        if linked not in issue_ids: raise ValueError('decision references unknown issue')
        if state not in ('pending','approved','rejected'): raise ValueError('invalid decision status')
        if state=='pending': blockers.append('decision pending: '+key)
        else:
            _string(decision,'evidence_reference'); decided_issues.add(linked)
    for issue in issues:
        if issue['status']=='resolved' and issue['id'] not in decided_issues:
            blockers.append('resolved issue has no recorded decision: '+issue['id'])
    return {'result':'blocked' if blockers else 'no structural blockers found','blockers':blockers,
            'limitation':'User-supplied fields are not verified; no legal approval, source authenticity or completeness is established.'}
