"""Telemetry and optional Google OIDC user-state regression tests.

The sign-in test injects a trusted token verifier and exchange response: it
verifies our state/nonce/session handling, not Google's live endpoints.
"""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import json
import sqlite3

from polyhedra.commons import initialize, connect
from polyhedra.identity import (login_request, finish_login, get_view, set_view,
    user_queue, set_queue, session, logout)
from polyhedra.telemetry import (record_outbound, attributed,
    dashboard, sample_storage, storage_now)


class AtlasIdentityTests(TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.db_path=Path(self.tmp.name)/'commons.sqlite3'
        initialize(self.db_path).close()

    def tearDown(self):self.tmp.cleanup()

    def signin(self, google_sub='118425911036919283444'):
        with closing(connect(self.db_path)) as db:
            url,state=login_request(db,'test-client','http://127.0.0.1:8766/auth/google/callback')
            self.assertIn('code_challenge_method=S256',url)
            nonce=db.execute('SELECT nonce FROM oauth_flows').fetchone()[0]
            def verify(token,client_id):
                self.assertEqual(token,'TEST_SIGNED_TOKEN')
                self.assertEqual(client_id,'test-client')
                return {'sub':google_sub,'email_verified':True,'email':'user@example.org',
                    'name':'Research Contributor','nonce':nonce,'iss':'https://accounts.google.com'}
            cookie=finish_login(db,state,state,'unused-code','test-client','test-secret',
                'http://127.0.0.1:8766/auth/google/callback',verify=verify,
                exchange=lambda code,verifier:{'id_token':'TEST_SIGNED_TOKEN'})
            self.assertEqual(db.execute('SELECT COUNT(*) FROM oauth_flows').fetchone()[0],0)
            self.assertIsNotNone(session(db,cookie))
            return cookie,session(db,cookie)['user_id']

    def test_signin_save_view_and_personal_queue(self):
        cookie,user_id=self.signin()
        with closing(connect(self.db_path)) as db:
            self.assertIsNotNone(session(db,cookie)['csrf'])
            set_view(db,user_id,{'mode':'real','layout':'semantic','hiddenReal':['microsoft']})
            self.assertEqual(get_view(db,user_id)['layout'],'semantic')
            set_queue(db,user_id,'vaisala','governance',5)
            self.assertEqual(len(user_queue(db,user_id)),1)
            set_queue(db,user_id,'vaisala','governance',5,remove=True)
            self.assertEqual(user_queue(db,user_id),[])
            logout(db,cookie)
            self.assertIsNone(session(db,cookie))

    def test_user_data_isolated_and_state_replay_blocked(self):
        cookie,user=self.signin()
        with closing(connect(self.db_path)) as db:
            set_view(db,user,{'mode':'real'})
            self.assertIsNone(get_view(db,'another-user'))
            self.assertEqual(user_queue(db,'another-user'),[])
            with self.assertRaises(ValueError):set_view(db,user,{'evil_property':'x'})
            with self.assertRaises(ValueError):set_queue(db,user,'not-a-company','all',3)
            with self.assertRaises(ValueError):finish_login(db,'forged','forged','code',
                'id','secret','http://127.0.0.1:8766/auth/google/callback')

    def test_nonce_mismatch_rejects_login(self):
        with closing(connect(self.db_path)) as db:
            url,state=login_request(db,'test-client','http://127.0.0.1:8766/auth/google/callback')
            with self.assertRaisesRegex(ValueError,'nonce'):
                finish_login(db,state,state,'code','test-client','test-secret',
                    'http://127.0.0.1:8766/auth/google/callback',
                    verify=lambda token,client:{'sub':'118425911036919283444',
                        'nonce':'wrong','iss':'https://accounts.google.com'},
                    exchange=lambda code,v:{'id_token':'TEST_SIGNED_TOKEN'})
            self.assertEqual(db.execute('SELECT COUNT(*) FROM atlas_sessions').fetchone()[0],0)

    def test_migration_is_idempotent(self):
        self.signin()
        initialize(self.db_path).close()
        with closing(connect(self.db_path)) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM atlas_users').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM companies').fetchone()[0],1)


