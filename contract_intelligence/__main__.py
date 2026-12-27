import argparse
import difflib
import html
import json
import re
import sys
from pathlib import Path

from .package_validation import package_version


def validate(record):
    errors = []
    if not isinstance(record, dict):
        return ['record must be an object']
    def required(obj, key, context):
        if not isinstance(obj.get(key), str) or not obj[key].strip():
            errors.append(f'{context}{key} must be a non-empty string')
    for key in ('matter_id', 'scope', 'jurisdiction', 'reviewer'):
        required(record, key, '')
    documents = record.get('documents')
    ids = set()
    if not isinstance(documents, list) or not documents:
        errors.append('documents must be a non-empty list')
    else:
        for i, doc in enumerate(documents):
            if not isinstance(doc, dict):
                errors.append(f'documents[{i}] must be an object'); continue
            for key in ('id', 'version', 'coverage'):
                required(doc, key, f'documents[{i}].')
            doc_id = doc.get('id')
            if isinstance(doc_id, str) and doc_id.strip():
                if doc_id in ids: errors.append(f'duplicate document id: {doc_id}')
                ids.add(doc_id)
            if doc.get('coverage') not in ('complete', 'partial', 'unreadable', 'not_provided'):
                errors.append(f'documents[{i}].coverage has invalid status')
    issues = record.get('issues')
    if not isinstance(issues, list):
        errors.append('issues must be a list')
    else:
        seen = set()
        for i, issue in enumerate(issues):
            if not isinstance(issue, dict):
                errors.append(f'issues[{i}] must be an object'); continue
            for key in ('id', 'document_id', 'locator', 'summary', 'risk', 'rationale', 'exposed_party', 'status'):
                required(issue, key, f'issues[{i}].')
            issue_id = issue.get('id')
            if isinstance(issue_id, str) and issue_id.strip():
                if issue_id in seen: errors.append(f'duplicate issue id: {issue_id}')
                seen.add(issue_id)
            if not isinstance(issue.get('document_id'), str) or issue['document_id'] not in ids:
                errors.append(f'issues[{i}].document_id is not in documents')
            if issue.get('risk') not in ('Low', 'Moderate', 'High'):
                errors.append(f'issues[{i}].risk has invalid value')
            if issue.get('status') not in ('open', 'proposed', 'agreed_in_principle', 'incorporated', 'verified', 'closed'):
                errors.append(f'issues[{i}].status has invalid value')
    return errors


def make_redline(old, new):
    left, right = re.findall(r'\s+|\S+', old), re.findall(r'\s+|\S+', new)
    parts = []
    for op, i, j, k, l in difflib.SequenceMatcher(None, left, right, autojunk=False).get_opcodes():
        if op == 'equal': parts.append(html.escape(''.join(left[i:j])))
        if op in ('delete', 'replace'): parts.append('<del>' + html.escape(''.join(left[i:j])) + '</del>')
        if op in ('insert', 'replace'): parts.append('<ins>' + html.escape(''.join(right[k:l])) + '</ins>')
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><title>Plain-text comparison</title>'
            '<style>body{font:16px system-ui;max-width:70em;margin:2em auto;padding:0 1em}'
            'pre{white-space:pre-wrap;overflow-wrap:anywhere}del{background:#ffd9d9}ins{background:#d6f5d8}</style>'
            '<h1>Plain-text comparison</h1><p>Mechanical comparison; deletions struck through and additions underlined. '
            'Not a Word tracked-changes document or legal review. Check against both original documents.</p><pre>'
            + ''.join(parts) + '</pre></html>\n')


