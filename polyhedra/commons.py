"""Local-first public archive and Catnap preference store. No accounts or tracking."""
import csv
import hashlib
import json
import re
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_DEFAULT = ROOT / 'data' / 'commons.sqlite3'
FOCI = ('all', 'climate', 'people', 'governance', 'customer', 'innovation', 'finance', 'quality')
STATES = ('requested', 'sources_collected', 'declarations_characterized', 'behavior_characterized', 'independently_verified')


def utcnow():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def connect(path=DB_DEFAULT):
    db = sqlite3.connect(str(path))
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA busy_timeout=3000')
    return db


def initialize(path=DB_DEFAULT, csv_path=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = connect(path)
    db.execute('PRAGMA journal_mode=WAL')
    db.executescript('''
    CREATE TABLE IF NOT EXISTS companies (
      id TEXT PRIMARY KEY, name TEXT NOT NULL, ticker TEXT,
      jurisdiction TEXT, verified_identity INTEGER NOT NULL DEFAULT 0,
      stage TEXT NOT NULL DEFAULT 'requested', created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS propositions (
      company_id TEXT NOT NULL REFERENCES companies(id),
      proposition_id TEXT NOT NULL, domain TEXT NOT NULL, modality TEXT NOT NULL,
      text TEXT NOT NULL, source_url TEXT NOT NULL, provenance TEXT NOT NULL,
      PRIMARY KEY (company_id, proposition_id)
    );
    CREATE TABLE IF NOT EXISTS preferences (
      id INTEGER PRIMARY KEY AUTOINCREMENT, company_id TEXT NOT NULL REFERENCES companies(id),
      focus TEXT NOT NULL, priority INTEGER NOT NULL CHECK(priority BETWEEN 1 AND 5),
      requested_compute INTEGER NOT NULL DEFAULT 0,
      created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS version_propositions (
      company_id TEXT NOT NULL, version TEXT NOT NULL, proposition_id TEXT NOT NULL,
      PRIMARY KEY(company_id,version,proposition_id)
    );
    CREATE TABLE IF NOT EXISTS versions (
      company_id TEXT NOT NULL REFERENCES companies(id), version TEXT NOT NULL,
      published_at TEXT NOT NULL, stage TEXT NOT NULL,
      synopsis TEXT NOT NULL, source_hash TEXT NOT NULL,
      artifact_path TEXT, reviewed INTEGER NOT NULL DEFAULT 0,
      PRIMARY KEY(company_id, version)
    );
    ''')
    source = Path(csv_path or ROOT / 'data' / 'vaisala_propositions.csv')
    if source.exists():
        with source.open(newline='', encoding='utf-8') as fh:
            records = list(csv.DictReader(fh))
        db.execute('INSERT OR IGNORE INTO companies VALUES (?,?,?,?,?,?,?)',
                   ('vaisala', 'Vaisala Oyj', 'VAIAS', 'Finland', 1, 'declarations_characterized', utcnow()))
        for p in records:
            db.execute('INSERT OR IGNORE INTO propositions VALUES (?,?,?,?,?,?,?)',
                       ('vaisala', p['id'], p['domain'], p['modality'], p['proposition'],
                        p['source_url'], p['provenance']))
        counts = Counter(p['domain'] for p in records)
        domains = ', '.join(k.lower() for k, _ in counts.most_common(4))
        synopsis = (f'{len(records)} source-linked analyst-paraphrased declarations are indexed, '
                    f'with recurring themes including {domains}. This is a preliminary '
                    'declaration-only profile; no behavioral comparison, hypocrisy, corruption '
                    'or capture findings have been established.')
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        db.execute('INSERT OR IGNORE INTO versions VALUES (?,?,?,?,?,?,?,?)',
                   ('vaisala', '0.1-source-baseline', utcnow(), 'declarations_characterized',
                    synopsis, digest, None, 0))
    # Backfill membership only for legacy versions with no snapshot records.
    # Existing version memberships are never expanded on later app startups.
    for version_row in db.execute('''SELECT company_id,version FROM versions v WHERE NOT EXISTS
        (SELECT 1 FROM version_propositions p WHERE p.company_id=v.company_id AND p.version=v.version)''').fetchall():
        db.execute('''INSERT OR IGNORE INTO version_propositions(company_id,version,proposition_id)
            SELECT company_id,?,proposition_id FROM propositions WHERE company_id=?''',
            (version_row['version'],version_row['company_id']))
    db.commit()
    from .submissions import init_submissions
    init_submissions(db)
    from .shared import initialize_shared
    initialize_shared(db)
    from .acquisition import init_acquisition
    init_acquisition(db)
    from .geometry import init_geometry
    init_geometry(db)
    from .observed import init_observed
    init_observed(db)
    from .telemetry import init_telemetry
    init_telemetry(db)
    from .identity import init_identity
    init_identity(db)
    return db


def public_company(row):
    return {k: row[k] for k in ('id','name','ticker','jurisdiction','stage','verified_identity')}


def companies(db, search=''):
    search = str(search).strip()[:80]
    rows = db.execute('SELECT * FROM companies WHERE name LIKE ? OR ticker LIKE ? ORDER BY name LIMIT 50',
                      (f'%{search}%', f'%{search}%')).fetchall()
    return [public_company(r) for r in rows]


def archive(db):
    rows = db.execute('''SELECT c.*, v.version, v.published_at, v.synopsis, v.reviewed,
         (SELECT COUNT(*) FROM propositions p WHERE p.company_id=c.id) proposition_count
         FROM companies c JOIN versions v ON c.id=v.company_id
         WHERE v.rowid=(SELECT v2.rowid FROM versions v2 WHERE v2.company_id=c.id
                        ORDER BY v2.published_at DESC, v2.version DESC LIMIT 1)
         ORDER BY c.name''').fetchall()
    return [dict(r) for r in rows]


def company_detail(db, company_id):
    row = db.execute('SELECT * FROM companies WHERE id=?', (company_id,)).fetchone()
    if row is None:
        return None
    out = public_company(row)
    props = db.execute('SELECT proposition_id,domain,modality,text,source_url,provenance FROM propositions WHERE company_id=? ORDER BY proposition_id',
                       (company_id,)).fetchall()
    out['propositions'] = [dict(p) for p in props]
    from .geometry import input_rows
    out['provisional_sources'] = [{'id':r['id'],'text':r['text'],
          'source_url':r['source_url'],'confidence':r['confidence']}
          for r in input_rows(db,company_id,'provisional') if r['confidence']=='unreviewed_source_excerpt']
    out['domains'] = dict(Counter(p['domain'] for p in props))
    out['versions'] = [dict(r) for r in db.execute('''SELECT version,published_at,stage,synopsis,source_hash,artifact_path,reviewed
       FROM versions WHERE company_id=? ORDER BY published_at DESC,version DESC''', (company_id,))]
    for version in out['versions']:
        version['proposition_ids']=[r['proposition_id'] for r in db.execute('''SELECT proposition_id
            FROM version_propositions WHERE company_id=? AND version=? ORDER BY proposition_id''',
            (company_id,version['version']))]
    return out


def nominate(db, name, ticker='', jurisdiction=''):
    name = str(name).strip()
    ticker = str(ticker).strip().upper()
    jurisdiction = str(jurisdiction).strip()
    if not 2 <= len(name) <= 100 or not re.fullmatch(r"[\w .,'&()\-/]+", name, re.UNICODE):
        raise ValueError('Enter a valid company name (2–100 characters).')
    if len(ticker) > 20 or len(jurisdiction) > 60:
        raise ValueError('Ticker or jurisdiction is too long.')
    if ticker:
        existing = db.execute('SELECT id FROM companies WHERE ticker=? AND jurisdiction=?',
                              (ticker, jurisdiction)).fetchone()
        if existing:
            return existing['id']
    slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')[:40] or 'company'
    suffix = hashlib.sha256((name.casefold()+'|'+ticker+'|'+jurisdiction.casefold()).encode()).hexdigest()[:8]
    company_id = f'{slug}-{suffix}'
    db.execute('INSERT OR IGNORE INTO companies VALUES (?,?,?,?,?,?,?)',
               (company_id, name, ticker, jurisdiction, 0, 'requested', utcnow()))
    from .provenance import append_event
    append_event(db, 'company_nominated', {'company_id': company_id})
    from .shared import bump
    bump(db)
    db.commit()
    return company_id


def preference(db, company_id, focus, priority, requested_compute=False):
    if db.execute('SELECT 1 FROM companies WHERE id=?', (company_id,)).fetchone() is None:
        raise ValueError('Unknown company.')
    if focus not in FOCI:
        raise ValueError('Invalid research focus.')
    if type(priority) is not int or not 1 <= priority <= 5:
        raise ValueError('Priority must be an integer from 1 to 5.')
    db.execute('INSERT INTO preferences(company_id,focus,priority,requested_compute,created_at) VALUES (?,?,?,?,?)',
               (company_id,focus,priority,int(bool(requested_compute)),utcnow()))
    from .provenance import append_event
    append_event(db, 'preference_recorded', {'company_id': company_id, 'focus': focus, 'priority': priority, 'requested_compute': bool(requested_compute)})
    from .shared import bump
    bump(db)
    db.commit()
    return {'accepted': True, 'compute_started': False, 'message': 'Preference recorded; no compute has started. Start a consenting local worker separately.'}


def queue(db):
    rows = db.execute('''SELECT c.id,c.name,c.ticker,c.stage,c.verified_identity,
        COUNT(p.id) preference_count,
        (SELECT COUNT(*) FROM propositions src WHERE src.company_id=c.id) source_count,
        COALESCE(SUM(p.priority),0) priority_points,
        COALESCE(SUM(p.requested_compute),0) catnap_interest
        FROM companies c LEFT JOIN preferences p ON c.id=p.company_id
        GROUP BY c.id ORDER BY priority_points DESC, preference_count DESC, c.name''').fetchall()
    result = []
    for r in rows:
        focus_rows = db.execute('SELECT focus,COUNT(*) AS votes,SUM(priority) AS points FROM preferences WHERE company_id=? GROUP BY focus ORDER BY points DESC,focus', (r['id'],)).fetchall()
        result.append(dict(r) | {'compute_eligible': bool(r['verified_identity']) and r['source_count']>=3 and r['stage'] in ('sources_collected','declarations_characterized'),
                                 'focus_priorities':[dict(f) for f in focus_rows]})
    return result


def publish(db, company_id, version, synopsis, source_hash, artifact_path, stage='declarations_characterized'):
    if stage not in STATES:
        raise ValueError('Invalid stage')
    db.execute('INSERT INTO versions VALUES (?,?,?,?,?,?,?,?)',
               (company_id, version, utcnow(), stage, synopsis, source_hash, artifact_path, 0))
    db.execute('''INSERT INTO version_propositions(company_id,version,proposition_id)
      SELECT company_id,?,proposition_id FROM propositions WHERE company_id=?''',(version,company_id))
    db.execute('UPDATE companies SET stage=? WHERE id=?', (stage, company_id))
    from .shared import bump
    bump(db)
    db.commit()
