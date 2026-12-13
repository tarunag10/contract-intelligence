"""Validate the identity and relationships of a versioned matter inventory."""
import re


def validate_matter(record):
    if not isinstance(record, dict) or record.get('schema_version') != '1':
        raise ValueError('schema_version must be 1')
    if not isinstance(record.get('matter_id'), str) or not record['matter_id'].strip():
        raise ValueError('matter_id is required')
    documents = record.get('documents')
    if not isinstance(documents, list) or not documents:
        raise ValueError('documents must be a non-empty list')
    seen = set()
    for document in documents:
        if not isinstance(document, dict): raise ValueError('document must be an object')
        key = document.get('id')
        if not isinstance(key, str) or not key.strip() or key in seen: raise ValueError('document ID must be unique and non-empty')
        seen.add(key)
        if document.get('status') not in ('expected', 'received'):
            raise ValueError('invalid document status')
        if not isinstance(document.get('owner'), str) or not document['owner'].strip(): raise ValueError('document owner is required')
        versions = document.get('versions')
        if not isinstance(versions, list): raise ValueError('versions must be a list')
        if document['status'] == 'received' and not versions: raise ValueError('received document requires a version')
        if document['status'] == 'expected' and versions: raise ValueError('expected document cannot have received versions')
        current = document.get('current_version')
        if document['status'] == 'expected' and current is not None: raise ValueError('expected document cannot have a current version')
        if document['status'] == 'received' and (not isinstance(current, str) or not current.strip()): raise ValueError('current version is required')
        version_ids = set()
        for version in versions:
            if not isinstance(version, dict): raise ValueError('version must be an object')
            identifier = version.get('id'); digest = version.get('sha256')
            if not isinstance(identifier, str) or not identifier.strip() or identifier in version_ids: raise ValueError('version ID must be unique and non-empty')
            version_ids.add(identifier)
            if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest): raise ValueError('invalid SHA-256')
            if version.get('coverage') not in ('outstanding', 'partial', 'reviewed'): raise ValueError('invalid coverage')
            if version['coverage'] == 'reviewed' and any(not isinstance(version.get(k), str) or not version[k].strip() for k in ('reviewer', 'review_evidence')):
                raise ValueError('reviewed coverage requires reviewer and evidence')
        if current is not None and current not in version_ids: raise ValueError('current version does not exist')
    return {'matter_id': record['matter_id'], 'document_count': len(documents), 'outstanding': [d['id'] for d in documents if d['status'] == 'expected' or any(v['id'] == d.get('current_version') and v['coverage'] != 'reviewed' for v in d['versions'])], 'limitation': 'User-supplied records are not authenticated or legally reviewed.'}
