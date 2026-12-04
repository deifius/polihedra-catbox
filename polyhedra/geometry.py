"""Server-owned, reproducible *lexical* geometry for two independent evidence tiers.

No Catnap consent is required: this is coordinator work on the server, not a
visitor's machine.  The output is a geometry aid, never a behavioral verdict.
Only attributed/publicly acquired excerpts are visible in the provisional tier.
"""
from __future__ import annotations

from collections import Counter
from contextlib import closing
import hashlib
import json
import math
import re

from .commons import connect, utcnow
from .provenance import append_event
from .shared import bump

METHOD = 'tfidf_centered_cosine_kernel_pca_v1'
STOP = frozenset(('the a an and or to in of for on with as at by is are was were be been being '
                  'it its their our we you your this that these those from into about can will shall '
                  'has have had does do not no some all who which when where how what more most').split())
MAX_ITEMS = 48


def init_geometry(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS geometry_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT, company_id TEXT NOT NULL REFERENCES companies(id),
        tier TEXT NOT NULL, input_digest TEXT NOT NULL, method TEXT NOT NULL,
        status TEXT NOT NULL, computed_at TEXT NOT NULL, payload_json TEXT NOT NULL,
        UNIQUE (company_id,tier,input_digest,method)
      );
      CREATE TABLE IF NOT EXISTS geometry_snapshots (
        company_id TEXT NOT NULL REFERENCES companies(id),
        tier TEXT NOT NULL CHECK (tier IN ('reviewed','provisional')),
        input_digest TEXT NOT NULL, method TEXT NOT NULL,
        status TEXT NOT NULL, computed_at TEXT NOT NULL, payload_json TEXT NOT NULL,
        PRIMARY KEY (company_id,tier)
      );
    ''')
    db.commit()


def _read_rows(db, company_id, tier):
    reviewed = [dict(r) for r in db.execute('''
      SELECT p.proposition_id AS id, p.domain, p.text, p.source_url,
             'operator_reviewed' AS confidence
        FROM propositions p WHERE p.company_id=? AND EXISTS (
          SELECT 1 FROM version_propositions vp JOIN versions v
          ON v.company_id=vp.company_id AND v.version=vp.version
          WHERE v.reviewed=1 AND vp.company_id=p.company_id
            AND vp.proposition_id=p.proposition_id
        ) ORDER BY p.proposition_id LIMIT ?''', (company_id,MAX_ITEMS))]
    if tier=='reviewed':
        return reviewed
    selected={(r['text'],r['source_url']) for r in reviewed}
    legacy = [dict(r) for r in db.execute('''
      SELECT p.proposition_id AS id,p.domain,p.text,p.source_url,
             'preliminary_baseline' AS confidence
        FROM propositions p WHERE p.company_id=? AND NOT EXISTS (
          SELECT 1 FROM version_propositions vp JOIN versions v
          ON v.company_id=vp.company_id AND v.version=vp.version
          WHERE v.reviewed=1 AND vp.company_id=p.company_id
            AND vp.proposition_id=p.proposition_id
        ) ORDER BY p.proposition_id LIMIT ?''',(company_id,MAX_ITEMS))]
    selected.update((r['text'],r['source_url']) for r in legacy)
    acquired=[]
    for r in db.execute('''
      SELECT e.id,e.exact_text,s.url FROM acquisition_excerpts e
        JOIN acquired_sources s ON s.id=e.source_id
        JOIN acquisition_jobs j ON j.id=s.job_id
        WHERE j.company_id=? AND (e.status='pending_review' OR
          (e.status='sent_to_source_review' AND EXISTS (
             SELECT 1 FROM evidence_suggestions es WHERE es.company_id=j.company_id
               AND es.text=e.exact_text AND es.source_url=s.url AND es.status IN ('pending_review','approved','published')
          )))
        ORDER BY e.id DESC LIMIT ?''', (company_id,MAX_ITEMS*2)):
        if (r['exact_text'],r['url']) in selected:continue
        acquired.append({'id':f'ACQ-{r["id"]:08d}','domain':'Unclassified',
                         'text':r['exact_text'],'source_url':r['url'],
                         'confidence':'unreviewed_source_excerpt'})
        selected.add((r['exact_text'],r['url']))
        if len(acquired)>=MAX_ITEMS//2:break
    return (legacy[:MAX_ITEMS-len(acquired)]+list(reversed(acquired)))[:MAX_ITEMS]


def input_rows(db, company_id, tier):
    if tier not in ('reviewed','provisional'):raise ValueError('Invalid geometry tier')
    return _read_rows(db, company_id, tier)


def _digest(rows):
    return hashlib.sha256(json.dumps(rows,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def _lexical_projection(rows):
    if len(rows)<3:return {'status':'insufficient_data','reason':'Three source-linked passages required'}
    docs=[]
    for item in rows:
        tokens=[t for t in re.findall(r'[a-z][a-z0-9]{2,}', item['text'].lower()) if t not in STOP]
        grams=tokens+[a+'_'+b for a,b in zip(tokens,tokens[1:])]
        docs.append(Counter(grams))
    df=Counter(word for d in docs for word in d)
    if len(df)<2:return {'status':'insufficient_vocabulary','reason':'Not enough distinct lexical features'}
    n=len(rows)
    weighted=[]
    for d in docs:
        v={w:count*(1+math.log((n+1)/(df[w]+1))) for w,count in d.items()}
        length=math.sqrt(sum(x*x for x in v.values()))
        weighted.append({w:x/length for w,x in v.items()} if length else {})
    gram=[[0.0]*n for _ in range(n)]
    for i in range(n):
        for j in range(i,n):
            a,b=weighted[i],weighted[j]
            if len(a)>len(b):a,b=b,a
            val=sum(value*b.get(w,0) for w,value in a.items())
            gram[i][j]=gram[j][i]=val
    means=[sum(row)/n for row in gram]
    grand=sum(means)/n
    centered=[[gram[i][j]-means[i]-means[j]+grand for j in range(n)] for i in range(n)]
    trace=max(sum(centered[i][i] for i in range(n)),1e-12)
    vectors=[];eigen=[]
    def orthogonal(v):
        for old in vectors:
            p=sum(a*b for a,b in zip(v,old))
            v=[a-p*b for a,b in zip(v,old)]
        norm=math.sqrt(sum(x*x for x in v))
        return [x/norm for x in v] if norm>1e-12 else None
    for axis in range(3):
        v=orthogonal([math.sin((i+1)*(axis+2)*.733)+math.cos((i+1)*(axis+1)*1.317) for i in range(n)])
        if v is None:break
        for _ in range(180):
            nxt=[sum(centered[i][j]*v[j] for j in range(n)) for i in range(n)]
            nvec=orthogonal(nxt)
            if nvec is None:break
            # Normalize orientation to avoid accidental sign flips.
            if sum(x*y for x,y in zip(v,nvec))<0:nvec=[-x for x in nvec]
            delta=sum((x-y)**2 for x,y in zip(v,nvec))
            v=nvec
            if delta<1e-15:break
        lam=max(0.0,sum(v[i]*sum(centered[i][j]*v[j] for j in range(n)) for i in range(n)))
        if lam<trace*1e-7:break
        vectors.append(v);eigen.append(lam)
    coords=[]
    for i in range(n):
        coords.append([round(v[i]*math.sqrt(lam),8) for v,lam in zip(vectors,eigen)]+[0.0]*(3-len(vectors)))
    rank=len(vectors)
    return {'status':'ready','method':METHOD,'rank_estimate':rank,
            'explained_variance_ratio':[round(x/trace,6) for x in eigen],
            'points':[{'id':row['id'],'domain':row['domain'],'coords':coords[i],
                       'confidence':row['confidence']} for i,row in enumerate(rows)],
            'edges':[], 'geometry_status':('3D lexical point cloud' if rank>=3 else 'rank-deficient lexical point cloud'),
            'warning':'Exploratory TF-IDF cosine projection only; never a behavioral, corruption, or hypocrisy assessment.'}


def get_geometry(db, company_id, tier):
    row=db.execute('SELECT status,payload_json FROM geometry_snapshots WHERE company_id=? AND tier=?',
                   (company_id,tier)).fetchone()
    if not row or row['status']!='ready':return None
    try:return json.loads(row['payload_json'])
    except (ValueError,TypeError):return None


def geometry_status(db, company_id):
    """Safe public status: no raw source bytes or pending user submissions."""
    rows=db.execute('SELECT tier,method,status,computed_at,payload_json FROM geometry_snapshots WHERE company_id=?',(company_id,)).fetchall()
    out={tier:{'state':'queued','reason':'Waiting for server geometry coordinator'} for tier in ('reviewed','provisional')}
    for r in rows:
        model=json.loads(r['payload_json'])
        out[r['tier']]={'state':r['status'],'method':r['method'],'computed_at':r['computed_at'],
                         'reason':model.get('reason',model.get('warning',''))[:240],
                         'point_count':len(model.get('points',[])),
                         'rank_estimate':model.get('rank_estimate')}
    return out


def tick(db_path):
    """Recompute at most one changed tier per tick, keeping HTTP reads inexpensive."""
    with closing(connect(db_path)) as db:
        for company in db.execute('SELECT id FROM companies ORDER BY id').fetchall():
            for tier in ('reviewed','provisional'):
                rows=input_rows(db,company['id'],tier)
                digest=_digest(rows)
                old=db.execute('SELECT input_digest,method FROM geometry_snapshots WHERE company_id=? AND tier=?',
                               (company['id'],tier)).fetchone()
                if old and old['input_digest']==digest and old['method']==METHOD:continue
                model=_lexical_projection(rows)
                with db:
                    db.execute('''INSERT OR IGNORE INTO geometry_history(company_id,tier,input_digest,method,status,computed_at,payload_json)
                      VALUES(?,?,?,?,?,?,?)''',
                      (company['id'],tier,digest,METHOD,model['status'],utcnow(),json.dumps(model)))
                    db.execute('''INSERT INTO geometry_snapshots(company_id,tier,input_digest,method,status,computed_at,payload_json)
                      VALUES(?,?,?,?,?,?,?) ON CONFLICT(company_id,tier) DO UPDATE SET
                      input_digest=excluded.input_digest,method=excluded.method,status=excluded.status,
                      computed_at=excluded.computed_at,payload_json=excluded.payload_json''',
                      (company['id'],tier,digest,METHOD,model['status'],utcnow(),json.dumps(model)))
                    append_event(db,'geometry_computed',{'company_id':company['id'],'tier':tier,'input_digest':digest,
                                                           'method':METHOD,'status':model['status']})
                    bump(db)
                return {'company_id':company['id'],'tier':tier,'status':model['status']}
    from .observed import observation_geometry_tick
    return observation_geometry_tick(db_path)


def run_coordinator(db_path,stop_event,interval=3):
    while not stop_event.is_set():
        try:tick(db_path)
        except Exception as exc:print('Geometry coordinator error:',type(exc).__name__,str(exc)[:120],flush=True)
        stop_event.wait(interval)
