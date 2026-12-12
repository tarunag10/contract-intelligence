"""Explicit local OCR for a bounded page range, with no claim of correctness."""
import hashlib
import io
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from pypdf import PdfReader
from pypdf.errors import PdfReadError
from .pdf_ingest import MAX_INPUT_BYTES, MAX_PAGES

MAX_BATCH_PAGES = 20


def ocr_pdf(source, document_id, scratch_dir, start, end, language='eng'):
    if not isinstance(document_id,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}',document_id):
        raise ValueError('invalid document ID')
    if not isinstance(language,str) or not re.fullmatch(r'[A-Za-z0-9_]+(?:\+[A-Za-z0-9_]+)*',language):
        raise ValueError('invalid OCR language')
    if type(start) is not int or type(end) is not int or start < 1 or end < start or end-start+1 > MAX_BATCH_PAGES:
        raise ValueError('page range must contain 1 to 20 pages')
    scratch = Path(scratch_dir)
    if not scratch.is_dir(): raise ValueError('approved scratch directory must already exist')
    renderer, ocr = shutil.which('pdftoppm'), shutil.which('tesseract')
    if not renderer or not ocr: raise ValueError('local pdftoppm and tesseract executables are required')
    with Path(source).open('rb') as f: data = f.read(MAX_INPUT_BYTES+1)
    if len(data) > MAX_INPUT_BYTES: raise ValueError('PDF exceeds 50 MiB input limit')
    try:
        reader = PdfReader(io.BytesIO(data),strict=True)
        if reader.is_encrypted: raise ValueError('encrypted PDF is unsupported')
        count = len(reader.pages)
        if count > MAX_PAGES or end > count: raise ValueError('page range is outside the supported PDF')
    except (PdfReadError, EOFError) as exc:
        raise ValueError('PDF could not be parsed') from exc
    pages=[]
    # TemporaryDirectory is private to this process; the caller chooses an approved storage location.
    with tempfile.TemporaryDirectory(prefix='contract-ocr-',dir=str(scratch)) as tmp:
        root=Path(tmp); snapshot=root/'source.pdf'; snapshot.write_bytes(data)
        for page in range(start,end+1):
            stem=root/'page'; image=root/'page.png'
            try:
                subprocess.run([renderer,'-f',str(page),'-l',str(page),'-singlefile','-scale-to','2500','-png',str(snapshot),str(stem)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=60)
                result=subprocess.run([ocr,str(image),'stdout','-l',language],check=True,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=60)
                text=result.stdout.decode('utf-8',errors='replace')
                status='ocr_text_unverified' if text.strip() else 'empty_ocr_review_required'
            except (subprocess.SubprocessError,OSError):
                text,status='','ocr_failed_review_required'
            finally:
                image.unlink(missing_ok=True)
            pages.append({'page':page,'locator':f'{document_id}, p.{page}','status':status,'text':text})
    return {'document_id':document_id,'source_sha256':hashlib.sha256(data).hexdigest(),'source_page_count':count,
            'selected_page_range':[start,end],'extractor':'tesseract_local','language':language,'pages':pages,
            'limitation':'OCR output is unverified; inspect every original page. Formatting, figures, handwriting, tables and signatures are not assured.'}
