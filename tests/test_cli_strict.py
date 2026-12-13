import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class StrictCommandTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, '-m', 'contract_intelligence', *map(str, args)], cwd=ROOT, capture_output=True, text=True)

    def test_blocked_checks_and_invalid_input(self):
        for command, fixture in [('check-qa', 'examples/formal/qa_incomplete.json'), ('check-trace', 'examples/formal/trace.json')]:
            self.assertEqual(self.run_cli(command, fixture).returncode, 0)
            self.assertEqual(self.run_cli(command, fixture, '--strict').returncode, 1)
            self.assertEqual(self.run_cli(command, 'missing.json', '--strict').returncode, 2)
        trace = json.loads((ROOT / 'examples/formal/trace.json').read_text())
        trace['documents'][0].update(coverage='reviewed', reviewer='reviewer', review_evidence='record')
        trace['issues'][0]['status'] = 'resolved'
        trace['decisions'][0].update(status='approved', evidence_reference='record')
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'trace.json'; source.write_text(json.dumps(trace))
            self.assertEqual(self.run_cli('check-trace', source, '--strict').returncode, 0)

    def test_evaluation_strict_incomplete_and_complete(self):
        suite = ROOT / 'evaluations/scenarios.json'; review = ROOT / 'evaluations/example-review.json'
        self.assertEqual(self.run_cli('check-eval', suite, review).returncode, 0)
        self.assertEqual(self.run_cli('check-eval', suite, review, '--strict').returncode, 1)
        data = json.loads(review.read_text()); data['judgments'].append({'criterion_id':'E3','score':2,'evidence':'fictional'})
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'review.json'; path.write_text(json.dumps(data))
            self.assertEqual(self.run_cli('check-eval', suite, path, '--strict').returncode, 0)

    def test_pdf_strict_blank_and_text(self):
        from reportlab.pdfgen import canvas
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); source=root/'input.pdf'
            document=canvas.Canvas(str(source)); document.drawString(72,720,'Fictional text'); document.showPage(); document.showPage(); document.save()
            out=root/'result.json'
            result=self.run_cli('extract-pdf', source, out, '--document-id', 'D1', '--strict')
            self.assertEqual(result.returncode,1,result.stderr); self.assertTrue(out.exists())
            self.assertEqual(self.run_cli('extract-pdf',source,root/'normal.json','--document-id','D1').returncode,0)
            self.assertEqual(self.run_cli('extract-pdf',root/'missing.pdf',root/'missing.json','--document-id','D1','--strict').returncode,2)

    def test_ocr_strict_empty_page(self):
        import shutil
        from reportlab.pdfgen import canvas
        if not shutil.which('pdftoppm') or not shutil.which('tesseract'): self.skipTest('local OCR tools unavailable')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); source=root/'blank.pdf'; scratch=root/'scratch'; scratch.mkdir()
            document=canvas.Canvas(str(source)); document.showPage(); document.save()
            out=root/'ocr.json'
            result=self.run_cli('ocr-pdf',source,out,'--document-id','D1','--scratch-dir',scratch,'--page-start','1','--page-end','1','--strict')
            self.assertEqual(result.returncode,1,result.stderr); self.assertTrue(out.exists()); self.assertEqual(list(scratch.iterdir()),[])

    def test_pack_flags_keep_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'report.json'
            result = self.run_cli('inspect-pack', ROOT / 'examples/formal/pack-manifest.json', '--source-root', tmp, '--output', output, '--strict')
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertTrue(output.exists())
            self.assertIn('source_missing', json.loads(output.read_text())['documents'][0]['flags'])

if __name__ == '__main__': unittest.main()