def main():
    parser = argparse.ArgumentParser(description='Offline contract record checks and text comparison')
    parser.add_argument('--version', action='version', version=f'contract-intel {package_version()}')
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('trace-to-matter', 'matter-to-trace'):
        adapter = sub.add_parser(name, help='convert a private trace and matter record')
        adapter.add_argument('source', type=Path); adapter.add_argument('output', type=Path)
        if name == 'trace-to-matter': adapter.add_argument('--owner', required=True)
    text_check = sub.add_parser('check-text-changes', help='check recorded changes against UTF-8 snapshots')
    text_check.add_argument('history', type=Path); text_check.add_argument('source', type=Path); text_check.add_argument('target', type=Path)
    linked = sub.add_parser('check-matter-decisions', help='check decisions against a matter inventory')
    linked.add_argument('matter', type=Path); linked.add_argument('history', type=Path)
    decisions = sub.add_parser('check-decisions', help='check recorded change decision history')
    decisions.add_argument('record', type=Path)
    matter = sub.add_parser('check-matter', help='check a versioned matter inventory')
    matter.add_argument('record', type=Path)
    v = sub.add_parser('validate'); v.add_argument('record', type=Path)
    d = sub.add_parser('redline'); d.add_argument('baseline', type=Path); d.add_argument('revised', type=Path); d.add_argument('output', type=Path)
    word = sub.add_parser('word-redline', help='tracked changes for supported simple DOCX files')
    word.add_argument('baseline', type=Path); word.add_argument('revised', type=Path); word.add_argument('output', type=Path)
    preflight = sub.add_parser('preflight-word', help='check DOCX support without writing an output')
    preflight.add_argument('baseline', type=Path); preflight.add_argument('revised', type=Path)
    pdf = sub.add_parser('extract-pdf', help='extract an unverified PDF text layer to private JSON')
    pdf.add_argument('source', type=Path); pdf.add_argument('output', type=Path); pdf.add_argument('--document-id', required=True)
    inventory = sub.add_parser('inventory-evals', help='validate and inventory evaluation suites')
    inventory.add_argument('suites', type=Path, nargs='+')
    deterministic = sub.add_parser('deterministic-eval', help='run the offline golden cases for the deterministic core')
    deterministic.add_argument('cases', type=Path, nargs='?')
    legacy = sub.add_parser('adapt-legacy-evals', help='map legacy cases with explicit criticality')
    legacy.add_argument('cases', type=Path); legacy.add_argument('criticality', type=Path); legacy.add_argument('output', type=Path)
    capture = sub.add_parser('capture-eval-response', help='record response hash and run metadata')
    capture.add_argument('package', type=Path); capture.add_argument('response', type=Path); capture.add_argument('metadata', type=Path); capture.add_argument('output', type=Path)
    replay = sub.add_parser('verify-eval-capture', help='verify recorded evaluation hashes')
    replay.add_argument('suite', type=Path); replay.add_argument('package', type=Path); replay.add_argument('record', type=Path); replay.add_argument('response', type=Path)
    export = sub.add_parser('export-blind-case', help='write one blind evaluation case')
    export.add_argument('suite', type=Path); export.add_argument('case_id'); export.add_argument('output', type=Path)
    blind = sub.add_parser('eval-case', help='show fictional case without reference criteria')
    blind.add_argument('suite', type=Path); blind.add_argument('case_id')
    citations = sub.add_parser('score-citations', help='summarise assessed citations')
    citations.add_argument('record', type=Path)
    reviewers = sub.add_parser('compare-eval-reviewers', help='compare two rubric reviews')
    reviewers.add_argument('suite', type=Path); reviewers.add_argument('first', type=Path); reviewers.add_argument('second', type=Path)
    issue_score = sub.add_parser('score-issue-findings', help='score adjudicated issue findings')
    issue_score.add_argument('record', type=Path)
    run_summary = sub.add_parser('summarise-eval-run', help='summarise a planned set of reviewed cases')
    run_summary.add_argument('suite', type=Path); run_summary.add_argument('run', type=Path)
    ev = sub.add_parser('check-eval', help='validate suite and summarise a human-reviewed case')
    ev.add_argument('suite', type=Path); ev.add_argument('review', type=Path)
    ocr = sub.add_parser('ocr-pdf', help='explicit local OCR to private JSON')
    ocr.add_argument('source', type=Path); ocr.add_argument('output', type=Path); ocr.add_argument('--document-id', required=True)
    ocr.add_argument('--scratch-dir', type=Path, required=True); ocr.add_argument('--page-start', type=int, required=True); ocr.add_argument('--page-end', type=int, required=True); ocr.add_argument('--language', default='eng')
    pack = sub.add_parser('inspect-pack', help='inventory a private PDF pack from a manifest')
    pack.add_argument('manifest', type=Path); pack.add_argument('--source-root', type=Path, required=True); pack.add_argument('--output', type=Path, required=True)
    revalidate = sub.add_parser('revalidate-pack', help='compare files with prior inventory metadata')
    revalidate.add_argument('manifest', type=Path); revalidate.add_argument('prior', type=Path); revalidate.add_argument('--source-root', type=Path, required=True)
    ocr_merge = sub.add_parser('reconcile-ocr', help='compare private OCR batches with a PDF extraction')
    ocr_merge.add_argument('extraction', type=Path); ocr_merge.add_argument('batches', type=Path); ocr_merge.add_argument('output', type=Path)
    reconcile = sub.add_parser('reconcile-pack', help='inventory and extract a private PDF pack')
    reconcile.add_argument('manifest', type=Path); reconcile.add_argument('--source-root', type=Path, required=True); reconcile.add_argument('--output', type=Path, required=True)
    evidence = sub.add_parser('check-extracted-evidence', help='compare issue quotations with supplied PDF extraction reports')
    evidence.add_argument('record', type=Path); evidence.add_argument('extractions', type=Path)
    trace = sub.add_parser('check-trace', help='validate a user-supplied source-to-decision record')
    trace.add_argument('record', type=Path)
    for name in ('cap', 'check-handoff', 'check-transition', 'check-intervals', 'check-qa', 'plan-agents'):
        item = sub.add_parser(name, help='structural model or workflow check, not legal verification')
        item.add_argument('record', type=Path)
    for name in ('inspect-pack', 'reconcile-pack', 'check-extracted-evidence', 'check-trace', 'check-eval', 'check-qa', 'extract-pdf', 'ocr-pdf'):
        sub.choices[name].add_argument('--strict', action='store_true', help='exit 1 when unresolved findings are reported')
    args = parser.parse_args()
    try:
        if args.command in ('trace-to-matter', 'matter-to-trace'):
            from .matter import matter_from_trace, trace_from_matter
            from .pdf_ingest import write_report
            record=json.loads(args.source.read_text(encoding='utf-8'))
            result=matter_from_trace(record,args.owner) if args.command == 'trace-to-matter' else trace_from_matter(record)
            write_report(result,args.source,args.output)
            print('Wrote private mapped record. Review recorded assumptions.')
            return 0
        if args.command == 'check-text-changes':
            from .decisions import check_text_changes
            history=json.loads(args.history.read_text(encoding='utf-8'))
            with args.source.open('rb') as stream: source=stream.read(5 * 1024 * 1024 + 1)
            with args.target.open('rb') as stream: target=stream.read(5 * 1024 * 1024 + 1)
            result=check_text_changes(history,source,target)
            print(json.dumps(result,indent=2))
            return int(result['history']['result'] == 'blocked' or any(c['flags'] for c in result['changes']))
        if args.command == 'check-matter-decisions':
            from .decisions import check_matter_decisions
            matter=json.loads(args.matter.read_text(encoding='utf-8'))
            history=json.loads(args.history.read_text(encoding='utf-8'))
            result=check_matter_decisions(matter,history)
            print(json.dumps(result,indent=2))
            return int(result['result'] == 'blocked')
        if args.command == 'check-decisions':
            from .decisions import check_decision_history
            result=check_decision_history(json.loads(args.record.read_text(encoding='utf-8')))
            print(json.dumps(result,indent=2))
            return int(result['result'] == 'blocked')
        if args.command == 'check-matter':
            from .matter import validate_matter
            result=validate_matter(json.loads(args.record.read_text(encoding='utf-8')))
            print(json.dumps(result,indent=2))
            return int(bool(result['outstanding']))
        if args.command == 'revalidate-pack':
            from .reconcile import revalidate_pack
            manifest=json.loads(args.manifest.read_text(encoding='utf-8'))
            prior=json.loads(args.prior.read_text(encoding='utf-8'))
            result=revalidate_pack(manifest,args.source_root,prior)
            print(json.dumps(result,indent=2))
            return int(any(document['flags'] for document in result['documents']))
        if args.command == 'reconcile-ocr':
            from .reconcile import reconcile_ocr_batches
            from .pdf_ingest import write_report
            if args.output.resolve() in (args.extraction.resolve(), args.batches.resolve()): raise ValueError('output must differ from inputs')
            extraction=json.loads(args.extraction.read_text(encoding='utf-8'))
            batches=json.loads(args.batches.read_text(encoding='utf-8'))
            result=reconcile_ocr_batches(extraction,batches)
            write_report(result,args.extraction,args.output)
            print(f'Reconciled {len(result["pages"])} pages. All readings require review.')
            return 0
        if args.command == 'reconcile-pack':
            from .reconcile import reconcile_pack
            from .pdf_ingest import write_report
            manifest=json.loads(args.manifest.read_text(encoding='utf-8'))
            if args.output.resolve() == args.manifest.resolve() or args.output.exists(): raise ValueError('output must be a new file distinct from the manifest')
            report=reconcile_pack(manifest,args.source_root)
            if any(args.output.resolve() == (args.source_root / item['path']).resolve() for item in manifest['documents']): raise ValueError('output must differ from source files')
            write_report(report,args.manifest,args.output)
            flagged=sum(bool(d['flags']) or d['status'] != 'inventoried_unreviewed' for d in report['inventory']['documents'])
            flagged += sum(p['status'] != 'text_extracted_unverified' for e in report['extractions'] for p in e['pages'])
            print(f'Reconciled {len(report["inventory"]["documents"])} listed documents; {flagged} flags or pages require review.')
            return int(args.strict and bool(flagged))
        if args.command == 'inspect-pack':
            from .pack_inventory import inspect_pack
            from .pdf_ingest import write_report
            manifest=json.loads(args.manifest.read_text(encoding='utf-8'))
            if args.output.resolve() == args.manifest.resolve(): raise ValueError('output must differ from manifest')
            if args.output.exists(): raise FileExistsError('output already exists')
            report=inspect_pack(manifest,args.source_root)
            for item in manifest['documents']:
                if args.output.resolve() == (args.source_root / item['path']).resolve(): raise ValueError('output must differ from source files')
            write_report(report,args.manifest,args.output)
            outstanding=sum(x['status'] != 'inventoried_unreviewed' or bool(x['flags']) for x in report['documents'])
            print(f"Inventoried {len(report['documents'])} documents; {outstanding} have open flags. All coverage remains unreviewed.")
            return int(args.strict and bool(outstanding))
        if args.command == 'check-extracted-evidence':
            from .traceability import check_extracted_evidence
            record = json.loads(args.record.read_text(encoding='utf-8'))
            reports = json.loads(args.extractions.read_text(encoding='utf-8'))
            result = check_extracted_evidence(record, reports)
            print(json.dumps(result, indent=2))
            return int(result['trace']['result'] == 'blocked' or any(item['status'] != 'extraction_available_unverified' for item in result['documents']) or any(item['status'] != 'quote_matches_extracted_text' for item in result['issues']))
        if args.command == 'check-trace':
            from .traceability import check_trace
            result = check_trace(json.loads(args.record.read_text(encoding='utf-8')))
            print(json.dumps(result, indent=2))
            return int(args.strict and result['result'] == 'blocked')
        if args.command == 'inventory-evals':
            from .evaluation import inventory_suites
            suites=[json.loads(path.read_text(encoding='utf-8')) for path in args.suites]
            print(json.dumps(inventory_suites(suites),indent=2))
            return 0
        if args.command == 'deterministic-eval':
            from .deterministic_eval import main as deterministic_main
            return deterministic_main([str(args.cases)] if args.cases else [])
        if args.command == 'adapt-legacy-evals':
            from .evaluation import adapt_legacy_cases
            from .pdf_ingest import write_report
            if args.output.resolve() in (args.cases.resolve(), args.criticality.resolve()): raise ValueError('output must differ from inputs')
            cases=json.loads(args.cases.read_text(encoding='utf-8'))
            criticality=json.loads(args.criticality.read_text(encoding='utf-8'))
            write_report(adapt_legacy_cases(cases,criticality),args.cases,args.output)
            print('Wrote adapted evaluation suite; criticality and expected answers require independent review.')
            return 0
        if args.command == 'capture-eval-response':
            from .evaluation import capture_response
            from .pdf_ingest import write_report
            if args.output.resolve() in (args.package.resolve(),args.response.resolve(),args.metadata.resolve()): raise ValueError('output must differ from inputs')
            package=json.loads(args.package.read_text(encoding='utf-8')); metadata=json.loads(args.metadata.read_text(encoding='utf-8'))
            with args.response.open('rb') as stream: response=stream.read(5 * 1024 * 1024 + 1)
            write_report(capture_response(package,response,metadata),args.package,args.output)
            print('Wrote response capture. Supplied run metadata is unverified.')
            return 0
        if args.command == 'verify-eval-capture':
            from .evaluation import verify_capture
            suite=json.loads(args.suite.read_text(encoding='utf-8')); package=json.loads(args.package.read_text(encoding='utf-8')); record=json.loads(args.record.read_text(encoding='utf-8'))
            with args.response.open('rb') as stream: response=stream.read(5 * 1024 * 1024 + 1)
            print(json.dumps(verify_capture(suite,package,record,response),indent=2))
            return 0
        if args.command == 'export-blind-case':
            from .evaluation import make_blind_package
            from .pdf_ingest import write_report
            suite=json.loads(args.suite.read_text(encoding='utf-8'))
            write_report(make_blind_package(suite,args.case_id),args.suite,args.output)
            print('Wrote blind case; isolate the evaluation session from reference materials.')
            return 0
        if args.command == 'eval-case':
            from .evaluation import blind_case
            suite = json.loads(args.suite.read_text(encoding='utf-8'))
            print(json.dumps(blind_case(suite, args.case_id), indent=2))
            return 0
        if args.command == 'score-citations':
            from .evaluation import score_citations
            result=score_citations(json.loads(args.record.read_text(encoding='utf-8')))
            print(json.dumps(result,indent=2))
            return int(result['status'] != 'recorded' or bool(result['counts']['unsupported']))
        if args.command == 'compare-eval-reviewers':
            from .evaluation import compare_reviewers
            suite=json.loads(args.suite.read_text(encoding='utf-8')); first=json.loads(args.first.read_text(encoding='utf-8')); second=json.loads(args.second.read_text(encoding='utf-8'))
            result=compare_reviewers(suite,first,second)
            print(json.dumps(result,indent=2))
            return int(result['adjudication_required'])
        if args.command == 'score-issue-findings':
            from .evaluation import score_issue_findings
            result=score_issue_findings(json.loads(args.record.read_text(encoding='utf-8')))
            print(json.dumps(result,indent=2))
            return int(result['status'] != 'recorded' or bool(result['critical_misses']))
        if args.command == 'summarise-eval-run':
            from .evaluation import summarise_run
            suite=json.loads(args.suite.read_text(encoding='utf-8')); run=json.loads(args.run.read_text(encoding='utf-8'))
            if not isinstance(run,dict): raise ValueError('run must be an object')
            result=summarise_run(suite,run.get('planned_case_ids'),run.get('reviews'))
            print(json.dumps(result,indent=2))
            return int(bool(result['missing_cases'] or result['incomplete_cases'] or result['critical_concerns']))
        if args.command == 'check-eval':
            from .evaluation import summarise_review
            suite = json.loads(args.suite.read_text(encoding='utf-8'))
            review = json.loads(args.review.read_text(encoding='utf-8'))
            result = summarise_review(suite, review)
            print(json.dumps(result, indent=2))
            return int(args.strict and (result['status'] == 'incomplete' or bool(result['critical_concerns'])))
        if args.command in ('cap', 'check-handoff', 'check-transition', 'check-intervals', 'check-qa', 'plan-agents'):
            from .assurance import capped_claim, check_handoff, check_transition, check_intervals, qa_check, agent_plan
            record = json.loads(args.record.read_text(encoding='utf-8'))
            fn = {'cap': capped_claim, 'check-handoff': check_handoff, 'check-transition': check_transition, 'check-intervals': check_intervals, 'check-qa': qa_check, 'plan-agents': agent_plan}[args.command]
            result = fn(record)
            print(json.dumps(result, indent=2))
            return int(args.command == 'check-qa' and args.strict and result['result'] == 'blocked')
        if args.command == 'validate':
            errors = validate(json.loads(args.record.read_text(encoding='utf-8')))
            for error in errors: print('ERROR:', error)
            print('Structural checks ' + ('FAILED' if errors else 'passed') + '; legal review and source verification not performed.')
            return int(bool(errors))
        if args.command == 'ocr-pdf':
            from .ocr import ocr_pdf
            from .pdf_ingest import write_report
            if args.output.resolve() == args.source.resolve(): raise ValueError('output must differ from source')
            if args.output.exists(): raise FileExistsError('output already exists')
            report = ocr_pdf(args.source, args.document_id, args.scratch_dir, args.page_start, args.page_end, args.language)
            write_report(report, args.source, args.output)
            failed = sum(p['status'] != 'ocr_text_unverified' for p in report['pages'])
            print(f"OCR processed {len(report['pages'])} pages; {failed} need extraction review. Inspect all originals.")
            return int(args.strict and bool(failed))
        if args.command == 'extract-pdf':
            from .pdf_ingest import extract_pdf, write_report
            report = extract_pdf(args.source, args.document_id)
            write_report(report, args.source, args.output)
            flagged = sum(p['status'] != 'text_extracted_unverified' for p in report['pages'])
            print(f"Extracted {report['page_count']} pages; {flagged} need extraction review. OCR not run; inspect all original pages.")
            return int(args.strict and bool(flagged))
        if args.command == 'preflight-word':
            from .word_redline import redline_word
            count = redline_word(args.baseline, args.revised)
            print(f'Supported by the bounded comparison: {count} proposed revisions; no output written. Word interoperability and legal completeness not verified.')
            return 0
        if args.command == 'word-redline':
            from .word_redline import redline_word
            count = redline_word(args.baseline, args.revised, args.output)
            print(f'Wrote {count} Word tracked revisions; inspect in Word before use.')
            return 0
        old, new = args.baseline.read_text(encoding='utf-8'), args.revised.read_text(encoding='utf-8')
        if args.output.resolve() in (args.baseline.resolve(), args.revised.resolve()):
            raise ValueError('output must differ from both source files')
        with args.output.open('x', encoding='utf-8') as out: out.write(make_redline(old, new))
        print('Wrote HTML comparison; inspect against originals. Not Word tracked changes.')
        return 0
    except (OSError, ValueError, UnicodeError, ImportError, OverflowError) as exc:
        print(f'Error: {exc}', file=sys.stderr); return 2

if __name__ == '__main__': sys.exit(main())
