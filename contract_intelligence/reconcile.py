"""Reconcile a supplied pack inventory with page extraction in a local environment."""
from pathlib import Path
from .pack_inventory import inspect_pack
from .pdf_ingest import extract_pdf_bytes, MAX_INPUT_BYTES


def reconcile_pack(manifest, source_root):
    inventory = inspect_pack(manifest, source_root)
    root = Path(source_root).resolve(strict=True)
    extractions = []
    for document in inventory['documents']:
        if document['status'] != 'inventoried_unreviewed' or document['flags']:
            continue
        target = (root / document['path']).resolve()
        if not target.is_relative_to(root):
            document['flags'].append('path_changed'); continue
        try:
            with target.open('rb') as stream:
                data = stream.read(MAX_INPUT_BYTES + 1)
            report = extract_pdf_bytes(data, document['id'])
        except (OSError, ValueError):
            document['flags'].append('extraction_failed'); continue
        if report['source_sha256'] != document['sha256'] or report['page_count'] != document['page_count']:
            document['flags'].append('source_changed_since_inventory'); continue
        report['document_version'] = document['version']
        extractions.append(report)
    return {'inventory': inventory, 'extractions': extractions,
            'limitation': 'Reported bytes and text are unverified for completeness or legal meaning; inspect originals.'}
