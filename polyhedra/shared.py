"""Shared single-instance Atlas coordination and reviewed publication.

SQLite is the authoritative state for users connected to *one* server. This is
not cross-server federation, independent witnessing, user authentication, or an
automated evaluation of organizational behavior.
"""
import hashlib
import hmac
import re
import secrets
import sqlite3
import time
from datetime import datetime, timezone
from urllib.parse import urlparse

from .commons import FOCI, STATES, utcnow
from .provenance import append_event
from .submissions import source_digest, source_rows

METHOD = 'browser_tfidf_bigram_cosine'
PAGE_MAX = 150


def initialize_shared(db):
    db.executescript('''
    CREATE TABLE IF NOT EXISTS atlas_meta (
        id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL
    );
    INSERT OR IGNORE INTO atlas_meta(id,revision) VALUES(1,1);
    CREATE TABLE IF NOT EXISTS research_proposals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id TEXT NOT NULL REFERENCES companies(id),
        version TEXT NOT NULL,
        synopsis TEXT NOT NULL,
        source_digest TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('pending_review','approved','rejected','published')),
        submitted_at TEXT NOT NULL,
        reviewed_at TEXT, reviewer_note TEXT,
        published_at TEXT,
        UNIQUE(company_id,version)
    );
    CREATE INDEX IF NOT EXISTS idx_proposal_status ON research_proposals(status);
    CREATE TABLE IF NOT EXISTS evidence_suggestions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id TEXT NOT NULL REFERENCES companies(id),
        domain TEXT NOT NULL, modality TEXT NOT NULL,
        text TEXT NOT NULL, source_url TEXT NOT NULL,
        submitted_at TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('pending_review','approved','rejected','published')),
        reviewed_at TEXT, review_note TEXT
    );
    CREATE INDEX IF NOT EXISTS idx_suggestion_company_status ON evidence_suggestions(company_id,status);
    CREATE TABLE IF NOT EXISTS catnap_tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id TEXT NOT NULL REFERENCES companies(id),
        focus TEXT NOT NULL,
        source_digest TEXT NOT NULL,
        method TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('queued','leased','validated_unreviewed')),
        lease_hash TEXT,
        lease_expires INTEGER,
        claimed_count INTEGER NOT NULL DEFAULT 0,
        updated_at TEXT NOT NULL,
        UNIQUE(company_id,focus,source_digest,method)
    );
    CREATE INDEX IF NOT EXISTS idx_catnap_lease ON catnap_tasks(status,lease_expires);
    ''')
    db.commit()


def revision(db):
    return db.execute('SELECT revision FROM atlas_meta WHERE id=1').fetchone()['revision']


def bump(db):
    db.execute('UPDATE atlas_meta SET revision=revision+1 WHERE id=1')


def parse_page(query):
    def read(name, default, minval, maxval):
        raw = query.get(name, [str(default)])[0]
        if not re.fullmatch(r'\d{1,9}', raw):
            raise ValueError(f'Invalid {name}')
        num = int(raw)
        if not minval <= num <= maxval:
            raise ValueError(f'{name} must be between {minval} and {maxval}')
        return num
    return read('limit', 75, 1, PAGE_MAX), read('offset', 0, 0, 100_000_000)


def page_companies(db, limit=75, offset=0, search=''):
    """Bounded, deterministic ordered pages for city and archive browsers."""
    search = str(search).strip()[:80]
    match = '%' + search.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%'
    where = "WHERE name LIKE ? ESCAPE '\\' OR ticker LIKE ? ESCAPE '\\'"
    count = db.execute(f'SELECT count(*) total FROM companies {where}', (match, match)).fetchone()['total']
    rows = db.execute(f'''SELECT id,name,ticker,jurisdiction,verified_identity,stage,created_at
        FROM companies {where} ORDER BY name COLLATE NOCASE,id LIMIT ? OFFSET ?''',
        (match, match, limit, offset)).fetchall()
    return [dict(row) for row in rows], count


