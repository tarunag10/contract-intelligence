"""Inventory and extract each PDF from the same bounded byte snapshot."""
from .pack_inventory import inspect_pack
from .pdf_ingest import extract_pdf_bytes


def reconcile_pack(manifest, source_root):
    snapshots = {}
    def extract(document, data):
        try:
            report = extract_pdf_bytes(data, document['id'])
        except (OSError, ValueError):
            document['flags'].append('extraction_failed'); return
        if report['source_sha256'] != document['sha256'] or report['page_count'] != document['page_count']:
            document['flags'].append('snapshot_mismatch'); return
        report['document_version'] = document['version']
        snapshots[document['id']] = report
    inventory = inspect_pack(manifest, source_root, on_snapshot=extract)
    extractions = [snapshots[d['id']] for d in inventory['documents'] if not d['flags'] and d['id'] in snapshots]
    return {'inventory': inventory, 'extractions': extractions,
            'limitation': 'Reported bytes and text are unverified for completeness or legal meaning; inspect originals.'}
