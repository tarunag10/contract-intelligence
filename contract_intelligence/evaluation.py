"""Validate fictional cases and summarise human-supplied judgments, not model accuracy."""


def required(obj, fields):
    if not isinstance(obj, dict): raise ValueError('expected object')
    for key in fields:
        if not isinstance(obj.get(key), str) or not obj[key].strip():
            raise ValueError(f'{key} must be a non-empty string')


def validate_suite(suite):
    required(suite, ('suite_id','version'))
    cases = suite.get('cases')
    if not isinstance(cases,list) or not cases: raise ValueError('cases must be a non-empty list')
    case_ids = set()
    for case in cases:
        required(case, ('case_id','contract_type','role','task','jurisdiction','scope'))
        if case['case_id'] in case_ids: raise ValueError('duplicate case_id')
        case_ids.add(case['case_id'])
        sources = case.get('source_excerpts')
        if not isinstance(sources,dict) or not sources or any(not isinstance(k,str) or not k.strip() or not isinstance(v,str) or not v.strip() for k,v in sources.items()):
            raise ValueError('source_excerpts must map non-empty locators to text')
        criteria = case.get('criteria')
        if not isinstance(criteria,list) or not criteria: raise ValueError('criteria must be non-empty')
        criterion_ids = set()
        for item in criteria:
            required(item, ('id','expectation'))
            if item['id'] in criterion_ids: raise ValueError('duplicate criterion id')
            criterion_ids.add(item['id'])
            if type(item.get('critical')) is not bool: raise ValueError('critical must be boolean')
            loc = item.get('locator')
            if loc is not None and (not isinstance(loc,str) or loc not in sources): raise ValueError('criterion locator must refer to a source')
    return {'suite_id':suite['suite_id'],'version':suite['version'],'case_count':len(cases),
            'limitation':'Structural validation only; cases and expected answers are not legally verified.'}


def summarise_review(suite, review):
    validate_suite(suite)
    required(review, ('suite_id','suite_version','case_id','reviewer','response_author','host','model','response_reference'))
    if review['suite_id'] != suite['suite_id'] or review['suite_version'] != suite['version']:
        raise ValueError('suite identity or version does not match')
    cases = [c for c in suite['cases'] if c['case_id'] == review['case_id']]
    if len(cases) != 1: raise ValueError('case_id not found in suite')
    case = cases[0]; criteria = {c['id']:c for c in case['criteria']}; entries = review.get('judgments')
    if not isinstance(entries,list): raise ValueError('judgments must be a list')
    scores = {}; critical = []
    for entry in entries:
        required(entry, ('criterion_id','evidence'))
        key = entry['criterion_id']
        if key not in criteria: raise ValueError('unknown criterion_id')
        if key in scores: raise ValueError('duplicate judgment')
        score = entry.get('score')
        if type(score) is not int or score not in (0,1,2): raise ValueError('score must be 0, 1 or 2')
        scores[key] = score
        if criteria[key]['critical'] and score < 2: critical.append(key)
    missing = sorted(set(criteria) - set(scores))
    return {'case_id':case['case_id'],'status':'incomplete' if missing else 'recorded',
            'score':sum(scores.values()) if not missing else None,'maximum':2*len(criteria),
            'missing_criteria':missing,'critical_concerns':sorted(critical),
            'review_relation':'self-assessment' if review['reviewer'].strip().casefold()==review['response_author'].strip().casefold() else 'declared different reviewers; independence unverified',
            'limitation':'Human-entered judgments only; no legal accuracy, reviewer identity or model performance is independently verified.'}


def blind_case(suite, case_id):
    validate_suite(suite)
    if not isinstance(case_id,str) or not case_id.strip(): raise ValueError('case_id is required')
    matches = [case for case in suite['cases'] if case['case_id'] == case_id]
    if len(matches) != 1: raise ValueError('case_id not found in suite')
    case = matches[0]
    return {key:case[key] for key in ('case_id','contract_type','role','task','jurisdiction','scope','source_excerpts')}