class AtlasTelemetryTests(TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.db_path=Path(self.tmp.name)/'commons.sqlite3'
        initialize(self.db_path).close()

    def tearDown(self):self.tmp.cleanup()

    def test_storage_counts_blobs_and_aggregate_bytes(self):
        a=self.db_path.parent/'acquisition-blobs';a.mkdir()
        (a/'a.bin').write_bytes(b'downloaded'*30)
        with closing(connect(self.db_path)) as db:
            current=sample_storage(db,self.db_path)
            self.assertEqual(current['acquisition_files'],1)
            self.assertEqual(current['acquisition_bytes'],300)
            self.assertEqual(current['companies'],1)
            stats=dashboard(db,self.db_path)
            self.assertGreaterEqual(stats['total_disk_bytes'],300)
            self.assertTrue(stats['storage_history'])

    def test_attributed_network_without_raw_urls(self):
        with attributed('contributor1','acquisition'):
            record_outbound(self.db_path,'www.microsoft.com','ok',300,22)
            record_outbound(self.db_path,'www.microsoft.com','ok',100,12)
        with attributed('system','reporting'):
            record_outbound(self.db_path,'publisher.example','failed',0,200)
        with closing(connect(self.db_path)) as db:
            private=dashboard(db,self.db_path,actor='contributor1')
            self.assertEqual(private['outbound_60m'],2)
            self.assertEqual(sum(r['bytes'] for r in private['network_minute']),400)
            aggregate=dashboard(db,self.db_path)
            self.assertEqual(aggregate['outbound_60m'],3)
            self.assertNotIn('initiated_by',str(aggregate['network_minute']))
            self.assertEqual(db.execute('SELECT COUNT(*) FROM network_minute').fetchone()[0],2)
            admin=dashboard(db,self.db_path,admin=True)
            self.assertEqual(sum(r['requests'] for r in admin['per_initiator']),3)
            self.assertIn('contributor1',{r['initiated_by'] for r in admin['per_initiator']})
            self.assertNotIn('per_initiator',aggregate)

    def test_migration_retains_existing_research(self):
        with closing(connect(self.db_path)) as db:
            db.execute('INSERT INTO companies VALUES (?,?,?,?,?,?,?)',
                 ('other','Example Research Company','EX','US',0,'requested','now'))
            db.commit()
        initialize(self.db_path).close()
        with closing(connect(self.db_path)) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM companies').fetchone()[0],2)
            self.assertIn('ok',db.execute('PRAGMA integrity_check').fetchone()[0])

class AtlasAccountHTTPTests(TestCase):
    def setUp(self):
        from http.server import ThreadingHTTPServer
        from threading import Thread
        from polyhedra.webapp import Handler
        self.tmp=TemporaryDirectory()
        self.db_path=Path(self.tmp.name)/'commons.sqlite3'
        initialize(self.db_path).close()
        handler=type('TestAccountHandler',(Handler,),{
            'db_path':self.db_path,'google_client_id':'','google_client_secret':'',
            'google_redirect_uri':'','admin_token':'','acquisition_enabled':False,
            'observations_enabled':False,'log_message':lambda *args:None})
        self.server=ThreadingHTTPServer(('127.0.0.1',0),handler)
        self.url=f'http://127.0.0.1:{self.server.server_port}'
        self.thread=Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown();self.thread.join(2);self.server.server_close();self.tmp.cleanup()

    def call(self,path,method='GET',data=None,cookie=None,csrf=None):
        from urllib.request import Request,urlopen
        from urllib.error import HTTPError
        headers={}
        if cookie:headers['Cookie']='cca_session='+cookie
        if csrf:headers['X-CCA-CSRF']=csrf
        if method=='POST':headers['Content-Type']='application/json'
        req=Request(self.url+path,method=method,headers=headers,
            data=json.dumps(data).encode() if method=='POST' else None)
        try:
            with urlopen(req,timeout=3) as resp:return resp.status,json.load(resp)
        except HTTPError as exc:
            return exc.code,json.load(exc)

    def test_public_telemetry_and_protected_user_routes(self):
        code,info=self.call('/api/telemetry')
        self.assertEqual(code,200)
        self.assertEqual(info['storage']['companies'],1)
        self.assertIn('total_disk_bytes',info)
        self.assertEqual(self.call('/api/me')[1]['signed_in'],False)
        self.assertEqual(self.call('/api/me/view')[0],401)
        self.assertEqual(self.call('/api/me/queue')[0],401)
        self.assertEqual(self.call('/api/admin/telemetry/users')[0],401)

    def test_csrf_and_private_view_over_http(self):
        # Establish a session through the same verified mock-token path.
        with closing(connect(self.db_path)) as db:
            url,state=login_request(db,'test-client',self.url+'/auth/google/callback')
            nonce=db.execute('SELECT nonce FROM oauth_flows').fetchone()[0]
            cookie=finish_login(db,state,state,'code','test-client','secret',
                self.url+'/auth/google/callback',
                verify=lambda token,client:{'sub':'118425911036919283444',
                      'nonce':nonce,'iss':'https://accounts.google.com'},
                exchange=lambda code,v:{'id_token':'TOKEN'})
        code,info=self.call('/api/me',cookie=cookie)
        self.assertEqual(code,200)
        csrf=info['csrf']
        self.assertEqual(self.call('/api/me/view',method='POST',cookie=cookie,
                          data={'settings':{'mode':'real'}})[0],403)
        self.assertEqual(self.call('/api/me/view',method='POST',cookie=cookie,csrf=csrf,
                          data={'settings':{'mode':'real'}})[0],200)
        self.assertEqual(self.call('/api/me/view',cookie=cookie)[1]['settings'],{'mode':'real'})
        self.assertEqual(self.call('/api/me/view')[0],401)
        self.assertEqual(self.call('/api/me/queue',method='POST',cookie=cookie,csrf=csrf,
                          data={'company_id':'vaisala','focus':'all','priority':5})[0],200)
        self.assertEqual(len(self.call('/api/me/queue',cookie=cookie)[1]['queue']),1)
        self.assertEqual(self.call('/auth/logout',method='POST',cookie=cookie,csrf=csrf,data={})[0],200)
        self.assertEqual(self.call('/api/me',cookie=cookie)[1]['signed_in'],False)


class AtlasStartupSafetyTests(TestCase):
    def test_empty_db_path_is_rejected_before_sqlite_initialization(self):
        import subprocess,sys
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run([sys.executable,'-m','polyhedra.webapp','--db',''],
                              cwd=root,capture_output=True,text=True,timeout=8)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('Database path is empty',result.stderr)

    def test_missing_db_rejected_when_require_existing(self):
        import subprocess,sys
        root=Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as td:
            absent=str(Path(td)/'missing.sqlite3')
            result=subprocess.run([sys.executable,'-m','polyhedra.webapp',
                '--db',absent,'--require-existing-db'],cwd=root,
                capture_output=True,text=True,timeout=8)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('Existing database not found',result.stderr)
            self.assertFalse(Path(absent).exists())
