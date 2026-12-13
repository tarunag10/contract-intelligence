import json
import unittest
from pathlib import Path
from contract_intelligence.traceability import check_trace

class TraceTests(unittest.TestCase):
    def setUp(self):
        self.record=json.loads((Path(__file__).resolve().parents[1]/'examples/formal/trace.json').read_text())
    def test_gaps_block_and_decisions_are_not_verified(self):
        result=check_trace(self.record);self.assertEqual(result['result'],'blocked');self.assertEqual(len(result['blockers']),3)
        self.record['documents'][0].update({'coverage':'reviewed','reviewer':'fictional reviewer','review_evidence':'fictional record'});self.record['issues'][0]['status']='resolved';self.record['decisions'][0].update({'status':'approved','evidence_reference':'fictional decision'})
        result=check_trace(self.record);self.assertEqual(result['result'],'no structural blockers found');self.assertIn('not verified',result['limitation'])
    def test_review_and_resolution_require_recorded_evidence(self):
        self.record['documents'][0]['coverage']='reviewed'
        with self.assertRaises(ValueError): check_trace(self.record)
        self.record['documents'][0].update({'reviewer':'reviewer','review_evidence':'record'})
        self.record['issues'][0]['status']='resolved'; self.record['decisions']=[]
        self.assertIn('resolved issue has no recorded decision: I1',check_trace(self.record)['blockers'])

    def test_bad_references_and_pages(self):
        self.record['issues'][0]['page']=4
        with self.assertRaises(ValueError): check_trace(self.record)
        self.record['issues'][0]['page']=True
        with self.assertRaises(ValueError): check_trace(self.record)
        self.record['issues'][0]['page']=2;self.record['changes'][0]['issue_id']='MISSING'
        with self.assertRaises(ValueError): check_trace(self.record)
    def test_invalid_digest_and_duplicate(self):
        self.record['documents'][0]['sha256']='bad'
        with self.assertRaises(ValueError): check_trace(self.record)
        self.record['documents'][0]['sha256']='a'*64;self.record['documents'].append(self.record['documents'][0])
        with self.assertRaises(ValueError): check_trace(self.record)

class EvidenceTests(unittest.TestCase):
    def test_real_pdf_extract_and_evidence_mismatches(self):
        import tempfile
        from reportlab.pdfgen import canvas
        from contract_intelligence.pdf_ingest import extract_pdf
        from contract_intelligence.traceability import check_extracted_evidence
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'fictional.pdf'
            pdf=canvas.Canvas(str(path)); pdf.drawString(72,720,'Recipient shall delete all copies immediately.'); pdf.save()
            report=extract_pdf(path,'D1')
            record={'matter_id':'fictional','documents':[{'id':'D1','version':'draft-1','sha256':report['source_sha256'],'page_count':1,'coverage':'partial'}],
                    'issues':[{'id':'I1','document_id':'D1','page':1,'status':'open','quote':'delete all copies immediately'}], 'changes':[], 'decisions':[]}
            result=check_extracted_evidence(record,[report])
            self.assertEqual(result['issues'][0]['status'],'quote_matches_extracted_text')
            self.assertEqual(result['trace']['result'],'blocked')
            report['page_count']=True; self.assertEqual(check_extracted_evidence(record,[report])['issues'][0]['status'],'source_metadata_mismatch')
            report['page_count']=1
            report['pages'][0]['text'] += report['pages'][0]['text']
            self.assertEqual(check_extracted_evidence(record,[report])['issues'][0]['status'],'quote_ambiguous')
            report['pages'].append({'page':2,'text':'extra','status':'text_extracted_unverified'})
            self.assertEqual(check_extracted_evidence(record,[report])['documents'][0]['status'],'page_out_of_range')
            report['pages'].pop()
            record['issues'][0]['quote']='delete nothing'; self.assertEqual(check_extracted_evidence(record,[report])['issues'][0]['status'],'quote_not_found')
            record['documents'][0]['sha256']='0'*64; self.assertEqual(check_extracted_evidence(record,[report])['issues'][0]['status'],'source_metadata_mismatch')
            self.assertEqual(check_extracted_evidence(record,[])['issues'][0]['status'],'missing_extraction')
            with self.assertRaises(ValueError): check_extracted_evidence(record,[report,report])
            report['document_id']='OTHER'
            with self.assertRaisesRegex(ValueError, 'unknown document'): check_extracted_evidence(record,[report])

    def test_no_issues_does_not_hide_missing_extraction(self):
        from contract_intelligence.traceability import check_extracted_evidence
        record=json.loads((Path(__file__).resolve().parents[1]/'examples/formal/trace.json').read_text())
        record['documents'][0].update(coverage='reviewed',reviewer='reviewer',review_evidence='record')
        record.update(issues=[],changes=[],decisions=[])
        result=check_extracted_evidence(record,[])
        self.assertEqual(result['documents'][0]['status'],'missing_extraction')
        self.assertEqual(result['issues'],[])
        import tempfile, subprocess, sys
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); (root/'record.json').write_text(json.dumps(record)); (root/'reports.json').write_text('[]')
            cli=subprocess.run([sys.executable,'-m','contract_intelligence','check-extracted-evidence',str(root/'record.json'),str(root/'reports.json')],cwd=Path(__file__).resolve().parents[1],capture_output=True,text=True)
            self.assertEqual(cli.returncode,1,cli.stderr)

    def test_cli_reports_open_issues(self):
        import subprocess, sys
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run([sys.executable,'-m','contract_intelligence','check-extracted-evidence','examples/nda/trace.json','examples/nda/extractions.json'],cwd=root,capture_output=True,text=True)
        self.assertEqual(result.returncode,1,result.stderr)
        output=json.loads(result.stdout)
        self.assertEqual([item['status'] for item in output['issues']],['quote_matches_extracted_text']*2)
        self.assertEqual(output['trace']['result'],'blocked')

if __name__ == '__main__': unittest.main()
