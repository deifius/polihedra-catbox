import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from polyhedra.commons import initialize
from polyhedra.webapp import Handler
from polyhedra.submissions import source_rows, source_digest, tfidf_neighbors
from polyhedra.commons import connect

class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        db_path = Path(cls.tmp.name)/'web.sqlite3'
        initialize(db_path).close()
        handler = type('TestHandler',(Handler,),{'db_path':db_path})
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),handler)
        cls.base=f'http://127.0.0.1:{cls.server.server_port}'
        cls.thread=threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=4)
        cls.tmp.cleanup()

    def request(self,path,body=None):
        payload=json.dumps(body).encode() if body is not None else None
        headers={'Content-Type':'application/json'} if body is not None else {}
        with urlopen(Request(self.base+path,payload,headers=headers),timeout=3) as resp:
            return resp.status,resp.headers,resp.read()

    def test_assets_and_strict_policy(self):
        for asset in ('/', '/scene.js', '/app.js', '/style.css', '/catnap-worker.js'):
            status,headers,body=self.request(asset)
            self.assertEqual(status,200)
            self.assertTrue(len(body)>500)
            self.assertIn("script-src 'self'",headers['Content-Security-Policy'])

    def test_atlas_ledger_and_nominations(self):
        status,_,body=self.request('/api/atlas')
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body)['organizations'][0]['declaration_count'],50)
        status,_,body=self.request('/api/nominate',{'name':'Sample Research Group','ticker':'SRG','jurisdiction':'US'})
        self.assertEqual(status,201)
        company_id=json.loads(body)['company_id']
        status,_,body=self.request('/api/preference',{'company_id':company_id,'priority':5,'focus':'people'})
        self.assertEqual(status,201)
        self.assertFalse(json.loads(body)['compute_started'])
        status,_,body=self.request('/api/ledger')
        self.assertTrue(json.loads(body)['verification']['valid'])
        self.assertEqual(len(json.loads(body)['events']),3)  # Nomination also queues reporting discovery

    def test_server_research_acquisition_queue_is_independent_of_catnap(self):
        _,_,body=self.request('/api/nominate',{'name':'Acquisition Test Partner','ticker':'ATP','jurisdiction':'US'})
        company_id=json.loads(body)['company_id']
        status,_,body=self.request('/api/acquisition/start',{'company_id':company_id,'focus':'all','priority':5})
        self.assertEqual(status,201)
        result=json.loads(body)
        self.assertFalse(result['catnap_required'])
        self.assertFalse(result['coordinator_enabled'])
        self.assertEqual(result['state'],'queued')
        status,_,body=self.request('/api/acquisition/start',{'company_id':company_id,'focus':'all','priority':2})
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body)['job_id'],result['job_id'])
        status,_,body=self.request('/api/acquisition/jobs?company_id='+company_id)
        self.assertEqual(status,200)
        self.assertEqual(len(json.loads(body)['jobs']),1)
        with self.assertRaises(HTTPError) as exc:
            self.request('/api/admin/acquisition/excerpts')
        self.assertEqual(exc.exception.code,401)

    def test_browser_result_submission_endpoint(self):
        with connect(self.__class__.server.RequestHandlerClass.db_path) as db:
            rows=source_rows(db,'vaisala','all')
        result={'company_id':'vaisala','focus':'all','method':'browser_tfidf_bigram_cosine',
                'source_digest':source_digest(rows),'n_propositions':len(rows),
                'comparisons':len(rows)*(len(rows)-1),'neighbors':tfidf_neighbors(rows)}
        status,_,body=self.request('/api/catnap/submit',result)
        self.assertEqual(status,201)
        self.assertEqual(json.loads(body)['status'],'algorithmically_checked_pending_review')
        status,_,body=self.request('/api/catnap/submissions')
        self.assertEqual(len(json.loads(body)['submissions']),1)

    def test_no_static_path_traversal(self):
        with self.assertRaises(HTTPError) as exc:
            self.request('/api/company/unknown')
        self.assertEqual(exc.exception.code,404)
        with self.assertRaises(HTTPError) as exc:
            self.request('/README.md')
        self.assertEqual(exc.exception.code,404)

if __name__ == '__main__':
    unittest.main()