def public_status(db):
    counts = {r['status']: r['n'] for r in db.execute('SELECT status,COUNT(*) n FROM research_proposals GROUP BY status')}
    pending_compute = db.execute("SELECT COUNT(*) n FROM catnap_submissions WHERE status='algorithmically_checked_pending_review'").fetchone()['n']
    published = db.execute('SELECT count(*) n FROM versions WHERE reviewed=1').fetchone()['n']
    nominated = db.execute('SELECT count(*) n FROM companies').fetchone()['n']
    return {
        'revision': revision(db), 'organizations': nominated,
        'pending_research_review': counts.get('pending_review', 0),
        'approved_awaiting_publication': counts.get('approved', 0),
        'operator_reviewed_publications': published,
        'preliminary_baselines': db.execute('SELECT count(*) n FROM versions WHERE reviewed=0').fetchone()['n'],
        'unreviewed_compute_submissions': pending_compute,
        'pending_evidence_review': db.execute("SELECT COUNT(*) n FROM evidence_suggestions WHERE status='pending_review'").fetchone()['n'],
        'observed_discovery_jobs_queued': db.execute("SELECT COUNT(*) FROM observed_jobs WHERE state='queued'").fetchone()[0],
        'reported_coverage_count': db.execute("SELECT COUNT(DISTINCT company_id || ':' || headline_fingerprint) FROM observed_leads WHERE exact_passage!='' AND status!='rejected'").fetchone()[0],
        'scope': 'shared_single_server', 'federation': False,
        'publication_policy': 'operator approval required; not independent certification'
    }


def propose(db, company_id, version, synopsis):
    """Stage a snapshot for review. Does NOT publish content to the public archive."""
    if not isinstance(company_id, str) or not 1 <= len(company_id) <= 128:
        raise ValueError('Invalid company ID')
    if not isinstance(version,str) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}',version):
        raise ValueError('Invalid version (letters, digits, . _ - only)')
    if not isinstance(synopsis,str) or not 30 <= len(synopsis.strip()) <= 3000:
        raise ValueError('Synopsis must be 30–3000 characters')
    rows = _validate_candidate(db,company_id)
    digest = source_digest(rows)
    try:
        with db:
            db.execute('''INSERT INTO research_proposals
                (company_id,version,synopsis,source_digest,status,submitted_at)
                VALUES (?,?,?,?,?,?)''', (company_id,version,synopsis.strip(),digest,'pending_review',utcnow()))
            pid=db.execute('SELECT last_insert_rowid()').fetchone()[0]
            append_event(db,'research_proposed',{'proposal_id':pid,'company_id':company_id,'version':version,'digest':digest})
            bump(db)
    except sqlite3.IntegrityError as exc:
        raise ValueError('A proposal already exists for that company/version') from exc
    return {'proposal_id':pid,'status':'pending_review','source_digest':digest,'published':False}


def proposals(db, limit=100):
    return [dict(row) for row in db.execute('''SELECT id,company_id,version,synopsis,source_digest,status,
        submitted_at,reviewed_at,reviewer_note,published_at FROM research_proposals
        ORDER BY id DESC LIMIT ?''', (limit,))]


def review(db, proposal_id, decision, note):
    if decision not in ('approve','reject'):
        raise ValueError('Decision must be approve or reject')
    if not isinstance(note,str) or not 10 <= len(note.strip()) <= 1500:
        raise ValueError('Provide a 10–1500 character review note')
    with db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT * FROM research_proposals WHERE id=?', (proposal_id,)).fetchone()
        if not row or row['status']!='pending_review':
            raise ValueError('Unknown proposal or proposal already reviewed')
        if decision=='approve':
            current=source_digest(_validate_candidate(db,row['company_id']))
            if not hmac.compare_digest(current,row['source_digest']):
                raise ValueError('Sources have changed; submit a fresh proposal')
        next_status = 'approved' if decision=='approve' else 'rejected'
        db.execute('''UPDATE research_proposals SET status=?,reviewed_at=?,reviewer_note=? WHERE id=?''',
                   (next_status,utcnow(),note.strip(),proposal_id))
        append_event(db,'research_reviewed',{'proposal_id':proposal_id,'status':next_status,
                                            'review_note_digest':hashlib.sha256(note.strip().encode()).hexdigest()})
        bump(db)
    return {'proposal_id':proposal_id,'status':next_status,'published':False,
            'independently_verified':False}


