"""Shared-instance Gibson City HTTP API. Still a pilot: deploy behind HTTPS + rate limits."""
import argparse
import hmac
from http.cookies import SimpleCookie, CookieError
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from contextlib import closing
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse, urlsplit

from .identity import (login_request, finish_login, session as user_session, logout as user_logout,
                       get_view, set_view, user_queue, set_queue, COOKIE, FLOW_COOKIE)
from .telemetry import dashboard as telemetry_dashboard, telemetry_coordinator
from .atlas import atlas_snapshot
from .observed import (queue_observed, bootstrap_observed, public_jobs as observed_jobs,
                       public_observations, admin_observations, review_report, observed_coordinator)
from .geometry import run_coordinator as run_geometry_coordinator
from .commons import ROOT, archive, company_detail, connect, initialize, nominate, preference, queue
from .provenance import ledger, verify
from .shared import (claim, page_companies, parse_page, propose, proposals, public_status,
                     publish_reviewed, release, review, review_submission, suggest_evidence,
                     suggestions, review_evidence, verify_company_identity)
from .submissions import inbox, receive
from .acquisition import (SafeFetcher, acquisition_tick, admin_review_queue, admin_source_queue, reject_excerpt, public_job_list,
                          queue_acquisition, bootstrap_acquisition, send_excerpt_to_review, run_coordinator, run_replay_coordinator)

ASSETS = {'/': ('index.html', 'text/html'),
          '/style.css': ('style.css', 'text/css'),
          '/app.js': ('app.js', 'application/javascript'),
          '/review-desk.js': ('review-desk.js', 'application/javascript'),
          '/enhance.js': ('enhance.js', 'application/javascript'),
          '/scene.js': ('scene.js', 'application/javascript'),
          '/catnap-worker.js': ('catnap-worker.js', 'application/javascript')}


