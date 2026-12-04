"""Optional Google OpenID Connect sign-in and per-user Atlas state.

No Google access/refresh tokens are retained. The Google ID token must be
verified against Google's keys, issuer, audience, expiration, and nonce before
using its stable `sub` identity. Email addresses are not account identifiers.
"""
import base64
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
import re
import secrets
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .commons import utcnow, FOCI

COOKIE='cca_session'
FLOW_COOKIE='cca_oidc_flow'

def init_identity(db):
    db.executescript('''
    CREATE TABLE IF NOT EXISTS atlas_users (
      id TEXT PRIMARY KEY, google_sub TEXT NOT NULL UNIQUE,
      email TEXT NOT NULL, display_name TEXT NOT NULL,
      created_at TEXT NOT NULL, last_login_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS atlas_sessions (
      token_sha256 TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES atlas_users(id),
      csrf TEXT NOT NULL, expires_at INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS oauth_flows (
      state_sha256 TEXT PRIMARY KEY, code_verifier TEXT NOT NULL,
      nonce TEXT NOT NULL, expires_at INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS user_views (
      user_id TEXT PRIMARY KEY REFERENCES atlas_users(id),
      settings_json TEXT NOT NULL, updated_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS user_research_queue (
      user_id TEXT NOT NULL REFERENCES atlas_users(id),
      company_id TEXT NOT NULL REFERENCES companies(id),
      focus TEXT NOT NULL, priority INTEGER NOT NULL CHECK(priority BETWEEN 1 AND 5),
      created_at TEXT NOT NULL, PRIMARY KEY(user_id,company_id,focus)
    );
    ''')
    db.commit()

def sha(v):return hashlib.sha256(v.encode()).hexdigest()
def pkce(v):return base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b'=').decode()
def redirect_secure(uri):return uri.startswith('https://')

def login_request(db,client_id,redirect_uri):
    state=secrets.token_urlsafe(32);nonce=secrets.token_urlsafe(32)
    verifier=secrets.token_urlsafe(48)
    now=int(datetime.now(timezone.utc).timestamp())
    with db:
        db.execute('DELETE FROM oauth_flows WHERE expires_at<?',(now,))
        db.execute('INSERT INTO oauth_flows VALUES (?,?,?,?)',(sha(state),verifier,nonce,now+600))
    query=urlencode({'client_id':client_id,'redirect_uri':redirect_uri,'response_type':'code',
           'scope':'openid email profile','state':state,'nonce':nonce,'code_challenge':pkce(verifier),
           'code_challenge_method':'S256','prompt':'select_account'})
    return ('https://accounts.google.com/o/oauth2/v2/auth?'+query,state)

def verify_google_id_token(token,client_id):
    # This package is required only if sign-in is configured.
    from google.oauth2 import id_token
    from google.auth.transport import requests
    return id_token.verify_oauth2_token(token,requests.Request(),client_id)