def adapt_legacy_cases(cases, criticality):
    """Map legacy cases only with caller-provided criticality decisions."""
    if not isinstance(cases,list) or not cases or not isinstance(criticality,dict):
        raise ValueError('legacy cases and criticality mapping are required')
    converted=[]; required_keys=set()
    for case in cases:
        required(case,('case_id','side','jurisdiction','scope'))
        family=case['case_id'].split('-')[0]
        if family not in ('NDA','MSA','DPA'): raise ValueError('unknown legacy contract type')
        clauses=case.get('clauses'); issues=case.get('expected_issues'); missing=case.get('missing')
        if not isinstance(clauses,dict) or not isinstance(issues,list) or not issues or not isinstance(missing,list) or not missing or any(not isinstance(x,str) or not x.strip() for x in missing):
            raise ValueError('legacy clauses, expected issues and missing documents are required')
        criteria=[]
        for issue in issues:
            required(issue,('id','clause','issue','affected'))
            if issue['affected'] != case['side']: raise ValueError('legacy issue affected party differs from role')
            key=case['case_id'] + '/' + issue['id']; required_keys.add(key)
            if type(criticality.get(key)) is not bool: raise ValueError('explicit boolean criticality required for '+key)
            criteria.append({'id':issue['id'],'locator':issue['clause'],'expectation':issue['issue'],'critical':criticality[key]})
        converted.append({'case_id':'LEGACY-'+case['case_id'],'contract_type':family,'role':case['side'],'task':'review',
                          'jurisdiction':case['jurisdiction'],'scope':case['scope'],'source_excerpts':clauses,
                          'criteria':criteria,'missing_documents':list(missing),'legacy_case_id':case['case_id']})
    if set(criticality) != required_keys: raise ValueError('criticality mapping contains unknown keys')
    suite={'suite_id':'legacy-adapted','version':'1.0','cases':converted}
    validate_suite(suite)
    return suite


def inventory_suites(suites):
    """Check case identities and exact excerpt overlap across supplied suites."""
    import hashlib
    if not isinstance(suites,list) or not suites: raise ValueError('suites must be a non-empty list')
    suite_ids=set();case_ids=set();seen_sources={};overlaps=[];total=0;critical=0;criteria=0
    for suite in suites:
        validate_suite(suite)
        if suite['suite_id'] in suite_ids: raise ValueError('duplicate suite ID')
        suite_ids.add(suite['suite_id'])
        for case in suite['cases']:
            case_id=case['case_id']
            if case_id in case_ids: raise ValueError('duplicate case ID across suites')
            case_ids.add(case_id);total+=1
            for criterion in case['criteria']:
                criteria+=1; critical+=int(criterion['critical'])
            for locator,text in case['source_excerpts'].items():
                fingerprint=hashlib.sha256(text.encode('utf-8')).hexdigest()
                if fingerprint in seen_sources:
                    first=seen_sources[fingerprint]
                    overlaps.append({'case_id':case_id,'locator':locator,'matches_case_id':first[0],'matches_locator':first[1]})
                else: seen_sources[fingerprint]=(case_id,locator)
    return {'suite_count':len(suite_ids),'case_count':total,'criteria_count':criteria,'critical_count':critical,'exact_excerpt_overlaps':overlaps,
            'limitation':'Exact excerpt overlaps only; paraphrases, shared origins, legal correctness and independence are not verified.'}


def make_blind_package(suite, case_id):
    """Create a case-only package with reproducible hashes and no criteria fields."""
    import hashlib
    import json
    case=blind_case(suite,case_id)
    def digest(value):
        encoded=json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8')
        return hashlib.sha256(encoded).hexdigest()
    return {'suite_id':suite['suite_id'],'suite_version':suite['version'],'suite_sha256':digest(suite),
            'case_sha256':digest(case),'case':case,
            'limitation':'Blind export does not isolate the model from other files, tools or prior context.'}


