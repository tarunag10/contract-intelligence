"""Local page-oriented PDF text extraction; never a substitute for source review."""
import hashlib
import io
import json
import os
import re
from pathlib import Path
from pypdf import PdfReader
from pypdf.errors import PdfReadError, FileNotDecryptedError

MAX_INPUT_BYTES = 50 * 1024 * 1024
MAX_PAGES = 500
MAX_CONTENT_STREAM_BYTES = 5 * 1024 * 1024


def extract_pdf(path, document_id):
    if not isinstance(document_id, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}', document_id):
        raise ValueError('document ID must contain only letters, numbers, underscore, hyphen or dot')
    path = Path(path)
    with path.open('rb') as source:
        data = source.read(MAX_INPUT_BYTES + 1)
    return extract_pdf_bytes(data, document_id)


def extract_pdf_bytes(data, document_id):
    if not isinstance(document_id, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}', document_id):
        raise ValueError('invalid document ID')
    if not isinstance(data, bytes): raise ValueError('PDF input must be bytes')
    if len(data) > MAX_INPUT_BYTES: raise ValueError('PDF exceeds 50 MiB input limit')
    try:
        reader = PdfReader(io.BytesIO(data), strict=True)
        if reader.is_encrypted: raise ValueError('encrypted PDF is unsupported; provide an authorised unlocked copy')
        count = len(reader.pages)
        if count > MAX_PAGES: raise ValueError('PDF exceeds 500 page limit')
        pages = []
        for number, page in enumerate(reader.pages, 1):
            try:
                contents = page.get_contents()
                if contents is not None and len(contents.get_data()) > MAX_CONTENT_STREAM_BYTES:
                    text, status = '', 'content_stream_too_large_review_required'
                else:
                    text = page.extract_text() or ''
                    status = 'text_extracted_unverified' if text.strip() else 'empty_or_image_review_required'
            except Exception:
                text, status = '', 'extraction_failed_review_required'
            pages.append({'page': number, 'locator': f'{document_id}, p.{number}', 'status': status, 'text': text})
    except (PdfReadError, FileNotDecryptedError, EOFError) as exc:
        raise ValueError('PDF could not be parsed; inspect the source independently') from exc
    return {'document_id': document_id, 'source_sha256': hashlib.sha256(data).hexdigest(), 'page_count': count,
            'extractor': 'pypdf', 'ocr': 'not_run', 'pages': pages,
            'limitation': 'Unverified text layer only. Inspect every original page; reading order, tables, images, signatures and OCR accuracy are not assured.'}


def write_report(report, source, output):
    output, source = Path(output), Path(source)
    if output.resolve() == source.resolve(): raise ValueError('output must differ from source')
    fd = os.open(str(output), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
    except BaseException:
        output.unlink(missing_ok=True)
        raise
