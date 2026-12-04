"""Locally accepted, independently recalculated Catnap task submissions.

Algorithmic checks are not evidentiary or PPIP witness attestations. The result
never becomes a public assessment; it remains in an explicitly unreviewed inbox.
"""
import hashlib
import json
import math
import re
from collections import Counter
from .commons import utcnow
from .worker import FOCUS_DOMAINS
from .provenance import append_event

STOP = set('a an the for to into is are was were with and of by on from or as at in its their our be that this each all have has can will may they we do not it through which while'.split())


def init_submissions(db):
    db.execute('''CREATE TABLE IF NOT EXISTS catnap_submissions(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      company_id TEXT NOT NULL REFERENCES companies(id),
      focus TEXT NOT NULL,
      source_digest TEXT NOT NULL,
      method TEXT NOT NULL,
      submitted_at TEXT NOT NULL,
      result_digest TEXT NOT NULL,
      status TEXT NOT NULL,
      result_json TEXT NOT NULL,
      UNIQUE(company_id,focus,source_digest,method)
    )''')



def source_rows(db, company_id, focus):
    if focus not in FOCUS_DOMAINS:
        raise ValueError('Invalid focus')
    row = db.execute('SELECT stage FROM companies WHERE id=?', (company_id,)).fetchone()
    if not row or row['stage'] not in ('sources_collected', 'declarations_characterized'):
        raise ValueError('Organization is not eligible for compute')
    propositions = [dict(p) for p in db.execute('''SELECT proposition_id,domain,text,source_url
         FROM propositions WHERE company_id=? ORDER BY proposition_id''', (company_id,))]
    focus_domains = FOCUS_DOMAINS[focus]
    result = [p for p in propositions if not focus_domains or p['domain'] in focus_domains]
    if len(result) < 3:
        result = propositions
    if not 3 <= len(result) <= 250:
        raise ValueError('Tasks must have 3–250 source propositions')
    return result


def source_digest(rows):
    # Equivalent to JS array.map(p => [fields].join('\t')).join('\n')
    text = '\n'.join('\t'.join(str(p[k]) for k in ('proposition_id', 'domain', 'text', 'source_url')) for p in rows)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def tfidf_neighbors(rows):
    documents = []
    for p in rows:
        words = [w for w in re.findall(r'[a-z0-9]{2,}', p['text'].lower()) if w not in STOP]
        tokens = words + [words[i] + '_' + words[i+1] for i in range(len(words)-1)]
        documents.append(Counter(tokens))
    df = Counter()
    for doc in documents:
        for token in doc:
            df[token] += 1
    vectors = []
    for doc in documents:
        weights = {token:(1+math.log(count))*(math.log((1+len(rows))/(1+df[token]))+1)
                   for token,count in doc.items()}
        length = math.sqrt(sum(v*v for v in weights.values())) or 1
        vectors.append({k:v/length for k,v in weights.items()})
    result=[]
    for i,a in enumerate(vectors):
        hits=[]
        for j,b in enumerate(vectors):
            if i==j:
                continue
            small,big=(a,b) if len(a)<len(b) else (b,a)
            score=sum(v*big.get(k,0) for k,v in small.items())
            hits.append({'id':rows[j]['proposition_id'], 'cosine':round(score,6)})
        hits.sort(key=lambda r:(-r['cosine'],r['id']))
        result.append({'proposition_id':rows[i]['proposition_id'],'neighbors':hits[:3]})
    return result


def receive(db, data):
    if not isinstance(data, dict):
        raise ValueError('JSON object required')
    company_id=data.get('company_id')
    focus=data.get('focus')
    if not isinstance(company_id,str) or not 1<=len(company_id)<=128:
        raise ValueError('Invalid organization ID')
    rows=source_rows(db,company_id,focus)
    if data.get('method')!='browser_tfidf_bigram_cosine':
        raise ValueError('Unsupported worker algorithm')
    expected_source=source_digest(rows)
    if data.get('source_digest')!=expected_source:
        raise ValueError('Source digest does not match current public propositions')
    if data.get('n_propositions')!=len(rows) or data.get('comparisons')!=len(rows)*(len(rows)-1):
        raise ValueError('Invalid result dimensions')
    proposed=data.get('neighbors')
    if not isinstance(proposed,list) or len(proposed)!=len(rows):
        raise ValueError('Invalid neighbor table')
    verified=tfidf_neighbors(rows)
    for expect,received in zip(verified,proposed):
        if not isinstance(received,dict) or expect['proposition_id']!=received.get('proposition_id'):
            raise ValueError('Unexpected proposition IDs')
        got=received.get('neighbors')
        if not isinstance(got,list) or len(got)!=len(expect['neighbors']):
            raise ValueError('Neighbor list length mismatch')
        for right,test in zip(expect['neighbors'],got):
            if not isinstance(test,dict) or right['id']!=test.get('id') or type(test.get('cosine')) not in (int,float) or not math.isfinite(test['cosine']) or abs(right['cosine']-test['cosine'])>0.00001:
                raise ValueError('Neighbor computation did not match independent validation')
    # Never retain submitted arbitrary text. Store strictly normalized, checked fields.
    result={'company_id':company_id,'focus':focus,'method':data['method'], 'source_digest':expected_source,
            'n_propositions':len(rows),'comparisons':len(rows)*(len(rows)-1), 'neighbors':verified,
            'reviewed':False,'published':False,'independently_witnessed':False}
    normalized=json.dumps(result,sort_keys=True,separators=(',',':'))
    digest=hashlib.sha256(normalized.encode()).hexdigest()
    init_submissions(db)
    from .shared import validate_lease, mark_task_complete, bump
    # Recheck the authoritative corpus under the same writer reservation.
    with db:
        db.execute('BEGIN IMMEDIATE')
        if source_digest(source_rows(db,company_id,focus))!=expected_source:
            raise ValueError('Source corpus changed while computing; rerun on updated snapshot')
        validate_lease(db,data.get('task_id'),data.get('lease_token'),company_id,focus,expected_source)
        existing=db.execute('''SELECT id,status FROM catnap_submissions
             WHERE company_id=? AND focus=? AND source_digest=? AND method=?''',
             (company_id,focus,expected_source,data['method'])).fetchone()
        if existing:
            mark_task_complete(db,company_id,focus,expected_source)
            return {'accepted':True,'duplicate':True,'submission_id':existing['id'],
                    'status':existing['status'],'published':False,'independently_witnessed':False}
        db.execute('''INSERT INTO catnap_submissions
             (company_id,focus,source_digest,method,submitted_at,result_digest,status,result_json)
             VALUES (?,?,?,?,?,?,?,?)''',
             (company_id,focus,expected_source,data['method'],utcnow(),digest,
              'algorithmically_checked_pending_review',normalized))
        submission_id=db.execute('SELECT last_insert_rowid()').fetchone()[0]
        mark_task_complete(db,company_id,focus,expected_source)
        bump(db)
        append_event(db,'catnap_result_received',{'company_id':company_id,'focus':focus,
                                                    'result_digest':digest,'submission_id':submission_id})
    return {'accepted':True,'duplicate':False,'submission_id':submission_id,
            'status':'algorithmically_checked_pending_review',
            'published':False,'independently_witnessed':False}


def inbox(db):
    init_submissions(db)
    return [dict(r) for r in db.execute('''SELECT id,company_id,focus,submitted_at,method,status,result_digest
                                            FROM catnap_submissions ORDER BY id DESC LIMIT 100''')]