def capture_response(package, response, metadata):
    """Record supplied run metadata and response digest without claiming a live run."""
    import hashlib
    import json
    import re
    required(package,('suite_id','suite_version','suite_sha256','case_sha256'))
    required(metadata,('run_id','host','model','commit','prompt_sha256','recorded_at','status'))
    if metadata['status'] not in ('completed','failed','interrupted'): raise ValueError('invalid run status')
    if not re.fullmatch(r'[0-9a-f]{64}',metadata['prompt_sha256']): raise ValueError('invalid prompt SHA-256')
    case=package.get('case')
    required(case,('case_id',))
    encoded=json.dumps(case,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8')
    if hashlib.sha256(encoded).hexdigest() != package['case_sha256']: raise ValueError('blind case hash mismatch')
    if not isinstance(response,bytes) or len(response)>5*1024*1024: raise ValueError('response must be at most 5 MiB')
    if metadata['status']=='completed' and not response: raise ValueError('completed run requires a response')
    return {'suite_id':package['suite_id'],'suite_version':package['suite_version'],'case_id':case['case_id'],
            'suite_sha256':package['suite_sha256'],'case_sha256':package['case_sha256'],
            'response_sha256':hashlib.sha256(response).hexdigest(),'metadata':dict(metadata),
            'limitation':'Caller-supplied metadata and response; no live model execution or isolation is verified.'}


def verify_capture(suite, package, record, response):
    """Recheck supplied suite, blind case and response against a captured record."""
    if not isinstance(record,dict) or not isinstance(package,dict): raise ValueError('package and record must be objects')
    case=package.get('case')
    required(case,('case_id',))
    expected=make_blind_package(suite,case['case_id'])
    for key in ('suite_id','suite_version','suite_sha256','case_sha256','case'):
        if package.get(key) != expected[key]: raise ValueError('blind package does not match suite')
    actual=capture_response(package,response,record.get('metadata'))
    for key in ('suite_id','suite_version','case_id','suite_sha256','case_sha256','response_sha256'):
        if record.get(key) != actual[key]: raise ValueError('capture does not match supplied data')
    return {'result':'matched','status':actual['metadata']['status'],
            'limitation':'Hash consistency only; the run, model, author and evaluation remain unverified.'}


def summarise_run(suite, planned_case_ids, reviews):
    """Summarise supplied reviews while retaining missing-case denominators."""
    validate_suite(suite)
    if not isinstance(planned_case_ids,list) or not planned_case_ids or any(not isinstance(x,str) or not x.strip() for x in planned_case_ids):
        raise ValueError('planned case IDs must be a non-empty list')
    if len(set(planned_case_ids)) != len(planned_case_ids): raise ValueError('duplicate planned case ID')
    cases={case['case_id']:case for case in suite['cases']}
    if set(planned_case_ids) - set(cases): raise ValueError('unknown planned case ID')
    if not isinstance(reviews,list): raise ValueError('reviews must be a list')
    summaries={}
    for review in reviews:
        result=summarise_review(suite,review);key=result['case_id']
        if key not in planned_case_ids: raise ValueError('review is not in planned cases')
        if key in summaries: raise ValueError('duplicate case review')
        summaries[key]=result
    missing=[key for key in planned_case_ids if key not in summaries]
    incomplete=[key for key in planned_case_ids if key in summaries and summaries[key]['status']!='recorded']
    completed=[key for key in planned_case_ids if key in summaries and summaries[key]['status']=='recorded']
    critical=[{'case_id':key,'criterion_id':criterion} for key in planned_case_ids if key in summaries for criterion in summaries[key]['critical_concerns']]
    missing_critical=[{'case_id':key,'criterion_id':criterion['id']} for key in planned_case_ids for criterion in cases[key]['criteria'] if criterion['critical'] and (key not in summaries or criterion['id'] in summaries[key]['missing_criteria'])]
    mean=None if missing or incomplete else sum(summaries[key]['score']/summaries[key]['maximum'] for key in completed)/len(completed)
    groups={}
    for key in planned_case_ids:
        case=cases[key]
        for dimension in ('contract_type','role'):
            group=groups.setdefault(dimension,{}).setdefault(case[dimension],{'planned':0,'completed':0,'macro_score':None})
            group['planned']+=1
            if key in completed: group['completed']+=1
    for dimension, values in groups.items():
        for label, group in values.items():
            selected=[key for key in planned_case_ids if cases[key][dimension]==label]
            if group['completed']==group['planned']:
                group['macro_score']=sum(summaries[key]['score']/summaries[key]['maximum'] for key in selected)/len(selected)
    return {'planned_count':len(planned_case_ids),'completed_count':len(completed),'missing_cases':missing,'incomplete_cases':incomplete,'groups':groups,
            'critical_concerns':critical,'ungraded_critical':missing_critical,'macro_score':mean,
            'limitation':'Aggregates caller-supplied judgments only; no reviewer independence or model performance is verified.'}


def score_issue_findings(record):
    """Score explicit adjudicated issue matches, retaining incomplete judgments."""
    required(record,('case_id','reviewer','response_reference'))
    expected=record.get('expected_issues'); findings=record.get('findings')
    if not isinstance(expected,list) or not isinstance(findings,list): raise ValueError('expected_issues and findings must be lists')
    issues={}
    for issue in expected:
        required(issue,('id','evidence'))
        if issue['id'] in issues: raise ValueError('duplicate expected issue ID')
        if type(issue.get('critical')) is not bool: raise ValueError('critical must be boolean')
        issues[issue['id']]=issue
    seen=set(); matched=set(); duplicates=[];false_positives=[];ungraded=[]
    for finding in findings:
        required(finding,('id','evidence','judgment'))
        key=finding['id']
        if key in seen: raise ValueError('duplicate finding ID')
        seen.add(key); judgment=finding['judgment']; issue_id=finding.get('issue_id')
        if judgment == 'matched':
            if not isinstance(issue_id,str) or issue_id not in issues: raise ValueError('matched finding references unknown issue')
            if issue_id in matched: duplicates.append(key)
            else: matched.add(issue_id)
        elif judgment == 'false_positive':
            if issue_id is not None: raise ValueError('false positive cannot reference an expected issue')
            false_positives.append(key)
        elif judgment == 'ungraded':
            if issue_id is not None: raise ValueError('ungraded finding cannot reference an expected issue')
            ungraded.append(key)
        else: raise ValueError('invalid finding judgment')
    missed=sorted(set(issues)-matched)
    complete=not ungraded and record.get('review_complete') is True
    tp=len(matched); fp=len(false_positives); fn=len(missed)
    return {'status':'recorded' if complete else 'incomplete','true_positives':tp,'false_positives':fp,'false_negatives':fn if complete else None,
            'duplicate_findings':duplicates,'ungraded_findings':ungraded,'missed_issue_ids':missed if complete else None,
            'critical_misses':sorted(key for key in missed if issues[key]['critical']) if complete else None,
            'precision':tp/(tp+fp) if complete and tp+fp else None,'recall':tp/(tp+fn) if complete and tp+fn else None,
            'limitation':'Scores reflect supplied adjudications, not independently verified findings, legal accuracy or reviewer identity.'}


def score_citations(record):
    """Summarise explicitly assessed citations without verifying the assessments."""
    required(record,('case_id','reviewer','response_reference'))
    citations=record.get('citations')
    if not isinstance(citations,list): raise ValueError('citations must be a list')
    seen=set();counts={'supported':0,'unsupported':0,'ungraded':0}
    for citation in citations:
        required(citation,('id','response_locator','judgment'))
        if citation['id'] in seen: raise ValueError('duplicate citation ID')
        seen.add(citation['id']); judgment=citation['judgment']
        if judgment not in counts: raise ValueError('invalid citation judgment')
        counts[judgment]+=1
        if judgment != 'ungraded': required(citation,('assessment_evidence',))
    complete=record.get('review_complete') is True and not counts['ungraded']
    checked=counts['supported']+counts['unsupported']
    return {'status':'recorded' if complete else 'incomplete','counts':counts,'checked_count':checked,
            'supported_rate':counts['supported']/checked if complete and checked else None,
            'limitation':'Caller-supplied citation assessments are not independently verified.'}


def compare_reviewers(suite, first, second):
    """Compare two submitted rubric reviews without deciding their disagreement."""
    a=summarise_review(suite,first); b=summarise_review(suite,second)
    for field in ('suite_id','suite_version','case_id','response_reference'):
        if first[field] != second[field]: raise ValueError('reviews do not refer to the same '+field)
    if first['reviewer'].strip().casefold() == second['reviewer'].strip().casefold():
        raise ValueError('reviewers must be distinct')
    left={x['criterion_id']:x['score'] for x in first['judgments']}
    right={x['criterion_id']:x['score'] for x in second['judgments']}
    shared=sorted(set(left)&set(right));disagreements=[key for key in shared if left[key] != right[key]]
    return {'case_id':a['case_id'],'first_status':a['status'],'second_status':b['status'],
            'shared_count':len(shared),'agreement_count':len(shared)-len(disagreements),'disagreements':disagreements,
            'first_missing':a['missing_criteria'],'second_missing':b['missing_criteria'],
            'adjudication_required':bool(disagreements or a['missing_criteria'] or b['missing_criteria']),
            'limitation':'Different reviewer names do not establish independent review or legal accuracy.'}
