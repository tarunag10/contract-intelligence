"""Inspect a user-supplied local PDF pack manifest without performing a legal review."""
import hashlib
import io
import re
from pathlib import Path
from pypdf import PdfReader
from pypdf.errors import PdfReadError
from .pdf_ingest import MAX_INPUT_BYTES, MAX_PAGES

MAX_DOCUMENTS = 100


def inspect_pack(manifest, source_root, *, on_snapshot=None):
    if not isinstance(manifest,dict) or not isinstance(manifest.get('documents'),list) or not manifest['documents']:
        raise ValueError('documents must be a non-empty list')
    if len(manifest['documents']) > MAX_DOCUMENTS: raise ValueError('pack exceeds 100 documents')
    root=Path(source_root).resolve(strict=True)
    if not root.is_dir(): raise ValueError('source root must be a directory')
    ids=set();paths=set();results=[]
    for item in manifest['documents']:
        if not isinstance(item,dict): raise ValueError('document must be an object')
        doc_id=item.get('id');relative=item.get('path');version=item.get('version')
        if not isinstance(doc_id,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}',doc_id): raise ValueError('invalid document ID')
        if doc_id in ids: raise ValueError('duplicate document ID')
        ids.add(doc_id)
        if not isinstance(version,str) or not version.strip(): raise ValueError('document version is required')
        if not isinstance(relative,str) or not relative or Path(relative).is_absolute() or '..' in Path(relative).parts:
            raise ValueError('document paths must be relative and remain within source root')
        target=(root/relative).resolve()
        if not target.is_relative_to(root): raise ValueError('document path escapes source root')
        if target in paths: raise ValueError('duplicate document path')
        paths.add(target)
        expected=item.get('expected_sha256');expected_pages=item.get('expected_pages')
        if expected is not None and (not isinstance(expected,str) or not re.fullmatch(r'[0-9a-f]{64}',expected)):
            raise ValueError('invalid expected SHA-256')
        if expected_pages is not None and (type(expected_pages) is not int or expected_pages < 1):
            raise ValueError('invalid expected page count')
        result={'id':doc_id,'version':version,'path':relative,'status':'outstanding','coverage':'not reviewed','sha256':None,'page_count':None,'flags':[]}
        if not target.exists(): result['flags'].append('source_missing');results.append(result);continue
        if not target.is_file() or target.suffix.lower()!='.pdf': result['flags'].append('unsupported_source');results.append(result);continue
        try:
            with target.open('rb') as f: data=f.read(MAX_INPUT_BYTES+1)
            if len(data)>MAX_INPUT_BYTES: result['flags'].append('source_too_large');results.append(result);continue
            digest=hashlib.sha256(data).hexdigest();result['sha256']=digest
            reader=PdfReader(io.BytesIO(data),strict=True)
            if reader.is_encrypted: result['flags'].append('encrypted');results.append(result);continue
            pages=len(reader.pages)
            if pages>MAX_PAGES: result['flags'].append('too_many_pages');results.append(result);continue
            result['page_count']=pages
            if expected is not None and digest!=expected: result['flags'].append('hash_mismatch')
            if expected_pages is not None and pages!=expected_pages: result['flags'].append('page_count_mismatch')
            if not result['flags']:
                result['status']='inventoried_unreviewed'
                if on_snapshot is not None: on_snapshot(result, data)
        except (OSError,PdfReadError,EOFError,ValueError): result['flags'].append('read_or_parse_failed')
        results.append(result)
    seen={}
    for item in results:
        if item['sha256']:
            if item['sha256'] in seen:
                item['flags'].append('duplicate_bytes_with:'+seen[item['sha256']])
            else: seen[item['sha256']]=item['id']
    return {'documents':results,'limitation':'Inventory only; file contents, coverage, OCR accuracy and legal conclusions have not been reviewed.'}