def publish_reviewed(db, proposal_id):
    """Operator-approved declarative version; no adverse findings or behavior."""
    with db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT * FROM research_proposals WHERE id=?', (proposal_id,)).fetchone()
        if not row or row['status']!='approved':
            raise ValueError('Publication requires a previously approved proposal')
        current=source_digest(_validate_candidate(db,row['company_id']))
        if not hmac.compare_digest(current,row['source_digest']):
            raise ValueError('Sources have changed since review; do not publish stale version')
        if db.execute('SELECT 1 FROM versions WHERE company_id=? AND version=?',(row['company_id'],row['version'])).fetchone():
            raise ValueError('That archive version already exists')
        when=utcnow()
        # Approved community evidence remains private until this exact source
        # digest has passed review and publication in one SQLite transaction.
        for source in db.execute("SELECT * FROM evidence_suggestions WHERE company_id=? AND status='approved' ORDER BY id",(row['company_id'],)).fetchall():
            prop_id=f'COMM-{source["id"]:08d}'
            db.execute('''INSERT INTO propositions(company_id,proposition_id,domain,modality,
                text,source_url,provenance) VALUES(?,?,?,?,?,?,?)''',
                (row['company_id'],prop_id,source['domain'],source['modality'],source['text'],
                 source['source_url'],'Community-suggested proposition; operator approved (not independently witnessed).'))
            db.execute("UPDATE evidence_suggestions SET status='published' WHERE id=?",(source['id'],))
        db.execute('''INSERT INTO versions(company_id,version,published_at,stage,synopsis,
                    source_hash,artifact_path,reviewed) VALUES (?,?,?,?,?,?,?,1)''',
                   (row['company_id'],row['version'],when,'declarations_characterized',
                    row['synopsis'],row['source_digest'],None))
        db.execute('''INSERT INTO version_propositions(company_id,version,proposition_id)
          SELECT company_id,?,proposition_id FROM propositions WHERE company_id=?''',
          (row['version'],row['company_id']))
        db.execute("UPDATE companies SET stage='declarations_characterized' WHERE id=?",(row['company_id'],))
        db.execute('''UPDATE research_proposals SET status='published',published_at=? WHERE id=?''',
                   (when,proposal_id))
        append_event(db,'research_published',{'proposal_id':proposal_id,'company_id':row['company_id'],
                                             'version':row['version'],'source_digest':current})
        bump(db)
    return {'proposal_id':proposal_id,'company_id':row['company_id'],'version':row['version'],
            'status':'published','operator_reviewed':True,'independently_verified':False}


def _candidate_ids(db, mode, company_id, focus):
    if mode not in ('directed','commons','hybrid') or focus not in FOCI:
        raise ValueError('Invalid Catnap mode or research focus')
    if mode in ('directed','hybrid') and (not isinstance(company_id,str) or not company_id):
        raise ValueError('Selected company is required')
    ranked=db.execute('''SELECT c.id FROM companies c LEFT JOIN preferences p ON c.id=p.company_id
        WHERE c.verified_identity=1 AND c.stage IN ('sources_collected','declarations_characterized')
        GROUP BY c.id ORDER BY
        COALESCE(SUM(CASE WHEN p.focus=? OR p.focus='all' THEN p.priority ELSE 0 END),0) DESC,
        COALESCE(SUM(p.priority),0) DESC, c.name COLLATE NOCASE,c.id''',(focus,)).fetchall()
    all_ids=[r['id'] for r in ranked]
    if mode=='directed': return [company_id]
    if mode=='hybrid': return [company_id]+[cid for cid in all_ids if cid!=company_id]
    return all_ids


def claim(db, mode='commons', company_id='', focus='all', lease_seconds=120):
    """Atomically reserve one (company,focus,input digest,algorithm) job.

    A lease is an anti-duplication coordination hint, NOT user identity or
    entitlement. Expiration allows recovery if a browser disappears.
    """
    candidate_ids=_candidate_ids(db,mode,company_id,focus)
    now=int(time.time())
    with db:
        db.execute('BEGIN IMMEDIATE')
        for cid in candidate_ids:
            try:
                rows=source_rows(db,cid,focus)
            except ValueError:
                continue
            digest=source_digest(rows)
            db.execute('''INSERT OR IGNORE INTO catnap_tasks
                (company_id,focus,source_digest,method,status,updated_at)
                VALUES (?,?,?,?,'queued',?)''',(cid,focus,digest,METHOD,utcnow()))
            task=db.execute('''SELECT * FROM catnap_tasks WHERE
                company_id=? AND focus=? AND source_digest=? AND method=?''',
                (cid,focus,digest,METHOD)).fetchone()
            if task['status']=='validated_unreviewed':
                continue
            if task['status']=='leased' and (task['lease_expires'] or 0)>now:
                continue
            token=secrets.token_urlsafe(32)
            expires=now+lease_seconds
            db.execute('''UPDATE catnap_tasks SET status='leased',lease_hash=?,lease_expires=?,
                claimed_count=claimed_count+1,updated_at=? WHERE id=?''',
                (hashlib.sha256(token.encode()).hexdigest(),expires,utcnow(),task['id']))
            bump(db)
            return {'task':{'task_id':task['id'],'lease_token':token,'expires_at':expires,
                            'company_id':cid,'focus':focus,'method':METHOD,
                            'source_digest':digest,'propositions':rows},
                    'message':'Claimed on shared coordinator; work not published.'}
    return {'task':None,'message':'No eligible unclaimed source-backed task for this focus.'}


