"""v0.7: independent reporting DISCOVERY and preliminary source-attributed action passages.

A news headline is a lead, not an action. An attributed paragraph is a
REPORT of an action, not proof the action happened. Reviewed reporting means
that an operator verified source attribution, not the truth of allegations.
No corruption/capture/hypocrisy metrics are calculated here.
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urlencode
import hashlib
import json
import os
import re
import ssl
import threading

from .commons import connect, utcnow
from .provenance import append_event
from .shared import bump
from .geometry import _lexical_projection, _digest, METHOD, MAX_ITEMS
from .acquisition import validate_url, ContentExtractor, passage_segments

GDELT = 'https://api.gdeltproject.org/api/v2/doc/doc'
WIKIDATA = 'https://www.wikidata.org/w/api.php'
WIKIPEDIA = 'https://en.wikipedia.org/w/api.php'
MAX_ARTICLES = 6  # Bounded additional candidates when early publishers have unusable pages
MAX_LEADS_PER_JOB = 18
ACTION = re.compile(r'\b(announc(?:ed|es)|acquir(?:ed|es)|merg(?:ed|es)|filed|sued|fined|settled|'
                    r'invest(?:ed|s)|launch(?:ed|es)|recalled|clos(?:ed|es)|open(?:ed|s)|'
                    r'laid\s+off|hired|sold|purchased|awarded|approved|investigat(?:ed|es)|'
                    r'regulat(?:ed|es)|charg(?:ed|es)|ordered|penali[sz]ed|contract(?:ed|s)|'
                    r'report(?:ed|s)|disclos(?:ed|es)|resign(?:ed|s)|expand(?:ed|s)|'
                    r'reduc(?:ed|es)|cut|shutdown|suspended)\b', re.I)
ALLEGATION = re.compile(r'\b(alleg(?:ed|es|ation)|accus(?:ed|es|ation)|sued|lawsuit|'
                       r'investigat(?:ed|ion)|charged|suspect(?:ed)?|claims?)\b', re.I)
LEGAL_SUFFIX = re.compile(r'\s+(?:corporation|corp\.?|inc\.?|ltd\.?|llc|plc|oyj|group)$',re.I)


def init_observed(db):
    db.executescript('''
    CREATE TABLE IF NOT EXISTS observed_jobs(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      company_id TEXT NOT NULL REFERENCES companies(id), cycle TEXT NOT NULL,
      state TEXT NOT NULL DEFAULT 'queued' CHECK(state IN ('queued','running','completed','partial','failed')),
      priority INTEGER NOT NULL DEFAULT 3, attempts INTEGER NOT NULL DEFAULT 0,
      created_at TEXT NOT NULL, updated_at TEXT NOT NULL, summary TEXT NOT NULL DEFAULT '',
      UNIQUE(company_id,cycle)
    );
    CREATE INDEX IF NOT EXISTS idx_observed_jobs ON observed_jobs(state,priority,id);
    CREATE TABLE IF NOT EXISTS observed_leads(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      company_id TEXT NOT NULL REFERENCES companies(id), job_id INTEGER NOT NULL REFERENCES observed_jobs(id),
      article_url TEXT NOT NULL, publisher TEXT NOT NULL, title TEXT NOT NULL,
      headline_fingerprint TEXT NOT NULL, seen_at TEXT NOT NULL DEFAULT '', discovered_at TEXT NOT NULL,
      source_kind TEXT NOT NULL, source_sha256 TEXT NOT NULL DEFAULT '',
      exact_passage TEXT NOT NULL DEFAULT '', passage_sha256 TEXT NOT NULL DEFAULT '',
      status TEXT NOT NULL DEFAULT 'discovered' CHECK(status IN ('discovered','unreviewed','report_reviewed','rejected')),
      classification TEXT NOT NULL DEFAULT 'unclassified', fetch_note TEXT NOT NULL DEFAULT '',
      review_note TEXT NOT NULL DEFAULT '', reviewed_at TEXT NOT NULL DEFAULT '',
      UNIQUE(company_id,article_url)
    );
    CREATE INDEX IF NOT EXISTS idx_observed_leads ON observed_leads(company_id,status,id);
    CREATE TABLE IF NOT EXISTS observed_context(
      company_id TEXT NOT NULL REFERENCES companies(id), url TEXT NOT NULL,
      label TEXT NOT NULL, source TEXT NOT NULL, discovered_at TEXT NOT NULL,
      PRIMARY KEY(company_id,url)
    );
    CREATE TABLE IF NOT EXISTS observed_geometry(
      company_id TEXT PRIMARY KEY REFERENCES companies(id), input_digest TEXT NOT NULL,
      method TEXT NOT NULL, status TEXT NOT NULL, computed_at TEXT NOT NULL, payload_json TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS observed_geometry_history(
      id INTEGER PRIMARY KEY AUTOINCREMENT,company_id TEXT NOT NULL REFERENCES companies(id),
      input_digest TEXT NOT NULL,method TEXT NOT NULL,status TEXT NOT NULL,
      computed_at TEXT NOT NULL,payload_json TEXT NOT NULL,
      UNIQUE(company_id,input_digest,method)
    );
    ''')
    if 'requested_by_user_id' not in [x[1] for x in db.execute('PRAGMA table_info(observed_jobs)')]:
        db.execute('ALTER TABLE observed_jobs ADD COLUMN requested_by_user_id TEXT')
    db.commit()


def cycle_now():
    now=datetime.now(timezone.utc)
    yr,wk,_=now.isocalendar()
    return f'{yr}-W{wk:02d}'


def queue_observed(db, company_id, priority=3, cycle=None, retry=False, requested_by_user_id=None):
    if type(priority) is not int or not 1<=priority<=5:
        raise ValueError('Priority must be an integer from 1 to 5')
    if not isinstance(company_id,str) or not db.execute('SELECT 1 FROM companies WHERE id=?',(company_id,)).fetchone():
        raise ValueError('Unknown organization')
    cycle = cycle or cycle_now()
    if not re.fullmatch(r'\d{4}-W\d{2}',cycle):raise ValueError('Invalid observation cycle')
    with db:
        db.execute('BEGIN IMMEDIATE')
        existing=db.execute('SELECT id,state FROM observed_jobs WHERE company_id=? AND cycle=?',(company_id,cycle)).fetchone()
        if existing:
            db.execute('UPDATE observed_jobs SET priority=MAX(priority,?) WHERE id=?',(priority,existing['id']))
            jid,state,created=existing['id'],existing['state'],False
            if retry and state in ('partial','failed'):
                attempts=db.execute('SELECT attempts FROM observed_jobs WHERE id=?',(jid,)).fetchone()[0]
                if attempts>=2:raise ValueError('Weekly acquisition retry limit reached; try a future research cycle')
                db.execute("UPDATE observed_jobs SET state='queued',summary='Operator requested bounded retry',updated_at=? WHERE id=?",
                           (utcnow(),jid))
                append_event(db,'observed_research_retried',{'company_id':company_id,'job_id':jid})
                bump(db)
                state='queued'
        else:
            cursor=db.execute('INSERT INTO observed_jobs(company_id,cycle,priority,created_at,updated_at,requested_by_user_id) VALUES (?,?,?,?,?,?)',
                              (company_id,cycle,priority,utcnow(),utcnow(),requested_by_user_id))
            jid,state,created=cursor.lastrowid,'queued',True
        if created:
            append_event(db,'observed_research_queued',{'company_id':company_id,'job_id':jid,'cycle':cycle})
            bump(db)
    return {'job_id':jid,'state':state,'queued_new':created,'requires_catnap':False,
            'message':'Independent reporting discovery queued; candidate reports are not verified actions.'}


def bootstrap_observed(db):
    count=0
    for company in db.execute('SELECT id FROM companies ORDER BY id').fetchall():
        if queue_observed(db,company['id'],2)['queued_new']:count+=1
    return count


def public_jobs(db, company_id=None):
    where='WHERE j.company_id=?' if company_id else ''
    values=(company_id,) if company_id else ()
    results=[]
    for row in db.execute(f'''SELECT j.id,j.company_id,j.cycle,j.priority,j.state,j.attempts,j.summary,
       j.created_at,j.updated_at,
       (SELECT COUNT(*) FROM observed_leads l WHERE l.job_id=j.id) AS leads,
       (SELECT COUNT(*) FROM observed_leads l WHERE l.job_id=j.id AND l.exact_passage!='' AND l.status!='rejected') AS source_passages
       FROM observed_jobs j {where} ORDER BY j.id DESC LIMIT 100''', values):
        item=dict(row)
        yr,week=map(int,item['cycle'].split('-W'))
        item['next_cycle_date']=(datetime.fromisocalendar(yr,week,1)+timedelta(days=7)).date().isoformat()
        item['retry_exhausted']=item['attempts']>=2 and item['state'] in ('partial','failed')
        item['can_retry']=item['attempts']<2 and item['state'] in ('partial','failed')
        results.append(item)
    return results


def _canonical_subject(name):
    return LEGAL_SUFFIX.sub('',name.strip()).strip()


def _mentions_subject(text,name):
    subject=_canonical_subject(name)
    if len(subject)<4:return False
    return bool(re.search(r'(?<!\w)'+re.escape(subject)+r'(?!\w)',text,re.I))


def _head_key(title):
    normalized=' '.join(re.findall(r'[a-z0-9]+',title.lower()))
    return hashlib.sha256(normalized.encode()).hexdigest()


def _clean_text(value,limit):
    return re.sub(r'\s+',' ',str(value or '')).strip()[:limit]


class Paragraphs(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip=0;self.depth=0;self.content=[];self.blocks=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style','nav','footer','form','noscript','svg'):
            self.skip+=1
        if not self.skip and tag in ('p','li','blockquote'):
            if not self.depth:self.content=[]
            self.depth+=1
    def handle_endtag(self,tag):
        if tag in ('script','style','nav','footer','form','noscript','svg'):
            self.skip=max(0,self.skip-1)
        if not self.skip and tag in ('p','li','blockquote') and self.depth:
            self.depth-=1
            if not self.depth:
                block=_clean_text(''.join(self.content),1200)
                if block:self.blocks.append(block)
    def handle_data(self,data):
        if self.depth and not self.skip:self.content.append(data)


def extract_reported_passage(body,kind,company_name,headline=''):
    """Find candidate publisher text; headline attribution is CONTEXT, not proof.

    Company aliases within short body paragraphs are only permitted when the
    fetched article's discovery headline names the entity and the paragraph
    itself explicitly says 'the company' or 'the firm' and describes an action.
    Such reports remain provisional, never independently verified behavior.
    """
    if kind not in ('text/html','application/xhtml+xml','text/plain'):return ''
    text=body.decode('utf-8','replace')
    if kind=='text/plain':blocks=re.split(r'\n\s*\n',text)
    else:
        parser=ContentExtractor();parser.feed(text);parser.close();blocks=parser.blocks
    contextual=_mentions_subject(headline,company_name)
    for raw in blocks[:1600]:
        for passage in passage_segments(raw):
            if not 75<=len(passage)<=1100 or not ACTION.search(passage):continue
            if _mentions_subject(passage,company_name):return passage
            if contextual and re.search(r'\bthe (?:company|firm|corporation|business)\b',passage,re.I):
                return passage
    return ''


def _store_lead(db,job,article):
    url=article.get('url','')
    try: host=validate_url(url)
    except ValueError:return None
    title=_clean_text(article.get('title'),300)
    if not title or not _mentions_subject(title,job['name']):return None
    with db:
        cursor=db.execute('''INSERT OR IGNORE INTO observed_leads
          (company_id,job_id,article_url,publisher,title,headline_fingerprint,seen_at,discovered_at,source_kind)
          VALUES(?,?,?,?,?,?,?,?,?)''', (job['company_id'],job['id'],url,host,title,_head_key(title),
                                         _clean_text(article.get('seendate'),40),utcnow(),'gdelt_news_discovery'))
        row=db.execute('SELECT id FROM observed_leads WHERE company_id=? AND article_url=?', (job['company_id'],url)).fetchone()
        if cursor.rowcount:
            append_event(db,'observed_news_lead_discovered',{'lead_id':row['id'],'company_id':job['company_id'],
                'url_digest':hashlib.sha256(url.encode()).hexdigest(),'headline_digest':_head_key(title)})
            bump(db)
    return row['id']


def _store_passage(db,lead_id,content,kind,name,folder):
    lead=db.execute('SELECT title FROM observed_leads WHERE id=?',(lead_id,)).fetchone()
    passage=extract_reported_passage(content,kind,name,lead['title'] if lead else '')
    if not passage:
        with db:
            db.execute("UPDATE observed_leads SET fetch_note=? WHERE id=? AND status='discovered'",
                       ('Fetched original publisher page, but no qualifying report passage was extracted',lead_id))
        return False
    digest=hashlib.sha256(content).hexdigest()
    folder=Path(folder)/'observation-blobs';folder.mkdir(parents=True,exist_ok=True)
    dest=folder/(digest+'.bin')
    if not dest.exists():
        temp=folder/f'.{digest}.{os.getpid()}.tmp'
        with os.fdopen(os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as f:f.write(content)
        os.replace(temp,dest)
    with db:
        old=db.execute('SELECT status FROM observed_leads WHERE id=?',(lead_id,)).fetchone()
        if not old or old['status']=='rejected':return False
        classification='reported_allegation' if ALLEGATION.search(passage) else 'reported_action_candidate'
        db.execute('''UPDATE observed_leads SET source_sha256=?,passage_sha256=?,exact_passage=?,
            status='unreviewed',classification=?,fetch_note='' WHERE id=?''',
            (digest,hashlib.sha256(passage.encode()).hexdigest(),passage,classification,lead_id))
        append_event(db,'reported_passage_acquired',{'lead_id':lead_id,'document_sha256':digest,
            'passage_sha256':hashlib.sha256(passage.encode()).hexdigest(),'classification':classification})
        bump(db)
    return True


def observed_progress(db_path,job_id,stage):
    """Persist meaningful progress rather than showing an unchanging RUNNING state."""
    with closing(connect(db_path)) as db:
        with db:
            db.execute("UPDATE observed_jobs SET summary=?,updated_at=? WHERE id=? AND state='running'",
                       (stage[:450],utcnow(),job_id))
            bump(db)

def process_observed_job(db_path,job,fetcher):
    """Use GDELT as discovery, Wikipedia/Wikidata only as identity context.

    The original publisher must be fetched with the same HTTPS/robots/IP
    protections as any first-party source; we never treat GDELT titles as facts.
    """
    subject=_canonical_subject(job['name'])
    errors=[];discovered=[];passages=0
    observed_progress(db_path,job['id'],'Stage 1/4: querying GDELT news discovery')
    query='"'+subject.replace('"','')[:90]+'"'
    gdelt_url=GDELT+'?'+urlencode({'query':query,'mode':'artlist','format':'json',
                                        'maxrecords':MAX_LEADS_PER_JOB,'timespan':'3months','sort':'DateDesc'})
    try:
        raw,_,kind=fetcher.fetch(gdelt_url)
        if kind!='application/json':raise ValueError('GDELT response was not JSON')
        data=json.loads(raw)
        if not isinstance(data,dict) or not isinstance(data.get('articles',[]),list):
            raise ValueError('Malformed GDELT article list')
        for article in data.get('articles',[])[:MAX_LEADS_PER_JOB]:
            if not isinstance(article,dict):continue
            with closing(connect(db_path)) as db:
                lead=_store_lead(db,job,article)
                if lead and lead not in discovered:discovered.append(lead)
    except (ValueError,KeyError,TypeError,UnicodeError,OSError,TimeoutError,ssl.SSLError) as exc:
        errors.append('GDELT discovery: '+str(exc)[:110])
    observed_progress(db_path,job['id'],f'Stage 2/4: {len(discovered)} article leads; checking Wikidata identity context')
    # Wikidata is contextual entity discovery only, not evidence of company behavior.
    wiki_url=WIKIDATA+'?'+urlencode({'action':'wbsearchentities','search':subject[:80],
                                           'language':'en','type':'item','limit':3,'format':'json'})
    try:
        raw,_,kind=fetcher.fetch(wiki_url)
        if kind!='application/json':raise ValueError('Wikidata response was not JSON')
        data=json.loads(raw)
        for entity in data.get('search',[])[:3]:
            if not isinstance(entity,dict):continue
            label=_clean_text(entity.get('label'),200)
            qid=entity.get('id','')
            if not re.fullmatch(r'Q\d{1,12}',str(qid)):continue
            if label.casefold()!=job['name'].casefold() and label.casefold()!=subject.casefold():continue
            url='https://www.wikidata.org/wiki/'+qid
            with closing(connect(db_path)) as db:
                with db:
                    db.execute('INSERT OR IGNORE INTO observed_context VALUES (?,?,?,?,?)',
                               (job['company_id'],url,label,'wikidata_search_unverified_entity_match',utcnow()))
    except (ValueError,TypeError,UnicodeError,OSError,TimeoutError,ssl.SSLError) as exc:
        errors.append('Wikidata context: '+str(exc)[:100])
    observed_progress(db_path,job['id'],'Stage 3/4: checking Wikipedia identity context')
    # Wikipedia is another publicly attributed context lead. Its summaries
    # are intentionally NOT ingested as behavioral evidence.
    wikipedia_url=WIKIPEDIA+'?'+urlencode({'action':'query','generator':'search',
         'gsrsearch':subject[:80],'gsrlimit':3,'prop':'info','inprop':'url','format':'json'})
    try:
        raw,_,kind=fetcher.fetch(wikipedia_url)
        if kind!='application/json':raise ValueError('Wikipedia response was not JSON')
        data=json.loads(raw)
        pages=data.get('query',{}).get('pages',{}) if isinstance(data,dict) else {}
        for page in list(pages.values())[:3]:
            if not isinstance(page,dict):continue
            title=_clean_text(page.get('title'),200)
            if title.casefold() not in (subject.casefold(),job['name'].casefold()):continue
            link=page.get('fullurl','')
            if validate_url(link)!='en.wikipedia.org':continue
            with closing(connect(db_path)) as db:
                with db:
                    db.execute('INSERT OR IGNORE INTO observed_context VALUES (?,?,?,?,?)',
                               (job['company_id'],link,title,'wikipedia_search_unverified_entity_match',utcnow()))
    except (ValueError,TypeError,UnicodeError,OSError,TimeoutError,ssl.SSLError) as exc:
        errors.append('Wikipedia context: '+str(exc)[:100])
    seen_fingerprints=set()
    for index,ident in enumerate(discovered[:MAX_ARTICLES],1):
        observed_progress(db_path,job['id'],f'Stage 4/4: examining publisher {index}/{min(len(discovered),MAX_ARTICLES)}; {passages} sourced passages')
        with closing(connect(db_path)) as db:
            r=db.execute('SELECT * FROM observed_leads WHERE id=?',(ident,)).fetchone()
            if not r or r['status']!='discovered':continue
            if r['headline_fingerprint'] in seen_fingerprints:continue
            seen_fingerprints.add(r['headline_fingerprint'])
            url=r['article_url']
        try:
            raw,_,kind=fetcher.fetch(url)
            with closing(connect(db_path)) as db:
                if _store_passage(db,ident,raw,kind,job['name'],Path(db_path).parent):passages+=1
        except (ValueError,OSError,TimeoutError,ssl.SSLError) as exc:
            with closing(connect(db_path)) as db:
                with db:db.execute('UPDATE observed_leads SET fetch_note=? WHERE id=? AND status=\'discovered\'',
                                   (str(exc)[:180],ident))
            errors.append('Publisher access: '+str(exc)[:85])
    with closing(connect(db_path)) as db:
        summary=f'{len(discovered)} news leads; {passages} original publisher passages. '
        if errors:summary+='; '.join(errors[:2])
        else:summary+='All passages are reports, not independently established acts.'
        state='completed' if passages else 'partial' if discovered else 'failed'
        with db:
            db.execute('UPDATE observed_jobs SET state=?,summary=?,updated_at=? WHERE id=?',
                       (state,summary[:450],utcnow(),job['id']))
            append_event(db,'observed_discovery_completed',{'job_id':job['id'],'company_id':job['company_id'],
                'lead_count':len(discovered),'passages':passages,'state':state})
            bump(db)
    return {'job_id':job['id'],'state':state,'leads':len(discovered),'passages':passages}


def claim_observed(db):
    with db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('''SELECT j.*,c.name,c.ticker FROM observed_jobs j JOIN companies c ON c.id=j.company_id
            WHERE (j.state='queued' OR (j.state='running' AND unixepoch(j.updated_at)<unixepoch('now')-1200))
            AND j.attempts<2 ORDER BY j.priority DESC,j.id LIMIT 1''').fetchone()
        if not row:return None
        db.execute('UPDATE observed_jobs SET state=\'running\',attempts=attempts+1,updated_at=? WHERE id=?',
                   (utcnow(),row['id']))
        bump(db)
        return dict(row)


def observed_tick(db_path,fetcher):
    with closing(connect(db_path)) as db:job=claim_observed(db)
    if not job:return None
    from .telemetry import attributed
    try:
        with attributed(job.get('requested_by_user_id') or 'system','reporting'):
            return process_observed_job(db_path,job,fetcher)
    except Exception as exc:
        with closing(connect(db_path)) as db:
            with db:
                db.execute('UPDATE observed_jobs SET state=\'failed\',summary=?,updated_at=? WHERE id=?',
                           ('Observer error: '+type(exc).__name__,utcnow(),job['id']))
                bump(db)
        raise


def observed_coordinator(db_path,fetcher,stop_event,interval=8):
    last_cycle=None
    while not stop_event.is_set():
        try:
            cycle=cycle_now()
            if cycle!=last_cycle:
                with closing(connect(db_path)) as db:bootstrap_observed(db)
                last_cycle=cycle
            observed_tick(db_path,fetcher)
        except Exception as exc:print('Observed Actions coordinator error:',type(exc).__name__,str(exc)[:120],flush=True)
        stop_event.wait(interval)


def public_observations(db, company_id, limit=25):
    if type(limit) is not int or not 1<=limit<=100:raise ValueError('Invalid limit')
    # One row per syndicated headline fingerprint, so duplicated headlines are
    # not mistaken for corroboration. Only fetched primary publisher passages
    # are characterized as source-based reporting; other items remain leads.
    rows=db.execute('''SELECT id,article_url,publisher,title,headline_fingerprint,seen_at,discovered_at,
        status,classification,exact_passage,passage_sha256,source_sha256,fetch_note
        FROM observed_leads WHERE company_id=? AND status!='rejected'
        ORDER BY CASE WHEN exact_passage!='' THEN 0 ELSE 1 END, id DESC''',(company_id,)).fetchall()
    results=[];seen=set()
    for row in rows:
        if row['headline_fingerprint'] in seen:continue
        seen.add(row['headline_fingerprint'])
        preview=dict(row)
        preview['exact_passage']=preview['exact_passage'][:600] if preview['exact_passage'] else ''
        preview['evidence_label']='SOURCE-ATTRIBUTED REPORT / NOT ESTABLISHED ACTION' if preview['exact_passage'] else 'NEWS SEARCH LEAD ONLY'
        preview['seen_at_label']='GDELT indexed / not necessarily the event date'
        results.append(preview)
        if len(results)>=limit:break
    return results


def report_rows(db,company_id):
    results=[];seen=set()
    for r in db.execute('''SELECT id,title,exact_passage,article_url,publisher,headline_fingerprint,status
       FROM observed_leads WHERE company_id=? AND status IN ('unreviewed','report_reviewed')
       AND exact_passage!='' ORDER BY id DESC LIMIT 150''',(company_id,)):
        if r['headline_fingerprint'] in seen:continue
        seen.add(r['headline_fingerprint'])
        results.append({'id':f'NEWS-{r["id"]:08d}','domain':'Reported action / not verified',
            'text':r['exact_passage'],'source_url':r['article_url'],
            'confidence':'operator_checked_attribution' if r['status']=='report_reviewed' else 'unreviewed_reporting'})
        if len(results)>=MAX_ITEMS:break
    return list(reversed(results))


def observation_geometry_tick(db_path):
    with closing(connect(db_path)) as db:
        for row in db.execute('SELECT id FROM companies ORDER BY id').fetchall():
            company_id=row['id'];items=report_rows(db,company_id);digest=_digest(items)
            old=db.execute('SELECT input_digest,method FROM observed_geometry WHERE company_id=?',(company_id,)).fetchone()
            if old and old['input_digest']==digest and old['method']==METHOD:continue
            model=_lexical_projection(items)
            with db:
                payload=json.dumps(model)
                db.execute('''INSERT OR IGNORE INTO observed_geometry_history
                   (company_id,input_digest,method,status,computed_at,payload_json) VALUES(?,?,?,?,?,?)''',
                   (company_id,digest,METHOD,model['status'],utcnow(),payload))
                db.execute('''INSERT INTO observed_geometry(company_id,input_digest,method,status,computed_at,payload_json)
                  VALUES(?,?,?,?,?,?) ON CONFLICT(company_id) DO UPDATE SET input_digest=excluded.input_digest,
                  method=excluded.method,status=excluded.status,computed_at=excluded.computed_at,payload_json=excluded.payload_json''',
                  (company_id,digest,METHOD,model['status'],utcnow(),payload))
                append_event(db,'reported_coverage_geometry_computed',{'company_id':company_id,'digest':digest,
                    'status':model['status'],'method':METHOD})
                bump(db)
            return {'company_id':company_id,'status':model['status']}
    return None


def get_report_geometry(db,company_id):
    r=db.execute('SELECT status,payload_json FROM observed_geometry WHERE company_id=?',(company_id,)).fetchone()
    if not r or r['status']!='ready':return None
    model=json.loads(r['payload_json'])
    model['status']='Provisional *publisher reporting* lexical projection; NOT verified corporate behavior'
    return model


def observation_stats(db,company_id):
    counts=db.execute('''SELECT COUNT(DISTINCT headline_fingerprint) leads,
       COUNT(DISTINCT CASE WHEN exact_passage!='' AND status!='rejected' THEN headline_fingerprint END) passages,
       COUNT(DISTINCT CASE WHEN status='report_reviewed' THEN headline_fingerprint END) reviewed_attribution
       FROM observed_leads WHERE company_id=? AND status!='rejected' ''',(company_id,)).fetchone()
    return {'lead_count':counts['leads'] or 0,'report_count':counts['passages'] or 0,
            'attribution_reviewed_count':counts['reviewed_attribution'] or 0}


def public_context_links(db,company_id):
    return [dict(r) for r in db.execute('''SELECT url,label,source,discovered_at FROM observed_context
        WHERE company_id=? ORDER BY source,url LIMIT 8''',(company_id,))]


def admin_observations(db,company_id=None,limit=100):
    if company_id:
        rows=db.execute('SELECT * FROM observed_leads WHERE company_id=? ORDER BY id DESC LIMIT ?', (company_id,limit))
    else:
        rows=db.execute('SELECT * FROM observed_leads ORDER BY id DESC LIMIT ?', (limit,))
    return [dict(r) for r in rows]


def review_report(db,lead_id,decision,note):
    if type(lead_id) is not int or lead_id<=0:raise ValueError('Valid lead ID required')
    if decision not in ('report_reviewed','rejected'):raise ValueError('Invalid review decision')
    if not isinstance(note,str) or not 20<=len(note.strip())<=1500:raise ValueError('Review rationale must contain 20–1500 characters')
    with db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT * FROM observed_leads WHERE id=?',(lead_id,)).fetchone()
        if not row or row['status']!='unreviewed':raise ValueError('Only unreviewed sourced reports may be reviewed')
        db.execute('UPDATE observed_leads SET status=?,review_note=?,reviewed_at=? WHERE id=?',
                   (decision,note.strip(),utcnow(),lead_id))
        append_event(db,'reported_coverage_reviewed',{'lead_id':lead_id,'company_id':row['company_id'],
            'decision':decision,'rationale_sha256':hashlib.sha256(note.strip().encode()).hexdigest(),
            'source_sha256':row['source_sha256']})
        bump(db)
    return {'lead_id':lead_id,'status':decision,'action_verified':False,
            'message':'Reviewed source attribution, NOT event truth or a corporate misconduct finding.'}