class Handler(BaseHTTPRequestHandler):
    def log_request(self, code='-', size='-'):
        # The OIDC callback query carries a one-time authorization code and
        # state; do not emit either into terminal, proxy, or app logs.
        if self.path.startswith('/auth/google/callback'):
            self.log_message('GET /auth/google/callback [query redacted] %s %s',str(code),str(size))
        else:
            super().log_request(code,size)

    db_path = ROOT / 'data' / 'commons.sqlite3'
    admin_token = ''
    acquisition_enabled = False
    observations_enabled = False
    google_client_id = ''
    google_client_secret = ''
    google_redirect_uri = ''
    _rate_lock = threading.Lock()
    _recent_posts = {}

    def allowed_rate(self, route):
        # Best-effort single-process throttling; use an upstream rate limiter
        # for a public deployment. Forwarded IP headers are deliberately ignored.
        ip=self.client_address[0]
        key=(ip,route)
        now=time.monotonic()
        limit=12 if route=='/api/catnap/submit' else 45
        with Handler._rate_lock:
            records=[t for t in Handler._recent_posts.get(key,()) if now-t<60]
            if len(records)>=limit:
                return False
            records.append(now)
            Handler._recent_posts[key]=records
            if len(Handler._recent_posts)>2000:
                Handler._recent_posts={k:v for k,v in Handler._recent_posts.items() if v and now-v[-1]<60}
        return True

    def send_json(self, obj, status=200):
        encoded = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(encoded)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'DENY')
        self.end_headers()
        self.wfile.write(encoded)

    def send_asset(self, name, mime):
        path = ROOT / 'web' / name
        if not path.is_file():
            return self.send_json({'error': 'Asset unavailable'}, 404)
        content = path.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Content-Length', str(len(content)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cache-Control', 'no-cache')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; worker-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(content)

    def cookie_value(self,name):
        try:
            jar=SimpleCookie();jar.load(self.headers.get('Cookie',''))
            return jar[name].value if name in jar else ''
        except (CookieError,KeyError,ValueError):return ''

    def signed_user(self,db):
        return user_session(db,self.cookie_value(COOKIE))

    def cookie_header(self,name,value,max_age,callback=False):
        secure='; Secure' if self.google_redirect_uri.startswith('https://') else ''
        path='/auth/google/callback' if callback else '/'
        return f'{name}={value}; Path={path}; Max-Age={max_age}; HttpOnly; SameSite=Lax'+secure

    def redirect(self,url,cookies=()):
        self.send_response(302)
        self.send_header('Location',url)
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        for cookie in cookies:self.send_header('Set-Cookie',cookie)
        self.send_header('Content-Length','0')
        self.end_headers()

    def oauth_callback(self,params):
        if not self.google_client_id:return self.send_json({'error':'Sign-in not configured'},404)
        if params.get('error'):
            return self.send_json({'error':'Google sign-in was not completed'},400)
        code=params.get('code',[''])[0];state=params.get('state',[''])[0]
        if len(code)>4096 or len(state)>256 or not code:
            return self.send_json({'error':'Invalid OAuth callback'},400)
        try:
            with closing(connect(self.db_path)) as db:
                token=finish_login(db,state,self.cookie_value(FLOW_COOKIE),code,
                    self.google_client_id,self.google_client_secret,self.google_redirect_uri)
        except (ValueError,KeyError,ImportError,OSError,TimeoutError) as exc:
            self.log_error('OAuth callback failed: %s',type(exc).__name__)
            return self.send_json({'error':'Google sign-in could not be verified'},401)
        return self.redirect('/',[
            self.cookie_header(FLOW_COOKIE,'',0,callback=True),
            self.cookie_header(COOKIE,token,7*86400)])

    def admin_authorized(self):
        if not self.admin_token or len(self.admin_token)<24:
            return False
        credential=self.headers.get('Authorization','')
        expected='Bearer '+self.admin_token
        return hmac.compare_digest(credential,expected)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ASSETS:
            return self.send_asset(*ASSETS[u.path])
        if u.path=='/auth/google/start':
            if not self.google_client_id:return self.send_json({'error':'Google login not configured'},404)
            with closing(connect(self.db_path)) as db:
                url,state=login_request(db,self.google_client_id,self.google_redirect_uri)
            return self.redirect(url,[self.cookie_header(FLOW_COOKIE,state,600,callback=True)])
        if u.path=='/auth/google/callback':
            return self.oauth_callback(parse_qs(u.query))
        try:
            with closing(connect(self.db_path)) as db:
                params=parse_qs(u.query)
                if u.path=='/api/me':
                    user=self.signed_user(db)
                    return self.send_json({'signed_in':bool(user),
                        'login_available':bool(self.google_client_id),
                        'user':{'id':user['user_id'],'name':user['display_name'],'email':user['email']}
                        if user else None,'csrf':user['csrf'] if user else None})
                if u.path=='/api/me/view':
                    user=self.signed_user(db)
                    if not user:return self.send_json({'error':'Sign in required'},401)
                    return self.send_json({'settings':get_view(db,user['user_id'])})
                if u.path=='/api/me/queue':
                    user=self.signed_user(db)
                    if not user:return self.send_json({'error':'Sign in required'},401)
                    return self.send_json({'queue':user_queue(db,user['user_id'])})
                if u.path=='/api/telemetry':
                    return self.send_json(telemetry_dashboard(db,self.db_path))
                if u.path=='/api/me/telemetry':
                    user=self.signed_user(db)
                    if not user:return self.send_json({'error':'Sign in required'},401)
                    return self.send_json(telemetry_dashboard(db,self.db_path,actor=user['user_id']))
                if u.path=='/api/admin/telemetry/users':
                    if not self.admin_authorized():return self.send_json({'error':'Administrator bearer token required'},401)
                    return self.send_json(telemetry_dashboard(db,self.db_path,admin=True))
                if u.path == '/api/status':
                    return self.send_json(public_status(db))
                if u.path == '/api/atlas':
                    limit,offset=parse_page(params)
                    return self.send_json(atlas_snapshot(db,limit,offset,params.get('search',[''])[0]))
                if u.path == '/api/companies':
                    limit,offset=parse_page(params)
                    result,total=page_companies(db,limit,offset,params.get('search',[''])[0])
                    return self.send_json({'organizations':result,'total':total,'offset':offset,
                        'next_offset':offset+len(result) if offset+len(result)<total else None})
                if u.path == '/api/archive':
                    return self.send_json(archive(db))
                if u.path == '/api/queue':
                    return self.send_json(queue(db))
                if u.path == '/api/observations/jobs':
                    company_id=params.get('company_id',[None])[0]
                    if company_id and (len(company_id)>128 or '/' in company_id):raise ValueError('Invalid company ID')
                    return self.send_json({'jobs':observed_jobs(db,company_id),
                        'coordinator_enabled':self.observations_enabled,
                        'note':'News discovery and source attribution are NOT verification of organizational behavior'})
                if u.path == '/api/observations':
                    company_id=params.get('company_id',[None])[0]
                    if not company_id or len(company_id)>128 or '/' in company_id:raise ValueError('Valid organization required')
                    return self.send_json({'reports':public_observations(db,company_id),
                        'interpretation':'Publisher reporting or discovery lead only, never an established finding'})
                if u.path == '/api/admin/observations':
                    if not self.admin_authorized():return self.send_json({'error':'Administrator bearer token required'},401)
                    company_id=params.get('company_id',[None])[0]
                    return self.send_json({'reports':admin_observations(db,company_id)})
                if u.path == '/api/acquisition/jobs':
                    company_id=params.get('company_id',[None])[0]
                    if company_id and (len(company_id)>128 or '/' in company_id): raise ValueError('Invalid company ID')
                    return self.send_json({'jobs':public_job_list(db, company_id),
                        'coordinator_enabled':self.acquisition_enabled,
                        'requires_catnap':False,
                        'review_policy':'Fetched data and exact excerpts are not published automatically'})
                if u.path == '/api/admin/acquisition/sources':
                    if not self.admin_authorized():return self.send_json({'error':'Administrator bearer token required'},401)
                    return self.send_json({'sources':admin_source_queue(db)})
                if u.path == '/api/admin/session':
                    if not self.admin_authorized():return self.send_json({'error':'Administrator bearer token required'},401)
                    return self.send_json({'operator_authorized':True,'publication_requires_separate_review':True})
                if u.path == '/api/admin/acquisition/excerpts':
                    if not self.admin_authorized():return self.send_json({'error':'Administrator bearer token required'},401)
                    return self.send_json({'excerpts':admin_review_queue(db)})
                if u.path == '/api/catnap/submissions':
                    return self.send_json({'submissions': inbox(db), 'publication_status': 'unreviewed_inbox_only'})
                if u.path == '/api/ledger':
                    return self.send_json({'events': ledger(db), 'verification': verify(db)})
                if u.path == '/api/admin/research/suggestions':
                    if not self.admin_authorized():return self.send_json({'error':'Administrator bearer token required'},401)
                    return self.send_json({'suggestions':suggestions(db)})
                if u.path == '/api/admin/research/proposals':
                    if not self.admin_authorized():
                        return self.send_json({'error':'Administrator bearer token required'},401)
                    return self.send_json({'proposals':proposals(db)})
                if u.path.startswith('/api/company/'):
                    company_id = unquote(u.path[len('/api/company/'):])
                    if '/' in company_id or len(company_id)>128:
                        return self.send_json({'error':'Invalid company ID'},400)
                    detail = company_detail(db, company_id)
                    return self.send_json(detail, 200 if detail else 404)
        except (ValueError, TypeError) as exc:
            return self.send_json({'error':str(exc)},400)
        return self.send_json({'error':'Not found'},404)

    def do_POST(self):
        u=urlparse(self.path)
        routes={
            '/api/nominate','/api/preference','/api/catnap/submit','/api/research/suggest',
            '/api/catnap/claim','/api/catnap/release',
            '/api/admin/research/propose','/api/admin/research/review',
            '/api/admin/research/publish','/api/admin/catnap/review',
            '/api/admin/research/evidence-review','/api/admin/company/verify',
            '/api/acquisition/start','/api/admin/acquisition/forward','/api/admin/acquisition/reject',
            '/api/observations/start','/api/admin/observations/review',
            '/api/me/view','/api/me/queue','/auth/logout',
        }
        if u.path not in routes:
            return self.send_json({'error':'Not found'},404)
        if u.path.startswith('/api/admin/') and not self.admin_authorized():
            return self.send_json({'error':'Administrator bearer token required'},401)
        with closing(connect(self.db_path)) as authdb:
            actor=self.signed_user(authdb)
        if u.path.startswith('/api/me/') or u.path=='/auth/logout':
            if not actor:return self.send_json({'error':'Sign in required'},401)
        # Authenticated mutating actions require an explicit same-session CSRF
        # token. Guest workflows continue to function without Google login.
        if actor and not u.path.startswith('/api/admin/') and not hmac.compare_digest(self.headers.get('X-CCA-CSRF',''),actor['csrf']):
            return self.send_json({'error':'CSRF token required'},403)
        if not self.allowed_rate(u.path):return self.send_json({'error':'Rate limit exceeded; retry later'},429)
        if self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/json':
            return self.send_json({'error':'Content-Type must be application/json'},415)
        try:
            size=int(self.headers.get('Content-Length','0'))
            limit=131072 if u.path=='/api/catnap/submit' else 8192
            if not 0<size<=limit:
                return self.send_json({'error':f'Request must be 1–{limit} bytes'},413)
            data=json.loads(self.rfile.read(size))
            if not isinstance(data,dict):
                raise ValueError('Expected a JSON object')
            with closing(connect(self.db_path)) as db:
                if u.path=='/auth/logout':
                    user_logout(db,self.cookie_value(COOKIE))
                    self.send_response(200)
                    self.send_header('Set-Cookie',self.cookie_header(COOKIE,'',0))
                    self.send_header('Content-Type','application/json')
                    body=b'{"signed_in":false}'
                    self.send_header('Content-Length',str(len(body)))
                    self.send_header('Cache-Control','no-store')
                    self.end_headers();self.wfile.write(body);return
                if u.path=='/api/me/view':
                    set_view(db,actor['user_id'],data.get('settings'))
                    return self.send_json({'saved':True})
                if u.path=='/api/me/queue':
                    rows=set_queue(db,actor['user_id'],data.get('company_id'),data.get('focus','all'),
                        data.get('priority',3),data.get('remove') is True)
                    return self.send_json({'queue':rows})
                if u.path=='/api/observations/start':
                    return self.send_json(queue_observed(db,data.get('company_id'),data.get('priority',3),
                        retry=data.get('retry') is True,
                        requested_by_user_id=actor['user_id'] if actor else 'anonymous'))
                if u.path=='/api/admin/observations/review':
                    return self.send_json(review_report(db,data.get('lead_id'),data.get('decision'),data.get('note')))
                if u.path=='/api/catnap/submit':
                    return self.send_json(receive(db,data),201)
                if u.path=='/api/catnap/claim':
                    return self.send_json(claim(db,data.get('mode','commons'),data.get('company_id',''),data.get('focus','all')))
                if u.path=='/api/catnap/release':
                    return self.send_json(release(db,data.get('task_id'),data.get('lease_token')))
                if u.path=='/api/acquisition/start':
                    result=queue_acquisition(db,data.get('company_id'),data.get('focus','all'),
                        data.get('priority',3),data.get('seed_url',''),
                        requested_by_user_id=actor['user_id'] if actor else 'anonymous')
                    result['coordinator_enabled']=self.acquisition_enabled
                    if not self.acquisition_enabled:
                        result['message']+=' Server-side worker is disabled until CCA_CONTACT_EMAIL is configured.'
                    return self.send_json(result,201 if result['queued_new'] else 200)
                if u.path=='/api/admin/acquisition/reject':
                    return self.send_json(reject_excerpt(db,data.get('excerpt_id'),data.get('note')))
                if u.path=='/api/admin/acquisition/forward':
                    return self.send_json(send_excerpt_to_review(db,data.get('excerpt_id'),
                        data.get('domain'),data.get('modality')))
                if u.path=='/api/nominate':
                    company_id=nominate(db,data.get('name',''),data.get('ticker',''),data.get('jurisdiction',''))
                    queue_observed(db,company_id,3,requested_by_user_id=actor['user_id'] if actor else 'anonymous')
                    if self.acquisition_enabled:queue_acquisition(db,company_id,'all',3,requested_by_user_id=actor['user_id'] if actor else 'anonymous')
                    return self.send_json({'company_id':company_id,
                        'message':'Nomination shared; legal identity and sources not yet independently verified.'},201)
                if u.path=='/api/research/suggest':
                    return self.send_json(suggest_evidence(db,data.get('company_id'),data.get('domain'),
                         data.get('modality'),data.get('text'),data.get('source_url')),201)
                if u.path=='/api/preference':
                    return self.send_json(preference(db,data.get('company_id',''),data.get('focus','all'),
                        data.get('priority',3),data.get('requested_compute',False)),201)
                if u.path=='/api/admin/company/verify':
                    return self.send_json(verify_company_identity(db,data.get('company_id'),data.get('note')))
                if u.path=='/api/admin/research/evidence-review':
                    return self.send_json(review_evidence(db,data.get('suggestion_id'),data.get('decision'),data.get('note')))
                if u.path=='/api/admin/research/propose':
                    return self.send_json(propose(db,data.get('company_id'),data.get('version'),data.get('synopsis')),201)
                if u.path=='/api/admin/research/review':
                    return self.send_json(review(db,data.get('proposal_id'),data.get('decision'),data.get('note')))
                if u.path=='/api/admin/research/publish':
                    return self.send_json(publish_reviewed(db,data.get('proposal_id')))
                if u.path=='/api/admin/catnap/review':
                    return self.send_json(review_submission(db,data.get('submission_id'),data.get('decision'),data.get('note')))
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            return self.send_json({'error':str(exc)},400)
        except Exception as exc:
            # Do not disclose database state or paths to unauthenticated clients.
            self.log_error('Unhandled API exception: %s',exc)
            return self.send_json({'error':'Internal server error'},500)


