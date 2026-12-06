"""Audit supplied Emtree evidence; this module is not an online thesaurus client.

Hashes bind a review to saved evidence. They do not authenticate its contents.
Vocabulary identity and conceptual fit still require inspection by the reviewer.
"""
import datetime as dt
import hashlib
from pathlib import Path
from urllib.parse import urlsplit


def dated(value):
    try:
        stamp = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
        return stamp.tzinfo is not None and stamp <= dt.datetime.now(dt.timezone.utc)
    except (ValueError, TypeError, AttributeError):
        return False


def artifact_errors(record, root):
    p = Path(record.get('capture_file', ''))
    if not p.is_absolute():
        p = Path(root) / p
    if not p.is_file():
        return ['Missing saved evidence artifact']
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    return [] if digest == record.get('capture_sha256') else ['Evidence SHA256 mismatch']


def audit_emtree(record, root='.'):
    errors = []
    if record.get('status') != 'VERIFIED':
        errors.append('Not a verified official vocabulary record')
    if record.get('authority') != 'Emtree':
        errors.append('Authority is not Emtree')
    if record.get('evidence_kind') not in {'official-record', 'official-export'}:
        errors.append('Published strategies and search hits are corroboration only')
    host = (urlsplit(record.get('source', '')).hostname or '').lower()
    if not (host in {'embase.com', 'elsevier.com', 'elsevier.support', 'ovid.com', 'wolterskluwer.com'} or
            any(host.endswith('.' + h) for h in ('embase.com', 'elsevier.com', 'elsevier.support', 'ovid.com', 'wolterskluwer.com'))):
        errors.append('Missing official vocabulary source locator')
    if not dated(record.get('verified_at')):
        errors.append('Missing/invalid timezone-aware verification time')
    if not record.get('edition') or not record.get('location'):
        errors.append('Missing vocabulary edition/access snapshot or record location')
    if record.get('preferred') is not True or record.get('record_label', '').casefold().strip() != record.get('label', '').casefold().strip():
        errors.append('Preferred heading identity not established')
    review = record.get('review', {})
    if not review.get('reviewer') or review.get('concept_fit') is not True or not review.get('explosion_rationale'):
        errors.append('Missing conceptual fit/explosion review')
    errors += artifact_errors(record, root)
    return dict(label=record.get('label'), supplied_status=record.get('status'),
                eligible=not errors, errors=errors, source=record.get('source'),
                verified_at=record.get('verified_at'),
                limitation='Evidence integrity and declared review checks; not source authentication or live database execution')


def audit_execution(receipt, query, platform, root='.'):
    """Check an externally observed execution against the exact delivered query."""
    errors = artifact_errors(receipt, root)
    if receipt.get('platform') != platform or receipt.get('query') != query:
        errors.append('Platform or exact executed query mismatch')
    if receipt.get('query_sha256') != hashlib.sha256(query.encode('utf-8')).hexdigest():
        errors.append('Query SHA256 mismatch')
    count = receipt.get('count')
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        errors.append('Count must be an observed nonnegative integer')
    if not dated(receipt.get('executed_at')) or not receipt.get('collection') or not receipt.get('observer'):
        errors.append('Missing execution time, collection or observer')
    if receipt.get('status') != 'EXECUTED' or receipt.get('warnings') or receipt.get('errors'):
        errors.append('Execution is incomplete or requires warning/error review')
    return dict(accepted=not errors, errors=errors, count=count if not errors else None,
                provenance='externally observed receipt; not executed by this helper')