def release(db, task_id, token):
    if type(task_id) is not int or not isinstance(token,str):
        raise ValueError('Invalid lease')
    token_digest=hashlib.sha256(token.encode()).hexdigest()
    with db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT lease_hash,status FROM catnap_tasks WHERE id=?',(task_id,)).fetchone()
        if not row or row['status']!='leased' or not row['lease_hash'] or not hmac.compare_digest(row['lease_hash'],token_digest):
            return {'released':False}
        db.execute('''UPDATE catnap_tasks SET status='queued',lease_hash=NULL,lease_expires=NULL,
             updated_at=? WHERE id=?''',(utcnow(),task_id))
        bump(db)
    return {'released':True}


def validate_lease(db, task_id, token, company_id, focus, digest):
    """Validate supplied lease; legacy direct submissions may omit the lease."""
    if task_id is None and token is None:
        return None
    if type(task_id) is not int or not isinstance(token,str):
        raise ValueError('Invalid task lease')
    row=db.execute('SELECT * FROM catnap_tasks WHERE id=?',(task_id,)).fetchone()
    encoded=hashlib.sha256(token.encode()).hexdigest()
    if not row or row['status']!='leased' or row['company_id']!=company_id or row['focus']!=focus or row['source_digest']!=digest or not row['lease_hash'] or not hmac.compare_digest(row['lease_hash'],encoded) or (row['lease_expires'] or 0)<int(time.time()):
        raise ValueError('Task lease is missing, expired or not owned by this session')
    return row['id']


def mark_task_complete(db, company_id, focus, digest):
    """Source digest isolates refreshes; previous work stays in the history."""
    db.execute('''INSERT OR IGNORE INTO catnap_tasks
        (company_id,focus,source_digest,method,status,updated_at)
        VALUES (?,?,?,?,'validated_unreviewed',?)''',(company_id,focus,digest,METHOD,utcnow()))
    db.execute('''UPDATE catnap_tasks SET status='validated_unreviewed',
        lease_hash=NULL,lease_expires=NULL,updated_at=?
        WHERE company_id=? AND focus=? AND source_digest=? AND method=?''',
        (utcnow(),company_id,focus,digest,METHOD))


def review_submission(db, submission_id, decision, note):
    if decision not in ('accept','reject'):
        raise ValueError('Decision must be accept or reject')
    if not isinstance(note,str) or not 10<=len(note.strip())<=1500:
        raise ValueError('A 10–1500 character review rationale is required')
    with db:
        row=db.execute('SELECT * FROM catnap_submissions WHERE id=?',(submission_id,)).fetchone()
        if not row or row['status']!='algorithmically_checked_pending_review':
            raise ValueError('Unknown compute submission or already reviewed')
        new_status='reviewed_algorithm_only' if decision=='accept' else 'reviewed_rejected'
        db.execute('UPDATE catnap_submissions SET status=? WHERE id=?',(new_status,submission_id))
        append_event(db,'compute_reviewed',{'submission_id':submission_id,'status':new_status,
                                           'review_note_digest':hashlib.sha256(note.strip().encode()).hexdigest()})
        bump(db)
    return {'submission_id':submission_id,'status':new_status,'published':False,
            'independently_witnessed':False}

ALLOWED_MODALITIES = {'value','obligation','prohibition','aspiration','target','strategy','commitment'}


