"""Operator Desk integration: authenticated multi-stage publication, no live network."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from polyhedra.acquisition import admin_source_queue, queue_acquisition, store_document
from polyhedra.commons import connect, initialize, nominate
from polyhedra.webapp import Handler

TOKEN='operator-review-desk-integration-test-key-2026'
HTML=b'''<html><body>
<p>Our mission is to make public documents reliable and accessible across every part of our organization, and to publish progress.</p>
<p>We will provide accessible annual disclosures about our governance and our responsibility to public stakeholders.</p>
</body></html>'''

class OperatorDeskTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=TemporaryDirectory()
        cls.dbpath=Path(cls.tmp.name)/'commons.sqlite3'
        initialize(cls.dbpath).close()
        with closing(connect(cls.dbpath)) as db:
            cls.company=nominate(db,'Desk Test Organization','DSKT','US')
            j=queue_acquisition(db,cls.company,'all',5)
            job={'id':j['job_id']}
            store_document(db,cls.dbpath,job,'https://data.sec.gov/submissions/CIK0000001234.json',b'{"filings":{}}','application/json','sec-filings-index')
            store_document(db,cls.dbpath,job,'https://www.sec.gov/Archives/edgar/data/1234/test.htm',HTML,'text/html','sec-primary-filing')
            cls.expected_hash=hashlib.sha256(b'{"filings":{}}').hexdigest()
        handler=type('DeskHandler',(Handler,),{'db_path':cls.dbpath,'admin_token':TOKEN})
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),handler)
        cls.base=f'http://127.0.0.1:{cls.server.server_port}'
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join(timeout=3);cls.tmp.cleanup()

    def api(self,path,data=None,token=TOKEN):
        raw=json.dumps(data).encode() if data is not None else None
        headers={'Content-Type':'application/json'} if data is not None else {}
        if token:headers['Authorization']='Bearer '+token
        req=Request(self.base+path,raw,headers=headers)
        with urlopen(req,timeout=3) as response:return response.status,json.loads(response.read())

    def test_01_source_inventory_and_security(self):
        for path in ('/api/admin/session','/api/admin/acquisition/sources','/api/admin/acquisition/excerpts',
                     '/api/admin/research/suggestions','/api/admin/research/proposals'):
            with self.subTest(path=path),self.assertRaises(HTTPError) as unauthorized:
                self.api(path,token=None)
            self.assertEqual(unauthorized.exception.code,401)
        with self.assertRaises(HTTPError) as unauthorized_post:
            self.api('/api/admin/acquisition/reject',{'excerpt_id':1,'note':'Unauthorized rejection attempt must be denied.'},token=None)
        self.assertEqual(unauthorized_post.exception.code,401)
        status,body=self.api('/api/admin/session')
        self.assertEqual(status,200);self.assertTrue(body['operator_authorized'])
        status,inventory=self.api('/api/admin/acquisition/sources')
        self.assertEqual(status,200)
        sources=inventory['sources']
        self.assertEqual(len(sources),2)
        metadata=next(s for s in sources if s['kind']=='sec-filings-index')
        self.assertEqual(metadata['excerpt_count'],0)
        self.assertEqual(metadata['sha256'],self.expected_hash)
        self.assertEqual(metadata['company_id'],self.company)
        self.assertNotIn('raw_bytes',metadata)

    def test_02_to_05_two_stage_review_and_publication(self):
        _,body=self.api('/api/admin/acquisition/excerpts')
        excerpts=body['excerpts']
        self.assertGreaterEqual(len(excerpts),2)
        first,second=excerpts[:2]
        with self.assertRaises(HTTPError) as error:
            self.api('/api/admin/acquisition/reject',{'excerpt_id':first['id'],'note':'short'})
        self.assertEqual(error.exception.code,400)
        status,rejected=self.api('/api/admin/acquisition/reject',{'excerpt_id':first['id'],'note':'This excerpt does not belong in our reviewed declaration set.'})
        self.assertEqual(status,200);self.assertFalse(rejected['published'])
        with self.assertRaises(HTTPError) as duplicate:
            self.api('/api/admin/acquisition/forward',{'excerpt_id':first['id'],'domain':'Governance','modality':'value'})
        self.assertEqual(duplicate.exception.code,400)
        status,forwarded=self.api('/api/admin/acquisition/forward',{'excerpt_id':second['id'],'domain':'Governance','modality':'commitment'})
        self.assertEqual(status,200);self.assertFalse(forwarded['published'])
        sid=forwarded['source_review_id']
        _,details=self.api('/api/company/'+self.company)
        self.assertEqual(len(details['propositions']),0)
        _,sugs=self.api('/api/admin/research/suggestions')
        self.assertEqual(next(s for s in sugs['suggestions'] if s['id']==sid)['status'],'pending_review')
        status,reviewed=self.api('/api/admin/research/evidence-review',{'suggestion_id':sid,'decision':'approve','note':'Exact public source text independently checked and correctly classified.'})
        self.assertEqual(status,200);self.assertFalse(reviewed['published'])
        with self.assertRaises(HTTPError) as no_identity:
            self.api('/api/admin/research/propose',{'company_id':self.company,'version':'0.1-declarations','synopsis':'Source-based declarations only, no observed behavior or findings.'})
        self.assertEqual(no_identity.exception.code,400)
        status,verified=self.api('/api/admin/company/verify',{'company_id':self.company,'note':'Legal identity matched with official public filing and company registration.'})
        self.assertEqual(status,200);self.assertTrue(verified['operator_asserted'])
        status,proposed=self.api('/api/admin/research/propose',{'company_id':self.company,'version':'0.1-declarations','synopsis':'Reviewed public statement only. No independent behavioral observations or misconduct findings.'})
        self.assertEqual(status,201);self.assertFalse(proposed['published'])
        pid=proposed['proposal_id']
        with self.assertRaises(HTTPError) as no_review:
            self.api('/api/admin/research/publish',{'proposal_id':pid})
        self.assertEqual(no_review.exception.code,400)
        self.api('/api/admin/research/review',{'proposal_id':pid,'decision':'approve','note':'Evidence and publication scope independently checked; no behavioral assertions.'})
        status,published=self.api('/api/admin/research/publish',{'proposal_id':pid})
        self.assertEqual(status,200);self.assertTrue(published['operator_reviewed'])
        _,details=self.api('/api/company/'+self.company)
        self.assertEqual(len(details['propositions']),1)
        self.assertEqual(details['versions'][0]['version'],'0.1-declarations')
        _,ledger=self.api('/api/ledger')
        self.assertTrue(ledger['verification']['valid'])
        kinds={x['kind'] for x in ledger['events']}
        self.assertIn('acquisition_excerpt_rejected',kinds)
        self.assertIn('research_published',kinds)

if __name__=='__main__':unittest.main()
