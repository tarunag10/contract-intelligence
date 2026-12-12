import hashlib
import json
import subprocess
import sys
import shutil
import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from contract_intelligence.ocr import ocr_pdf

class OcrTests(unittest.TestCase):
    def test_invalid_parameters(self):
        with self.assertRaises(ValueError): ocr_pdf('absent','../bad','.',1,1)
        with self.assertRaises(ValueError): ocr_pdf('absent','D1','.',1,21)
        with self.assertRaises(ValueError): ocr_pdf('absent','D1','.',1,1,'-bad')
    @unittest.skipUnless(shutil.which('pdftoppm') and shutil.which('tesseract'), 'local OCR tools not installed')
    def test_synthetic_image_page_and_cleanup(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); source=root/'scan.pdf'; scratch=root/'scratch';scratch.mkdir()
            img=Image.new('RGB',(1600,500),'white');draw=ImageDraw.Draw(img)
            try: font=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',80)
            except OSError: font=ImageFont.load_default(size=80)
            draw.text((100,150),'PAYMENT DUE 100',font=font,fill='black')
            c=canvas.Canvas(str(source),pagesize=(800,250));c.drawImage(ImageReader(img),0,0,width=800,height=250);c.showPage();c.save()
            digest=hashlib.sha256(source.read_bytes()).hexdigest()
            report=ocr_pdf(source,'D1',scratch,1,1)
            self.assertEqual(report['source_sha256'],digest);self.assertEqual(report['pages'][0]['page'],1)
            self.assertEqual(report['pages'][0]['status'],'ocr_text_unverified')
            self.assertIn('PAYMENT',report['pages'][0]['text'].upper())
            self.assertEqual(list(scratch.iterdir()),[])
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),digest)
            output=root/'ocr.json'
            result=subprocess.run([sys.executable,'-m','contract_intelligence','ocr-pdf',str(source),str(output),'--document-id','D1','--scratch-dir',str(scratch),'--page-start','1','--page-end','1'],cwd=Path(__file__).resolve().parents[1],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(output.read_text())['extractor'],'tesseract_local')
            self.assertEqual(output.stat().st_mode & 0o777,0o600)
            self.assertEqual(list(scratch.iterdir()),[])
            again=subprocess.run([sys.executable,'-m','contract_intelligence','ocr-pdf',str(source),str(output),'--document-id','D1','--scratch-dir',str(scratch),'--page-start','1','--page-end','1'],cwd=Path(__file__).resolve().parents[1],capture_output=True,text=True)
            self.assertNotEqual(again.returncode,0)

if __name__ == '__main__': unittest.main()
