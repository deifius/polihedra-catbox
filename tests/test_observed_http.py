"""Observation API endpoints: public leads, authenticated reporting review."""
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer

from polyhedra.commons import initialize,connect,nominate
from polyhedra.observed import queue_observed
from polyhedra.webapp import Handler

class ObservedAPITests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.path=Path(self.tmp.name)/'commons.sqlite3'
        initialize(self.path).close()
        with closing(connect(self.path)) as db:
            self.org=nominate(db,'Example Reporting Corporation','EXM','US')
        handler=type('ObservedTestHandler',(Handler,),{'db_path':self.path,
            'admin_token':'secure-test-token-that-is-long-enough','observations_enabled':False})
        self.server=ThreadingHTTPServer(('127.0.0.1',0),handler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.base=f'http://127.0.0.1:{self.server.server_port}'
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join(timeout=3)
        self.tmp.cleanup()
    def request(self,path,data=None,auth=False):
        headers={}
        if auth:headers['Authorization']='Bearer secure-test-token-that-is-long-enough'
        if data is not None:headers['Content-Type']='application/json'
        req=Request(self.base+path,data=json.dumps(data).encode() if data is not None else None,headers=headers)
        with urlopen(req,timeout=4) as r:return r.status,json.loads(r.read())
    def test_queue_public_and_private_review_separated(self):
        code,data=self.request('/api/observations/start',{'company_id':self.org,'priority':4})
        self.assertEqual(code,200);self.assertTrue(data['queued_new'])
        _,again=self.request('/api/observations/start',{'company_id':self.org,'priority':5})
        self.assertFalse(again['queued_new']);self.assertEqual(again['job_id'],data['job_id'])
        code,public=self.request('/api/observations/jobs?company_id='+self.org)
        self.assertEqual(code,200)
        self.assertFalse(public['coordinator_enabled'])
        self.assertEqual(public['jobs'][0]['state'],'queued')
        _,articles=self.request('/api/observations?company_id='+self.org)
        self.assertEqual(articles['reports'],[])
        with self.assertRaises(HTTPError) as denied:
            self.request('/api/admin/observations')
        self.assertEqual(denied.exception.code,401)
        _,admin=self.request('/api/admin/observations',auth=True)
        self.assertEqual(admin['reports'],[])
        with self.assertRaises(HTTPError) as denied:
            self.request('/api/admin/observations/review',{'lead_id':1,'decision':'rejected','note':'No valid original publisher evidence.'})
        self.assertEqual(denied.exception.code,401)

if __name__=='__main__':unittest.main()