def suggest_evidence(db, company_id, domain, modality, text, source_url):
    """Contributor suggestion: private pending inbox until operator-approved publication."""
    if not isinstance(company_id,str) or not db.execute('SELECT 1 FROM companies WHERE id=?',(company_id,)).fetchone():
        raise ValueError('Nominate the organization before suggesting evidence')
    if not isinstance(domain,str) or not re.fullmatch(r'[A-Za-z][A-Za-z &/-]{1,48}',domain):
        raise ValueError('Domain must contain 2–49 letters/spaces')
    if modality not in ALLOWED_MODALITIES:
        raise ValueError('Unsupported proposition modality')
    if not isinstance(text,str) or not 20<=len(text.strip())<=1800:
        raise ValueError('Evidence text must be 20–1800 characters')
    if not isinstance(source_url,str) or len(source_url)>1500:
        raise ValueError('Invalid source URL')
    url=urlparse(source_url)
    if url.scheme!='https' or not url.netloc or url.username or url.password or any(c.isspace() for c in source_url):
        raise ValueError('Provide a public HTTPS URL (no embedded credentials)')
    with db:
        db.execute('''INSERT INTO evidence_suggestions
            (company_id,domain,modality,text,source_url,submitted_at,status)
            VALUES(?,?,?,?,?,?,'pending_review')''',
            (company_id,domain.strip(),modality,text.strip(),source_url,utcnow()))
        sid=db.execute('SELECT last_insert_rowid()').fetchone()[0]
        append_event(db,'evidence_suggested',{'suggestion_id':sid,'company_id':company_id,
              'content_digest':hashlib.sha256((text.strip()+'\n'+source_url).encode()).hexdigest()})
        bump(db)
    return {'suggestion_id':sid,'status':'pending_review','public':False}


def suggestions(db, limit=150):
    return [dict(r) for r in db.execute('''SELECT * FROM evidence_suggestions
        WHERE status IN ('pending_review','approved','rejected') ORDER BY id DESC LIMIT ?''',(limit,))]


def review_evidence(db, suggestion_id, decision, note):
    if decision not in ('approve','reject'):
        raise ValueError('Decision must be approve or reject')
    if not isinstance(note,str) or not 10<=len(note.strip())<=1500:
        raise ValueError('A 10–1500 character review rationale is required')
    with db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT * FROM evidence_suggestions WHERE id=?',(suggestion_id,)).fetchone()
        if not row or row['status']!='pending_review':
            raise ValueError('Unknown suggestion or already reviewed')
        status='approved' if decision=='approve' else 'rejected'
        db.execute('''UPDATE evidence_suggestions SET status=?,review_note=?,reviewed_at=? WHERE id=?''',
                   (status,note.strip(),utcnow(),suggestion_id))
        append_event(db,'evidence_reviewed',{'suggestion_id':suggestion_id,'company_id':row['company_id'],'status':status,
                     'review_note_digest':hashlib.sha256(note.strip().encode()).hexdigest()})
        bump(db)
    return {'suggestion_id':suggestion_id,'status':status,'published':False}


def verify_company_identity(db, company_id, note):
    """Operator assertion of legal identity; not third-party independent attestation."""
    if not isinstance(note,str) or not 20<=len(note.strip())<=1500:
        raise ValueError('A 20–1500 character verification rationale is required')
    with db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT * FROM companies WHERE id=?',(company_id,)).fetchone()
        if not row:
            raise ValueError('Unknown company')
        if row['verified_identity']:
            return {'company_id':company_id,'verified_identity':True,'duplicate':True}
        db.execute('UPDATE companies SET verified_identity=1 WHERE id=?',(company_id,))
        append_event(db,'identity_operator_verified',{'company_id':company_id,
                      'rationale_digest':hashlib.sha256(note.strip().encode()).hexdigest()})
        bump(db)
    return {'company_id':company_id,'verified_identity':True,'operator_asserted':True}


def _candidate_evidence(db, company_id):
    public=[dict(r) for r in db.execute('''SELECT proposition_id,domain,text,source_url
           FROM propositions WHERE company_id=? ORDER BY proposition_id''',(company_id,))]
    staged=[dict(r) for r in db.execute('''SELECT id,domain,text,source_url FROM evidence_suggestions
           WHERE company_id=? AND status='approved' ORDER BY id''',(company_id,))]
    additions=[{'proposition_id':f'COMM-{r["id"]:08d}', 'domain':r['domain'],
                'text':r['text'],'source_url':r['source_url']} for r in staged]
    return sorted(public+additions,key=lambda r:r['proposition_id'])


def _validate_candidate(db, company_id):
    company=db.execute('SELECT verified_identity FROM companies WHERE id=?',(company_id,)).fetchone()
    if not company or not company['verified_identity']:
        raise ValueError('Publication requires operator-verified legal identity')
    rows=_candidate_evidence(db,company_id)
    if not rows:
        raise ValueError('Publication requires reviewed or existing source-linked propositions')
    for p in rows:
        url=urlparse(p['source_url'])
        if url.scheme not in ('https','http') or not url.netloc:
            raise ValueError('Source URL must be an absolute HTTP(S) URL')
    return rows
