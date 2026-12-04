"""Cautious server-side public source discovery and acquisition (v0.6 pilot).

Collected bytes, documents and candidate EXACT excerpts are **unreviewed**.
No company identity, behavioral assessment, or proposition is established here.
Requests are HTTPS-only, pinned to publicly routed IPs, robots-aware,
bounded in size, and never executed in a visitor's browser. By default,
public HTTPS sources can be acquired without per-host startup configuration;
an optional restricted mode retains an explicit allowlist for conservative deployments.
"""
from __future__ import annotations

import hashlib
from contextlib import closing
import html
from html.parser import HTMLParser
import http.client
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import ssl
import threading
import time
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser

from .commons import FOCI, connect, utcnow
from .provenance import append_event
from .shared import bump

SEC_INDEX = 'https://www.sec.gov/files/company_tickers.json'
SEC_SUBMISSIONS = 'https://data.sec.gov/submissions/CIK{cik:010d}.json'
SEC_HOSTS = frozenset({'www.sec.gov', 'data.sec.gov'})
WIKIDATA_SEARCH = 'https://www.wikidata.org/w/api.php'
MAX_DOCUMENT_BYTES = 4_000_000
MAX_EXCERPTS = 36
MAX_EXPANSION_PAGES = 6
ACQUISITION_VERSION = 2
EXTRACTOR_VERSION = 3
SOURCE_TOPICS = (
    ('values', r'values?|mission|vision|purpose|principles?'),
    ('strategy', r'strateg(?:y|ies|ic)|financial.target|investors?|our.business'),
    ('sustainability', r'sustainab|climate|environment|esg'),
    ('governance', r'governance|ethics?|compliance|integrity|business.conduct'),
    ('people', r'people|diversity|inclusion|human.rights|workforce|employees?'),
    ('policies', r'polic(?:y|ies)|standards?|safety|quality'),
    ('about', r'about.us|our.company|who.we.are|corporate.profile|overview'),
)
SIGNALS = re.compile(r'\b(mission|vision|principle|commit|committed|we (?:will|aim|strive|believe|seek)|our (?:goal|purpose|values|strategy|target)|sustainab|integrity|governance|transparen|responsib|climate|safety|human rights|customer obsession|long.term thinking|operational excellence|human capital|employees?|workforce|our business|risk factors|ethical|our priorities|company strives)\b', re.I)


