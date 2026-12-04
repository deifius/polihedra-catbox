"""Local hash-linked event prototype. Not a PPIP independent witness service.

Events are append-only through this API; a local database administrator remains
able to rewrite SQLite, so independent witnessing and signed identities are
required for a production PPIP claim.
"""
import hashlib
import json
from .commons import utcnow


def init_events(db):
    db.execute('''CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        occurred_at TEXT NOT NULL,
        kind TEXT NOT NULL,
        payload_json TEXT NOT NULL,
        previous_hash TEXT NOT NULL,
        event_hash TEXT NOT NULL UNIQUE
    )''')


def digest(previous, occurred_at, kind, payload_json):
    payload = json.dumps([previous, occurred_at, kind, payload_json], separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def append_event(db, kind, payload):
    if kind not in ('company_nominated', 'preference_recorded', 'catnap_result_received', 'research_proposed', 'research_reviewed', 'research_published', 'compute_reviewed', 'evidence_suggested', 'evidence_reviewed', 'identity_operator_verified', 'acquisition_requested', 'acquisition_depth_upgrade', 'archived_source_reprocessed', 'acquisition_source_fetched', 'acquisition_completed', 'acquisition_excerpt_forwarded', 'acquisition_excerpt_rejected', 'geometry_computed', 'observed_research_queued', 'observed_research_retried', 'observed_news_lead_discovered', 'reported_passage_acquired', 'observed_discovery_completed', 'reported_coverage_geometry_computed', 'reported_coverage_reviewed'):
        raise ValueError('Unsupported local event type')
    init_events(db)
    previous_row = db.execute('SELECT event_hash FROM events ORDER BY id DESC LIMIT 1').fetchone()
    previous = previous_row['event_hash'] if previous_row else '0' * 64
    when = utcnow()
    content = json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    event_hash = digest(previous, when, kind, content)
    db.execute('INSERT INTO events(occurred_at,kind,payload_json,previous_hash,event_hash) VALUES (?,?,?,?,?)',
               (when, kind, content, previous, event_hash))
    return event_hash


def verify(db):
    init_events(db)
    previous = '0' * 64
    count = 0
    for event in db.execute('SELECT * FROM events ORDER BY id'):
        if event['previous_hash'] != previous or event['event_hash'] != digest(previous, event['occurred_at'], event['kind'], event['payload_json']):
            return {'valid': False, 'checked': count, 'first_bad_id': event['id'], 'independently_witnessed': False}
        previous = event['event_hash']
        count += 1
    return {'valid': True, 'checked': count, 'head': previous, 'independently_witnessed': False}


def ledger(db, limit=50):
    init_events(db)
    # Avoid displaying raw potentially identifying or abusive nomination text in
    # a public ledger view; hashes + event kind are sufficient for this local UI.
    return [{'id': r['id'], 'occurred_at': r['occurred_at'], 'kind': r['kind'],
             'event_hash': r['event_hash'], 'previous_hash': r['previous_hash']}
            for r in db.execute('SELECT id,occurred_at,kind,event_hash,previous_hash FROM events ORDER BY id DESC LIMIT ?', (limit,))]