def finish_login(db,state,cookie_state,code,client_id,client_secret,redirect_uri,verify=None,exchange=None):
    if not state or not cookie_state or not secrets.compare_digest(state,cookie_state):
        raise ValueError('OAuth state mismatch')
    now=int(datetime.now(timezone.utc).timestamp())
    with db:
        row=db.execute('SELECT * FROM oauth_flows WHERE state_sha256=? AND expires_at>?',(sha(state),now)).fetchone()
        if not row:raise ValueError('Expired or used OAuth state')
        db.execute('DELETE FROM oauth_flows WHERE state_sha256=?',(sha(state),))
    if exchange is None:
        body=urlencode({'code':code,'client_id':client_id,'client_secret':client_secret,
            'redirect_uri':redirect_uri,'grant_type':'authorization_code',
            'code_verifier':row['code_verifier']}).encode()
        req=Request('https://oauth2.googleapis.com/token',data=body,
                    headers={'Content-Type':'application/x-www-form-urlencoded'},method='POST')
        with urlopen(req,timeout=12) as response:
            token_data=json.load(response)
    else:token_data=exchange(code,row['code_verifier'])
    if not token_data.get('id_token'):raise ValueError('Missing Google identity assertion')
    claims=(verify or verify_google_id_token)(token_data['id_token'],client_id)
    if claims.get('nonce')!=row['nonce']:raise ValueError('Google nonce mismatch')
    if claims.get('iss') not in ('accounts.google.com','https://accounts.google.com'):
        raise ValueError('Invalid Google issuer')
    sub=str(claims.get('sub',''))
    if not 1<=len(sub)<=255 or any(ord(ch)<33 or ord(ch)>126 for ch in sub):
        raise ValueError('Invalid Google subject')
    email=str(claims.get('email',''))[:254] if claims.get('email_verified') else ''
    name=str(claims.get('name',''))[:150]
    existing=db.execute('SELECT id FROM atlas_users WHERE google_sub=?',(sub,)).fetchone()
    user_id=existing['id'] if existing else secrets.token_hex(16)
    cookie=secrets.token_urlsafe(48);csrf=secrets.token_urlsafe(32)
    with db:
        db.execute('''INSERT INTO atlas_users VALUES(?,?,?,?,?,?)
          ON CONFLICT(google_sub) DO UPDATE SET email=excluded.email,
            display_name=excluded.display_name,last_login_at=excluded.last_login_at''',
          (user_id,sub,email,name,utcnow(),utcnow()))
        db.execute('DELETE FROM atlas_sessions WHERE expires_at<?',(now,))
        db.execute('INSERT INTO atlas_sessions VALUES(?,?,?,?)',(sha(cookie),user_id,csrf,now+7*86400))
    return cookie

def session(db,cookie):
    if not cookie or len(cookie)>256:return None
    now=int(datetime.now(timezone.utc).timestamp())
    row=db.execute('''SELECT s.user_id,s.csrf,u.display_name,u.email FROM atlas_sessions s
       JOIN atlas_users u ON u.id=s.user_id WHERE s.token_sha256=? AND s.expires_at>?''',
       (sha(cookie),now)).fetchone()
    return dict(row) if row else None

def logout(db,cookie):
    if cookie:
        with db:db.execute('DELETE FROM atlas_sessions WHERE token_sha256=?',(sha(cookie),))

def get_view(db,user):
    row=db.execute('SELECT settings_json FROM user_views WHERE user_id=?',(user,)).fetchone()
    return json.loads(row['settings_json']) if row else None

def set_view(db,user,settings):
    allowed={'mode','layout','x','y','z','nameLabels','heightMode','hiddenDemo','hiddenReal','spatialCollapsed'}
    if not isinstance(settings,dict) or set(settings)-allowed or len(json.dumps(settings))>20000:
        raise ValueError('Invalid view settings')
    if len(settings.get('hiddenReal',[]))>2000 or len(settings.get('hiddenDemo',[]))>2000:
        raise ValueError('Too many hidden organizations')
    with db:
        db.execute('''INSERT INTO user_views VALUES (?,?,?) ON CONFLICT(user_id)
          DO UPDATE SET settings_json=excluded.settings_json, updated_at=excluded.updated_at''',
          (user,json.dumps(settings),utcnow()))

def user_queue(db,user):
    return [dict(row) for row in db.execute('''SELECT q.company_id,c.name,q.focus,q.priority,q.created_at
        FROM user_research_queue q JOIN companies c ON c.id=q.company_id
        WHERE q.user_id=? ORDER BY q.priority DESC,q.created_at DESC''',(user,))]

def set_queue(db,user,company_id,focus,priority,remove=False):
    if not db.execute('SELECT 1 FROM companies WHERE id=?',(company_id,)).fetchone():
        raise ValueError('Organization not found')
    if focus not in FOCI:raise ValueError('Invalid research focus')
    if type(priority) is not int or not 1<=priority<=5:raise ValueError('Priority must be 1–5')
    with db:
        if remove:db.execute('DELETE FROM user_research_queue WHERE user_id=? AND company_id=? AND focus=?',(user,company_id,focus))
        else:db.execute('''INSERT INTO user_research_queue VALUES (?,?,?,?,?)
             ON CONFLICT(user_id,company_id,focus) DO UPDATE SET priority=excluded.priority''',
             (user,company_id,focus,priority,utcnow()))
    return user_queue(db,user)