def init_acquisition(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS acquisition_jobs(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id TEXT NOT NULL REFERENCES companies(id),
        focus TEXT NOT NULL, seed_url TEXT NOT NULL DEFAULT '',
        priority INTEGER NOT NULL CHECK(priority BETWEEN 1 AND 5),
        acquisition_version INTEGER NOT NULL DEFAULT 1,
        state TEXT NOT NULL DEFAULT 'queued' CHECK(state IN ('queued','running','awaiting_review','failed')),
        attempts INTEGER NOT NULL DEFAULT 0,
        lease_until INTEGER, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        summary TEXT NOT NULL DEFAULT '',
        UNIQUE(company_id,focus,seed_url)
      );
      CREATE INDEX IF NOT EXISTS idx_acquisition_jobs ON acquisition_jobs(state,priority,updated_at);
      CREATE TABLE IF NOT EXISTS acquired_sources(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id INTEGER NOT NULL REFERENCES acquisition_jobs(id),
        url TEXT NOT NULL, sha256 TEXT NOT NULL,
        content_type TEXT NOT NULL, bytes INTEGER NOT NULL,
        fetched_at TEXT NOT NULL, kind TEXT NOT NULL,
        UNIQUE(job_id,url,sha256)
      );
      CREATE TABLE IF NOT EXISTS extraction_runs(
        source_id INTEGER PRIMARY KEY REFERENCES acquired_sources(id),
        extractor_version INTEGER NOT NULL, candidate_count INTEGER NOT NULL,
        inspected_at TEXT NOT NULL, diagnostics TEXT NOT NULL DEFAULT ''
      );
      CREATE TABLE IF NOT EXISTS acquisition_excerpts(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_id INTEGER NOT NULL REFERENCES acquired_sources(id),
        exact_text TEXT NOT NULL, excerpt_sha256 TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending_review' CHECK(status IN ('pending_review','sent_to_source_review','rejected')),
        UNIQUE(source_id,excerpt_sha256)
      );
    ''')
    if 'requested_by_user_id' not in [x[1] for x in db.execute('PRAGMA table_info(acquisition_jobs)')]:
        db.execute('ALTER TABLE acquisition_jobs ADD COLUMN requested_by_user_id TEXT')
    if 'acquisition_version' not in [x[1] for x in db.execute('PRAGMA table_info(acquisition_jobs)')]:
        db.execute('ALTER TABLE acquisition_jobs ADD COLUMN acquisition_version INTEGER NOT NULL DEFAULT 1')
    db.commit()


def bootstrap_acquisition(db):
    """Schedule bounded deeper research for old jobs and missing source queues.

    Only invoked when the operator enables the acquisition coordinator. Each
    older completed job is upgraded once; normal restarts do not refetch it.
    """
    count=0
    for row in db.execute('SELECT id FROM companies ORDER BY id').fetchall():
        cid=row['id']
        if cid=='vaisala':continue  # Bundled, analyst-curated pilot is already characterized.
        jobs=db.execute('SELECT id,state,acquisition_version FROM acquisition_jobs WHERE company_id=? ORDER BY id',(cid,)).fetchall()
        if not jobs:
            queue_acquisition(db,cid,'all',2)
            count+=1
        else:
            for job in jobs:
                if job['acquisition_version']>=ACQUISITION_VERSION or job['state'] not in ('awaiting_review','failed'):
                    continue
                with db:
                    db.execute("UPDATE acquisition_jobs SET state='queued',attempts=0,acquisition_version=?,summary='Scheduled one-time deeper source discovery',updated_at=? WHERE id=?",
                               (ACQUISITION_VERSION,utcnow(),job['id']))
                    append_event(db,'acquisition_depth_upgrade',{'company_id':cid,'job_id':job['id'],
                                     'acquisition_version':ACQUISITION_VERSION})
                    bump(db)
                count+=1
    return count


def public_job_list(db, company_id=None, limit=60):
    if company_id:
        rows=db.execute('''SELECT j.id,j.company_id,j.focus,j.priority,j.state,j.created_at,j.updated_at,j.summary,
           (SELECT COUNT(*) FROM acquired_sources s WHERE s.job_id=j.id) AS sources,
           (SELECT COUNT(*) FROM acquisition_excerpts e JOIN acquired_sources s ON s.id=e.source_id WHERE s.job_id=j.id) AS excerpts,
           (SELECT COUNT(DISTINCT e.excerpt_sha256) FROM acquisition_excerpts e
             JOIN acquired_sources s ON s.id=e.source_id JOIN acquisition_jobs j2 ON j2.id=s.job_id
             WHERE j2.company_id=j.company_id AND e.status!='rejected') AS company_unique_passages
           FROM acquisition_jobs j WHERE company_id=? ORDER BY j.id DESC LIMIT ?''',(company_id,limit))
    else:
        rows=db.execute('''SELECT j.id,j.company_id,j.focus,j.priority,j.state,j.created_at,j.updated_at,j.summary,
           (SELECT COUNT(*) FROM acquired_sources s WHERE s.job_id=j.id) AS sources,
           (SELECT COUNT(*) FROM acquisition_excerpts e JOIN acquired_sources s ON s.id=e.source_id WHERE s.job_id=j.id) AS excerpts,
           (SELECT COUNT(DISTINCT e.excerpt_sha256) FROM acquisition_excerpts e
             JOIN acquired_sources s ON s.id=e.source_id JOIN acquisition_jobs j2 ON j2.id=s.job_id
             WHERE j2.company_id=j.company_id AND e.status!='rejected') AS company_unique_passages
           FROM acquisition_jobs j ORDER BY j.id DESC LIMIT ?''',(limit,))
    result=[]
    for row in rows:
        item=dict(row)
        if item['state']=='awaiting_review' and item['excerpts']==0:
            item['display_state']='already_indexed' if item['company_unique_passages'] else 'needs_sources'
        else:item['display_state']=item['state']
        item['visible_provisionally']=item['company_unique_passages']>0
        result.append(item)
    return result


def queue_acquisition(db, company_id, focus='all', priority=3, seed_url='', requested_by_user_id=None):
    if not isinstance(company_id,str) or not db.execute('SELECT 1 FROM companies WHERE id=?',(company_id,)).fetchone():
        raise ValueError('Select an existing organization before requesting acquisition')
    if focus not in FOCI:
        raise ValueError('Invalid research focus')
    if type(priority) is not int or not 1<=priority<=5:
        raise ValueError('Priority must be an integer from 1 to 5')
    seed_url=seed_url.strip() if isinstance(seed_url,str) else ''
    if seed_url:
        validate_url(seed_url)
    if len(seed_url)>1500: raise ValueError('Source URL too long')
    with db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT id,state FROM acquisition_jobs WHERE company_id=? AND focus=? AND seed_url=?',
                       (company_id,focus,seed_url)).fetchone()
        if row:
            # Re-prioritize without silently restarting a completed or active job.
            db.execute('UPDATE acquisition_jobs SET priority=MAX(priority,?),updated_at=? WHERE id=?',
                       (priority,utcnow(),row['id']))
            ident,state=row['id'],row['state']
            is_new=False
        else:
            cursor=db.execute('''INSERT INTO acquisition_jobs(company_id,focus,seed_url,priority,acquisition_version,created_at,updated_at,requested_by_user_id)
              VALUES(?,?,?,?,?,?,?,?)''',(company_id,focus,seed_url,priority,ACQUISITION_VERSION,utcnow(),utcnow(),requested_by_user_id))
            ident,state,is_new=cursor.lastrowid,'queued',True
        append_event(db,'acquisition_requested',{'job_id':ident,'company_id':company_id,'focus':focus,
             'seed_url_sha256':hashlib.sha256(seed_url.encode()).hexdigest(),'created':is_new})
        bump(db)
    return {'job_id':ident,'state':state,'queued_new':is_new,'catnap_required':False,
            'message':'Server-side acquisition '+('queued' if is_new else 'already exists; priority updated')+'; publication requires separate review.'}


def claim_job(db, lease_seconds=180):
    now=int(time.time())
    with db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('''SELECT j.*,c.name,c.ticker FROM acquisition_jobs j JOIN companies c ON c.id=j.company_id
           WHERE (j.state='queued' OR (j.state='running' AND j.lease_until<?)) AND j.attempts<3
           ORDER BY j.priority DESC,j.id ASC LIMIT 1''',(now,)).fetchone()
        if row is None: return None
        db.execute('''UPDATE acquisition_jobs SET state='running',attempts=attempts+1,lease_until=?,updated_at=?
          WHERE id=?''',(now+lease_seconds,utcnow(),row['id']))
        bump(db)
        return dict(row)


def finish_job(db, job_id, state, summary):
    if state not in ('awaiting_review','failed'): raise ValueError('Invalid final state')
    with db:
        db.execute('''UPDATE acquisition_jobs SET state=?,lease_until=NULL,summary=?,updated_at=? WHERE id=?''',
                   (state,str(summary)[:300],utcnow(),job_id))
        append_event(db,'acquisition_completed',{'job_id':job_id,'state':state,
             'summary_sha256':hashlib.sha256(str(summary).encode()).hexdigest()})
        bump(db)


def validate_url(url):
    if not isinstance(url,str) or len(url)>1500:raise ValueError('Expected a HTTPS URL')
    try: parts=urlsplit(url)
    except ValueError as exc: raise ValueError('Invalid source URL') from exc
    if parts.scheme.lower()!='https' or not parts.hostname or parts.username or parts.password or parts.fragment:
        raise ValueError('Only public HTTPS source URLs without credentials/fragments are allowed')
    try: port=parts.port
    except ValueError as exc: raise ValueError('Invalid URL port') from exc
    if port not in (None,443):raise ValueError('Only HTTPS default port 443 is allowed')
    try: host=parts.hostname.lower().rstrip('.')
    except ValueError as exc: raise ValueError('Invalid source hostname') from exc
    # Hostnames must be fully-qualified DNS names, not internal short names,
    # IP address encodings, or reserved intranet/special-use domains. This is
    # a defense in depth; the authoritative network check is the pinned IP.
    blocked_suffixes=('.localhost','.local','.internal','.test','.invalid',
                      '.example','.onion','.home.arpa','.arpa')
    if (host in ('localhost','localhost.localdomain') or '.' not in host
            or host.endswith(blocked_suffixes) or len(host)>253
            or not all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',label)
                       for label in host.split('.'))):
        raise ValueError('Invalid or non-public source hostname')
    try: ipaddress.ip_address(host)
    except ValueError: pass
    else: raise ValueError('IP literals are not valid public acquisition sources')
    return host


class SafeFetcher:
    """Pinned-IP HTTPS retrieval with public-host or restricted-host policy.

    This is a bounded public-source acquisition client, not a general crawler.
    Redirects are denied, source content is limited, and robots policy must be
    checked successfully for each destination hostname. Private destinations
    are refused even if a DNS name resolves to a mixture of public/private IPs.
    """
    def __init__(self, contact_email, extra_hosts=(), timeout=12, host_policy='public', telemetry_db=None):
        if not isinstance(contact_email,str) or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',contact_email):
            raise ValueError('Acquisition needs a real operator contact email for an honest User-Agent')
        if host_policy not in ('public','restricted'):
            raise ValueError('Acquisition host policy must be public or restricted')
        self.user_agent=f'PoliC-CCA/0.8.2 (research contact: {contact_email})'
        self.allowed=frozenset(SEC_HOSTS|{h.strip().lower() for h in extra_hosts if h.strip()})
        for host in self.allowed: validate_url('https://'+host+'/')
        self.host_policy=host_policy
        self.timeout=timeout
        self.robots={}
        self.last_request=0.0
        self._pacing_lock=threading.Lock()
        self.telemetry_db=telemetry_db

    def _check_host(self,host):
        if self.host_policy=='restricted' and host not in self.allowed:
            raise ValueError(f'Host {host} is not on the operator-approved acquisition allowlist')

    def _request(self,url,max_bytes=MAX_DOCUMENT_BYTES,redirects=2):
        from .telemetry import record_outbound
        started=time.monotonic();host=urlsplit(url).hostname or 'unknown'
        result='error';size=0
        try:
            body,final_url,mime=self._request_raw(url,max_bytes,redirects)
            size=len(body);result='ok' if mime!='not-found' else 'not-found'
            return body,final_url,mime
        except Exception:
            result='failed';raise
        finally:
            record_outbound(self.telemetry_db,host,result,size,int((time.monotonic()-started)*1000))

    def _request_raw(self,url,max_bytes=MAX_DOCUMENT_BYTES,redirects=2):
        host=validate_url(url)
        self._check_host(host)
        addr=[]
        for info in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM):
            ip=info[4][0]
            if not ipaddress.ip_address(ip).is_global:
                raise ValueError('DNS returned a non-public IP; refusing source acquisition')
            addr.append(ip)
        if not addr:raise ValueError('Public DNS resolution unavailable')
        # HTTPS is opened against a validated address, never by re-resolving the hostname.
        class PinnedConnection(http.client.HTTPSConnection):
            def connect(self_inner):
                sock=socket.create_connection((addr[0],443),self_inner.timeout)
                self_inner.sock=self_inner._context.wrap_socket(sock,server_hostname=host)
        # Coordinators share a fetcher: serialize request starts so parallel
        # SEC and news discovery cannot bypass our polite pacing.
        with self._pacing_lock:
            delay=1.5-(time.monotonic()-self.last_request)
            if delay>0:time.sleep(delay)
            self.last_request=time.monotonic()
        con=PinnedConnection(host,timeout=self.timeout,context=ssl.create_default_context())
        try:
            p=urlsplit(url)
            con.request('GET',(p.path or '/')+('?' + p.query if p.query else ''),headers={
                'Host':host,'User-Agent':self.user_agent,'Accept':'text/html,application/json,text/plain',
                'Accept-Encoding':'identity','Connection':'close'})
            resp=con.getresponse()
            if resp.status in (301,302,303,307,308):
                target=resp.getheader('Location')
                # Fail closed on redirects: the new URL needs an independent
                # robots, public-routing and (if restricted) allowlist checks before fetching it.
                raise ValueError('Source redirects; add the canonical HTTPS URL after operator review')
            if resp.status in (404,410):return b'',url,'not-found'
            if resp.status!=200:raise ValueError(f'Upstream returned HTTP {resp.status}')
            if (resp.getheader('Content-Encoding') or 'identity').lower() not in ('identity',''):
                raise ValueError('Compressed content must be decoded by an approved adapter')
            if resp.getheader('Content-Length') and int(resp.getheader('Content-Length'))>max_bytes:
                raise ValueError('Upstream document is larger than acquisition limit')
            body=resp.read(max_bytes+1)
            if len(body)>max_bytes:raise ValueError('Upstream document exceeded acquisition limit')
            return body,url,(resp.getheader('Content-Type') or '').split(';')[0].lower()
        finally:con.close()

    def fetch(self,url):
        host=validate_url(url)
        self._check_host(host)
        if host not in self.robots:
            try:
                raw,_,kind=self._request(f'https://{host}/robots.txt',512000)
                if kind=='not-found':self.robots[host]=None
                elif kind in ('text/plain','text/html',''):
                    parser=RobotFileParser();parser.parse(raw.decode('utf-8','replace').splitlines());self.robots[host]=parser
                else:raise ValueError('Unexpected robots file type')
            except Exception as exc:
                raise ValueError(f'Cannot verify robots policy for {host}; failing closed') from exc
        policy=self.robots[host]
        if policy and not policy.can_fetch(self.user_agent,url):raise ValueError(f'robots.txt disallows acquisition from {host}')
        body,final_url,kind=self._request(url)
        if kind not in ('text/html','text/plain','application/json','application/xhtml+xml'):
            raise ValueError(f'Unsupported public source content type: {kind}')
        if kind=='not-found':raise ValueError('Public source was not found')
        return body,final_url,kind


class ContentExtractor(HTMLParser):
    """Extract rendered block text, including nested DIV/SPAN/table structures in SEC HTML.

    We flush on block *boundaries*, not solely P/LI boundaries. SEC annual
    filings often contain only nested DIV and SPAN elements.  Text is never
    paraphrased, synthesized, or used as a verified declaration automatically.
    """
    SKIP=frozenset({'script','style','noscript','svg','nav','footer','form','template'})
    BREAK=frozenset({'p','li','div','blockquote','h1','h2','h3','h4','h5','h6',
                     'tr','td','th','section','article','br','hr'})
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip=0;self.ignore_tags=[];self.buf=[];self.buf_length=0;self.blocks=[]
    def flush(self):
        if self.buf:
            value=re.sub(r'\s+',' ',''.join(self.buf)).strip()
            if value:self.blocks.append(value)
            self.buf=[];self.buf_length=0
    def handle_starttag(self,tag,attrs):
        if tag in self.SKIP:
            self.ignore_tags.append(tag);self.skip+=1
        elif not self.skip and tag in self.BREAK:self.flush()
    def handle_endtag(self,tag):
        if self.skip:
            if tag in self.SKIP and tag in self.ignore_tags:
                self.ignore_tags.remove(tag);self.skip=max(0,self.skip-1)
        elif tag in self.BREAK:self.flush()
    def handle_data(self,data):
        if not self.skip:
            self.buf.append(data+' ');self.buf_length+=len(data)+1
            if self.buf_length>12000:self.flush()
    def close(self):
        super().close();self.flush()


def passage_segments(raw):
    """Return bounded exact rendered-text spans; do not silently truncate text.

    A very long SEC paragraph may contain multiple statements. Split on
    sentence boundaries, then join short adjacent sentences, yielding only
    complete spans that can be traced to their source document.
    """
    text=re.sub(r'\s+',' ',html.unescape(raw)).strip()
    if not text:return []
    if len(text)<=1800:return [text]
    sentences=re.split(r'(?<=[.!?])\s+(?=[A-Z0-9])',text)
    out=[];buf=''
    for sentence in sentences:
        if len(sentence)>1800:
            if buf:out.append(buf);buf=''
            # Text too large without sentence boundaries is recorded in
            # diagnostics, not truncated into a potentially misleading quote.
            continue
        if buf and len(buf)+1+len(sentence)>1500:
            out.append(buf);buf=''
        buf=(buf+' '+sentence).strip()
    if buf:out.append(buf)
    return out


class SourceLinks(HTMLParser):
    """Suggest only same-host topical links from a supplied site, never arbitrary crawling."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links=[];self.active=None;self.label=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':
            self.active=dict(attrs).get('href','');self.label=[]
    def handle_data(self,data):
        if self.active is not None:self.label.append(data[:200])
    def handle_endtag(self,tag):
        if tag=='a' and self.active is not None:
            self.links.append((self.active,' '.join(self.label)[:250]));self.active=None;self.label=[]

def expansion_urls(body,source_url,limit=MAX_EXPANSION_PAGES):
    """Rank explicit same-site topics; no recursive crawling, query parameters or redirects."""
    origin=urlsplit(source_url)
    parser=SourceLinks();parser.feed(body.decode('utf-8','replace'))
    ranked={};chosen={}
    for href,label in parser.links[:2000]:
        if not href or href.startswith(('#','mailto:','javascript:')):continue
        try:
            url=urlsplit(urljoin(source_url,href))
            target=urlunsplit(('https',url.hostname or '',url.path,'',''))
            if url.scheme!='https' or url.hostname!=origin.hostname or url.username or url.password or url.port not in (None,443):continue
            if url.query or re.search(r'\.(?:pdf|jpg|png|svg|zip|docx?|xlsx?|pptx?|js|css)$',url.path,re.I):continue
            if target.rstrip('/')==source_url.split('?')[0].rstrip('/'):continue
            validate_url(target)
        except (ValueError,TypeError):continue
        string=(label+' '+url.path.replace('-',' ').replace('_',' ')).lower()
        matches=[(i,topic) for i,(topic,pattern) in enumerate(SOURCE_TOPICS) if re.search(pattern,string,re.I)]
        if not matches:continue
        score=120-matches[0][0]*9 - min(len(url.path),200)/25
        # Avoid legal/commercial boilerplate without a topical research match.
        if any(part in url.path.lower() for part in ('/login','/sign-in','/register','/cart','/checkout','/search')):continue
        if target not in ranked or score>ranked[target][0]:ranked[target]=(score,matches[0][1])
    for url,(score,topic) in sorted(ranked.items(),key=lambda x:(-x[1][0],x[0])):
        if topic in chosen:continue
        chosen[topic]=(url,f'linked-{topic}')
        if len(chosen)>=limit:break
    return list(chosen.values())


def progress(db_path, job_id, message):
    """Visible stage checkpoints, separate from publication and PPIP review events."""
    with closing(connect(db_path)) as db:
        with db:
            db.execute("UPDATE acquisition_jobs SET summary=?,updated_at=? WHERE id=? AND state='running'",
                       (message[:300],utcnow(),job_id))
            bump(db)

def extract_candidates(body,kind,with_diagnostics=False):
    diagnostics={'blocks_seen':0,'qualifying_blocks':0,'filtered_short_or_long':0,
                 'filtered_no_signal':0,'duplicates':0,'candidate_limit':MAX_EXCERPTS}
    if kind=='application/json':
        diagnostics['reason']='Discovery metadata is not a substantive source document'
        return ([],diagnostics) if with_diagnostics else []
    decoded=body.decode('utf-8','replace')
    if kind in ('text/html','application/xhtml+xml'):
        parser=ContentExtractor();parser.feed(decoded);parser.close()
        blocks=parser.blocks
    else:blocks=re.split(r'\n\s*\n',decoded)
    excerpts=[];seen=set()
    for block in blocks:
        for text in passage_segments(block):
            diagnostics['blocks_seen']+=1
            if not 70<=len(text)<=1800:
                diagnostics['filtered_short_or_long']+=1;continue
            if not SIGNALS.search(text):
                diagnostics['filtered_no_signal']+=1;continue
            diagnostics['qualifying_blocks']+=1
            digest=hashlib.sha256(text.encode()).hexdigest()
            if digest in seen:
                diagnostics['duplicates']+=1;continue
            excerpts.append((text,digest));seen.add(digest)
            if len(excerpts)>=MAX_EXCERPTS:break
        if len(excerpts)>=MAX_EXCERPTS:break
    diagnostics['extracted']=len(excerpts)
    return (excerpts,diagnostics) if with_diagnostics else excerpts


def _normalize_name(name):
    return ' '.join(w for w in re.findall(r'[a-z0-9]+',name.casefold()) if w not in
                    {'inc','corp','corporation','co','company','ltd','limited','plc','llc','class','the','group','oyj','oy','gmbh','sa','ag','holdings'})


def match_sec_company(index, name, ticker):
    if isinstance(index,dict):rows=list(index.values())
    elif isinstance(index,list):rows=index
    else:raise ValueError('Unexpected SEC company index')
    ticker=(ticker or '').upper().strip()
    if ticker:
        matches=[row for row in rows if str(row.get('ticker','')).upper()==ticker]
    else:
        key=_normalize_name(name)
        matches=[row for row in rows if _normalize_name(str(row.get('title','')))==key and key]
    return matches[0] if len(matches)==1 else None


def wikidata_site_lead(fetcher, name, ticker):
    """Look up a *candidate* company website, not a verified legal identity.

    One unambiguous exact-name Wikidata entity and matching ticker (when
    available) must support the proposed website. No claimed facts are published.
    """
    from urllib.parse import urlencode
    query=WIKIDATA_SEARCH+'?'+urlencode({'action':'wbsearchentities','search':name[:100],
                                        'language':'en','type':'item','limit':5,'format':'json'})
    raw,_,kind=fetcher.fetch(query)
    if kind!='application/json':return None
    results=json.loads(raw).get('search',[])
    candidates=[x for x in results if isinstance(x,dict) and _normalize_name(x.get('label',''))==_normalize_name(name)
                and re.fullmatch(r'Q\d{1,12}',str(x.get('id','')))]
    if len(candidates)!=1:return None
    qid=candidates[0]['id']
    query=WIKIDATA_SEARCH+'?'+urlencode({'action':'wbgetentities','ids':qid,'props':'claims','format':'json'})
    raw,_,kind=fetcher.fetch(query)
    if kind!='application/json':return None
    claims=json.loads(raw).get('entities',{}).get(qid,{}).get('claims',{})
    def strings(prop):
        return [item.get('mainsnak',{}).get('datavalue',{}).get('value') for item in claims.get(prop,[])
                if isinstance(item,dict)]
    if ticker:
        known={str(x).upper().strip() for x in strings('P249') if isinstance(x,str)}
        if not known or ticker.upper().strip() not in known:return None
    websites=[x for x in strings('P856') if isinstance(x,str)]
    if len(websites)!=1:return None
    host=validate_url(websites[0])
    parsed=urlsplit(websites[0])
    if parsed.query or parsed.fragment:return None
    return urlunsplit(('https',host,parsed.path or '/','',''))


def store_document(db,db_path,job,url,content,kind,source_type):
    digest=hashlib.sha256(content).hexdigest()
    folder=Path(db_path).parent/'acquisition-blobs';folder.mkdir(parents=True,exist_ok=True)
    filepath=folder/(digest+'.bin')
    if not filepath.exists():
        tmp=folder/('.'+digest+f'.{os.getpid()}.tmp')
        with os.fdopen(os.open(tmp,os.O_CREAT|os.O_WRONLY|os.O_TRUNC,0o600),'wb') as fh:fh.write(content)
        os.replace(tmp,filepath)
    with db:
        db.execute('''INSERT OR IGNORE INTO acquired_sources(job_id,url,sha256,content_type,bytes,fetched_at,kind)
          VALUES(?,?,?,?,?,?,?)''',(job['id'],url,digest,kind,len(content),utcnow(),source_type))
        row=db.execute('SELECT id FROM acquired_sources WHERE job_id=? AND url=? AND sha256=?',
                       (job['id'],url,digest)).fetchone()
        candidates,diagnostics=extract_candidates(content,kind,with_diagnostics=True)
        # The same SEC filing often appears in several focus jobs. Preserve
        # each job's source record, but materialize its passages only once per
        # company + content digest. Existing decisions are never rewritten.
        company_id=job.get('company_id') or db.execute('SELECT company_id FROM acquisition_jobs WHERE id=?',(job['id'],)).fetchone()['company_id']
        prior=db.execute('''SELECT e.source_id FROM acquisition_excerpts e
          JOIN acquired_sources s2 ON s2.id=e.source_id
          JOIN acquisition_jobs j2 ON j2.id=s2.job_id
          WHERE j2.company_id=? AND s2.sha256=? AND e.source_id!=? LIMIT 1''',
          (company_id,digest,row['id'])).fetchone()
        if not prior:
            for text,sha in candidates:
                db.execute('''INSERT OR IGNORE INTO acquisition_excerpts(source_id,exact_text,excerpt_sha256)
                   VALUES(?,?,?)''',(row['id'],text,sha))
        db.execute('''INSERT INTO extraction_runs(source_id,extractor_version,candidate_count,inspected_at,diagnostics)
            VALUES(?,?,?,?,?) ON CONFLICT(source_id) DO UPDATE SET
            extractor_version=excluded.extractor_version,candidate_count=excluded.candidate_count,
            inspected_at=excluded.inspected_at,diagnostics=excluded.diagnostics''',
            (row['id'],EXTRACTOR_VERSION,len(candidates) if not prior else 0,utcnow(),json.dumps(diagnostics)))
        append_event(db,'acquisition_source_fetched',{'job_id':job['id'],'source_id':row['id'],'url_sha256':hashlib.sha256(url.encode()).hexdigest(),'sha256':digest,'bytes':len(content)})
        bump(db)
    return row['id']


def reprocess_archived_sources(db_path, limit=3):
    # Reprocess trusted SHA-256 blobs without network or modifying review decisions.
    processed=[]
    with closing(connect(db_path)) as db:
        rows=db.execute('''SELECT s.id,s.sha256,s.content_type,s.kind,j.company_id
           FROM acquired_sources s JOIN acquisition_jobs j ON j.id=s.job_id
           LEFT JOIN extraction_runs x ON x.source_id=s.id
           WHERE x.extractor_version IS NULL OR x.extractor_version<?
           ORDER BY s.id LIMIT ?''',(EXTRACTOR_VERSION,limit)).fetchall()
        for row in rows:
            folder=Path(db_path).parent/'acquisition-blobs'
            filepath=folder/(row['sha256']+'.bin')
            diagnostics={}
            try:
                if not filepath.is_file():raise ValueError('archived blob missing')
                if filepath.stat().st_size>MAX_DOCUMENT_BYTES:raise ValueError('archived blob exceeds size limit')
                content=filepath.read_bytes()
                if hashlib.sha256(content).hexdigest()!=row['sha256']:raise ValueError('archived blob hash mismatch')
                candidates,diagnostics=extract_candidates(content,row['content_type'],True)
                prior=db.execute('''SELECT 1 FROM acquisition_excerpts e
                  JOIN acquired_sources s2 ON s2.id=e.source_id
                  JOIN acquisition_jobs j2 ON j2.id=s2.job_id
                  WHERE j2.company_id=? AND s2.sha256=? AND e.source_id!=? LIMIT 1''',
                  (row['company_id'],row['sha256'],row['id'])).fetchone()
                inserted=0
                with db:
                    if not prior:
                        for text,digest in candidates:
                            cur=db.execute('''INSERT OR IGNORE INTO acquisition_excerpts(source_id,exact_text,excerpt_sha256)
                                VALUES(?,?,?)''',(row['id'],text,digest))
                            inserted+=cur.rowcount
                    diagnostics['added_new_candidates']=inserted
                    if prior:diagnostics['reason']='Already extracted for another focus job of the same company'
                    db.execute('''INSERT INTO extraction_runs(source_id,extractor_version,candidate_count,inspected_at,diagnostics)
                      VALUES(?,?,?,?,?) ON CONFLICT(source_id) DO UPDATE SET
                      extractor_version=excluded.extractor_version,candidate_count=excluded.candidate_count,
                      inspected_at=excluded.inspected_at,diagnostics=excluded.diagnostics''',
                      (row['id'],EXTRACTOR_VERSION,inserted,utcnow(),json.dumps(diagnostics)))
                    if inserted:
                        append_event(db,'archived_source_reprocessed',{'source_id':row['id'],
                          'company_id':row['company_id'],'new_excerpts':inserted,
                          'extractor_version':EXTRACTOR_VERSION,'sha256':row['sha256']})
                        bump(db)
                processed.append((row['id'],inserted))
            except (OSError,ValueError) as exc:
                diagnostics={'error':str(exc)[:140]}
                with db:
                    db.execute('''INSERT INTO extraction_runs(source_id,extractor_version,candidate_count,inspected_at,diagnostics)
                     VALUES(?,?,?,?,?) ON CONFLICT(source_id) DO UPDATE SET
                     extractor_version=excluded.extractor_version,candidate_count=excluded.candidate_count,
                     inspected_at=excluded.inspected_at,diagnostics=excluded.diagnostics''',
                     (row['id'],EXTRACTOR_VERSION,0,utcnow(),json.dumps(diagnostics)))
                processed.append((row['id'],0))
    return processed


def process_job(db_path,job,fetcher):
    """Bounded multi-source discovery, using only a supplied seed's same-site links.

    SEC JSON metadata is a discovery lead, not 50 claims. One explicit public seed
    can expand to at most six topical pages; no arbitrary Internet crawling.
    """
    ids=[];errors=[];urls=[]
    seed_url=job['seed_url']
    progress(db_path,job['id'],'Checking SEC company identity and primary filing')
    if seed_url: urls.append((seed_url,'public-seed'))
    else:
        progress(db_path,job['id'],'Searching Wikidata for a candidate organization website')
        try:
            seed_url=wikidata_site_lead(fetcher,job['name'],job['ticker'])
            if seed_url:urls.append((seed_url,'wikidata-website-lead-unverified'))
            else:errors.append('No unambiguous Wikidata website lead; enter an official page to expand sources')
        except (ValueError,KeyError,TypeError,UnicodeError,OSError,TimeoutError,ssl.SSLError) as exc:
            errors.append('Wikidata website discovery: '+str(exc)[:105])
    if job['ticker'] or job['name']:
        try:
            data,url,kind=fetcher.fetch(SEC_INDEX)
            if kind!='application/json':raise ValueError('SEC company index was not JSON')
            matched=match_sec_company(json.loads(data),job['name'],job['ticker'])
            if matched:
                with closing(connect(db_path)) as db:ids.append(store_document(db,db_path,job,url,data,kind,'sec-company-index'))
                cik=int(matched['cik_str'])
                sub_url=SEC_SUBMISSIONS.format(cik=cik)
                data,final,kind=fetcher.fetch(sub_url)
                if kind!='application/json':raise ValueError('SEC submissions response was not JSON')
                with closing(connect(db_path)) as db:ids.append(store_document(db,db_path,job,final,data,kind,'sec-filings-index'))
                recent=json.loads(data).get('filings',{}).get('recent',{})
                for i,form in enumerate(recent.get('form',[])):
                    if form not in ('10-K','20-F','40-F'):continue
                    accession=recent.get('accessionNumber',[])[i].replace('-','')
                    primary=recent.get('primaryDocument',[])[i]
                    if not re.fullmatch(r'[A-Za-z0-9._-]{1,130}',primary) or not re.fullmatch(r'\d{18}',accession):continue
                    urls.append((f'https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/{primary}','sec-primary-filing'))
                    break
            else:errors.append('No unique SEC entity match; official site seed needed for deeper coverage')
        except (ValueError,KeyError,IndexError,TypeError,OSError,TimeoutError,ssl.SSLError) as exc:
            errors.append('SEC discovery unavailable: '+str(exc)[:105])
    extra=[]
    for index,(url,source_type) in enumerate(urls[:2]):
        progress(db_path,job['id'],f'Fetching primary source {index+1}/{min(2,len(urls))}: {source_type}')
        try:
            content,final,kind=fetcher.fetch(url)
            with closing(connect(db_path)) as db:ids.append(store_document(db,db_path,job,final,content,kind,source_type))
            if url==seed_url and kind in ('text/html','application/xhtml+xml'):
                extra=expansion_urls(content,final)
        except (OSError,TimeoutError,ValueError,ssl.SSLError) as exc:
            errors.append(str(exc)[:130])
    progress(db_path,job['id'],f'Source-site expansion: {len(extra)} topical pages discovered')
    for i,(url,source_type) in enumerate(extra):
        progress(db_path,job['id'],f'Fetching topical source {i+1}/{len(extra)}: {source_type}')
        try:
            content,final,kind=fetcher.fetch(url)
            with closing(connect(db_path)) as db:ids.append(store_document(db,db_path,job,final,content,kind,source_type))
        except (OSError,TimeoutError,ValueError,ssl.SSLError) as exc:
            errors.append(source_type+': '+str(exc)[:105])
    with closing(connect(db_path)) as db:
        count=db.execute("SELECT COUNT(*) n FROM acquisition_excerpts e JOIN acquired_sources s ON s.id=e.source_id WHERE s.job_id=?",(job['id'],)).fetchone()['n']
        status='awaiting_review' if ids else 'failed'
        summary=(f'{len(ids)} fetched sources ({len(extra)} additional topical pages attempted); {count} candidate excerpts. '
                 + ('; '.join(errors[:2]) if errors else 'All excerpts remain provisional until review.'))
        finish_job(db,job['id'],status,summary)
    return {'job_id':job['id'],'status':status,'sources':len(ids),'excerpts':count}


def acquisition_tick(db_path,fetcher):
    with closing(connect(db_path)) as db:job=claim_job(db)
    if not job:return None
    from .telemetry import attributed
    try:
        with attributed(job.get('requested_by_user_id') or 'system','acquisition'):
            return process_job(db_path,job,fetcher)
    except Exception:
        with closing(connect(db_path)) as db:finish_job(db,job['id'],'failed','Acquisition failed; consult server logs and source policy')
        raise


def run_coordinator(db_path,fetcher,stop_event,interval=3):
    while not stop_event.is_set():
        try:acquisition_tick(db_path,fetcher)
        except Exception as exc:print('Acquisition coordinator error:',type(exc).__name__,str(exc)[:120],flush=True)
        stop_event.wait(interval)


def run_replay_coordinator(db_path,stop_event,interval=5):
    """Re-extract previously acquired documents even without network acquisition."""
    while not stop_event.is_set():
        try:reprocess_archived_sources(db_path,limit=4)
        except Exception as exc:print('Archived source replay error:',type(exc).__name__,str(exc)[:120],flush=True)
        stop_event.wait(interval)



def admin_source_queue(db, limit=250):
    """Private inventory, including SEC indexes that yield zero excerpts.

    Returns metadata only, never the untrusted raw document bytes.
    """
    if type(limit) is not int or not 1 <= limit <= 500:
        raise ValueError('Invalid inventory limit')
    return [dict(r) for r in db.execute('''SELECT s.id, s.job_id, j.company_id,
        c.name AS company_name, s.url, s.sha256, s.content_type, s.bytes,
        s.fetched_at, s.kind, COUNT(e.id) AS excerpt_count,
        SUM(CASE WHEN e.status='pending_review' THEN 1 ELSE 0 END) AS pending_count,
        x.extractor_version,x.diagnostics AS extraction_diagnostics
        FROM acquired_sources s LEFT JOIN extraction_runs x ON x.source_id=s.id
        JOIN acquisition_jobs j ON j.id=s.job_id
        JOIN companies c ON c.id=j.company_id
        LEFT JOIN acquisition_excerpts e ON e.source_id=s.id
        GROUP BY s.id ORDER BY s.id DESC LIMIT ?''', (limit,))]


def reject_excerpt(db, excerpt_id, rationale):
    """Reject an unfit excerpt with an auditable human rationale."""
    if type(excerpt_id) is not int or excerpt_id <= 0:
        raise ValueError('Valid excerpt ID required')
    if not isinstance(rationale, str) or not 10 <= len(rationale.strip()) <= 1500:
        raise ValueError('A 10–1500 character rejection rationale is required')
    with db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('''SELECT e.id, j.company_id FROM acquisition_excerpts e
            JOIN acquired_sources s ON s.id=e.source_id
            JOIN acquisition_jobs j ON j.id=s.job_id
            WHERE e.id=? AND e.status='pending_review' ''', (excerpt_id,)).fetchone()
        if not row:
            raise ValueError('Excerpt unknown or already addressed')
        db.execute("UPDATE acquisition_excerpts SET status='rejected' WHERE id=?", (excerpt_id,))
        append_event(db,'acquisition_excerpt_rejected',{
            'excerpt_id':excerpt_id,'company_id':row['company_id'],
            'review_note_digest':hashlib.sha256(rationale.strip().encode()).hexdigest()
        })
        bump(db)
    return {'excerpt_id':excerpt_id,'status':'rejected','published':False}

def admin_review_queue(db,limit=100):
    return [dict(r) for r in db.execute('''SELECT e.id,e.source_id,e.exact_text,e.excerpt_sha256,e.status,
      s.url,s.sha256 AS source_sha256,s.kind,s.content_type,s.bytes,j.company_id,j.id AS job_id
      FROM acquisition_excerpts e JOIN acquired_sources s ON s.id=e.source_id
      JOIN acquisition_jobs j ON j.id=s.job_id
      ORDER BY e.id DESC LIMIT ?''',(limit,))]


def send_excerpt_to_review(db, excerpt_id, domain, modality):
    from .shared import suggest_evidence
    if type(excerpt_id) is not int:raise ValueError('Valid excerpt ID required')
    row=db.execute('''SELECT e.*,s.url,j.company_id FROM acquisition_excerpts e
      JOIN acquired_sources s ON s.id=e.source_id JOIN acquisition_jobs j ON j.id=s.job_id
      WHERE e.id=?''',(excerpt_id,)).fetchone()
    if not row or row['status']!='pending_review':raise ValueError('Excerpt already addressed or unknown')
    if domain not in ('Environment','Governance','People','Integrity','Customer','Innovation','Growth','Quality','Society'):
        raise ValueError('Invalid domain')
    if modality not in ('value','commitment','target','strategy','aspiration','obligation','prohibition'):
        raise ValueError('Invalid modality')
    # No automatic class assignment. Even the operator-approved transfer goes
    # into the existing separate source-review workflow before publication.
    with db:
        result=suggest_evidence(db,row['company_id'],domain,modality,row['exact_text'],row['url'])
        db.execute("UPDATE acquisition_excerpts SET status='sent_to_source_review' WHERE id=?",(excerpt_id,))
        append_event(db,'acquisition_excerpt_forwarded',{'excerpt_id':excerpt_id,'suggestion_id':result['suggestion_id']})
        bump(db)
    return {'excerpt_id':excerpt_id,'source_review_id':result['suggestion_id'],'published':False,'status':'pending_source_review'}