def main():
    parser=argparse.ArgumentParser(description='Cybernetic Coherence Atlas v0.8.2 — Anchored Camera Gestures')
    parser.add_argument('--host',default='127.0.0.1')
    parser.add_argument('--port',type=int,default=8766)
    parser.add_argument('--db',default=str(ROOT/'data'/'commons.sqlite3'))
    parser.add_argument('--require-existing-db',action='store_true',
        help='Refuse startup unless --db resolves to an existing SQLite database (recommended for upgrades)')
    parser.add_argument('--admin-token-file',help='Path to protected file with a random 24+ character admin token')
    parser.add_argument('--contact-email',default=os.environ.get('CCA_CONTACT_EMAIL',''),help='Operator address for honest acquisition User-Agent; enables background acquisition')
    parser.add_argument('--allowed-source-host',action='append',default=[],help='Extra hostname for optional --source-host-policy restricted mode (repeatable)')
    parser.add_argument('--source-host-policy',choices=('public','restricted'),default='public',
                        help='public (default): eligible public HTTPS hosts; restricted: exact host allowlist')
    parser.add_argument('--disable-acquisition',action='store_true',help='Queue investigations without network acquisition')
    parser.add_argument('--google-client-id',default=os.environ.get('CCA_GOOGLE_CLIENT_ID',''),
                        help='Optional Google OAuth web client ID')
    parser.add_argument('--google-client-secret',default=os.environ.get('CCA_GOOGLE_CLIENT_SECRET',''),
                        help='Optional Google OAuth client secret; prefer environment variable')
    parser.add_argument('--google-redirect-uri',default=os.environ.get('CCA_GOOGLE_REDIRECT_URI',''),
                        help='Exact callback URI configured in Google Cloud (ends /auth/google/callback)')
    parser.add_argument('--disable-observations',action='store_true',help='Disable GDELT/news discovery (default enabled when contact email configured)')
    args=parser.parse_args()
    # Never pass an empty shell variable into sqlite3.connect(''): SQLite treats
    # that as a separate temporary database for each connection, causing an
    # apparently empty Atlas even though the original file remains untouched.
    if not args.db or not args.db.strip():
        parser.error('Database path is empty. Check: printf "OLD_DB=<%s>\\n" "$OLD_DB"; provide a full existing path to --db.')
    db_path=Path(args.db).expanduser().resolve()
    if db_path.exists() and not db_path.is_file():
        parser.error(f'Database path is not a file: {db_path}')
    if args.require_existing_db and not db_path.is_file():
        parser.error(f'Existing database not found at {db_path}; verify --db before upgrading.')
    if not db_path.exists():
        print(f'WARNING: No existing database at {db_path}; initializing a new Atlas.',flush=True)
    args.db=str(db_path)
    google_values=(bool(args.google_client_id),bool(args.google_client_secret),bool(args.google_redirect_uri))
    if any(google_values) and not all(google_values):parser.error('Google login requires client ID, secret and exact redirect URI')
    if all(google_values):
        r=urlsplit(args.google_redirect_uri)
        if r.path!='/auth/google/callback' or r.query or r.fragment or not (
            r.scheme=='https' or (r.scheme=='http' and r.hostname in ('127.0.0.1','localhost'))):
            parser.error('Google redirect must be HTTPS (or loopback HTTP) and end /auth/google/callback')
        try:import google.oauth2.id_token;import google.auth.transport.requests
        except ImportError:parser.error('Install optional Google identity dependencies from requirements-auth.txt')
    if args.admin_token_file:
        token_file=Path(args.admin_token_file).expanduser()
        if not token_file.is_file():parser.error(f'Administrator token file missing: {token_file}')
        secret=token_file.read_text().strip()
    else:
        secret=os.environ.get('CCA_ADMIN_TOKEN','').strip()
    if secret and len(secret)<24:
        parser.error('Administrator token must contain at least 24 characters (see --admin-token-file or CCA_ADMIN_TOKEN).')
    if args.admin_token_file:
        print(f'Operator bearer authentication: configured from {token_file.resolve()} ({len(secret)} characters); token not shown')
    else:
        print('Operator bearer authentication: '+('configured from CCA_ADMIN_TOKEN' if secret else 'disabled'))
    initialize(args.db).close()
    with closing(connect(args.db)) as check_db:
        n_companies=check_db.execute('SELECT COUNT(*) FROM companies').fetchone()[0]
    print(f'Atlas database: {args.db} | organizations: {n_companies}',flush=True)
    fetcher=None
    if args.contact_email and not args.disable_acquisition:
        fetcher=SafeFetcher(args.contact_email,args.allowed_source_host,host_policy=args.source_host_policy,telemetry_db=args.db)
    if fetcher:
        with closing(connect(args.db)) as db:bootstrap_acquisition(db)
    observations_enabled=bool(fetcher and not args.disable_observations)
    if observations_enabled:
        with closing(connect(args.db)) as db:bootstrap_observed(db)
    handler=type('PolyhedraHandler',(Handler,),{'db_path':Path(args.db),'admin_token':secret,
        'acquisition_enabled':bool(fetcher),'observations_enabled':observations_enabled,
        'google_client_id':args.google_client_id,'google_client_secret':args.google_client_secret,
        'google_redirect_uri':args.google_redirect_uri})
    server=ThreadingHTTPServer((args.host,args.port),handler)
    print(f'Cybernetic Coherence Atlas: http://{args.host}:{args.port} (single shared DB; admin API {"enabled" if secret else "disabled"}; acquisition {"enabled" if fetcher else "disabled"}; host policy {args.source_host_policy}; observed discovery {"enabled" if observations_enabled else "disabled"})')
    stop=threading.Event()
    metrics_thread=threading.Thread(target=telemetry_coordinator,args=(Path(args.db),stop),daemon=True,name='cca-telemetry')
    metrics_thread.start()
    geometry_thread=threading.Thread(target=run_geometry_coordinator,args=(Path(args.db),stop),daemon=True,name='cca-geometry')
    geometry_thread.start()
    replay_thread=threading.Thread(target=run_replay_coordinator,args=(Path(args.db),stop),daemon=True,name='cca-archive-replay')
    replay_thread.start()
    coordinator=None
    observer=None
    if observations_enabled:
        observer=threading.Thread(target=observed_coordinator,args=(Path(args.db),fetcher,stop),
                                  daemon=True,name='cca-observed-actions')
        observer.start()
    if fetcher:
        coordinator=threading.Thread(target=run_coordinator,args=(Path(args.db),fetcher,stop),daemon=True,name='cca-acquisition')
        coordinator.start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        stop.set()
        server.server_close()
        if coordinator:coordinator.join(timeout=5)
        if observer:observer.join(timeout=5)
        replay_thread.join(timeout=5)
        geometry_thread.join(timeout=5)
        metrics_thread.join(timeout=5)

if __name__=='__main__':main()
