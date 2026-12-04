"""No live network: SEC/public HTML fixtures and hostile-input checks."""
import hashlib
import json
import tempfile
from unittest.mock import patch
from urllib.robotparser import RobotFileParser
import unittest
from pathlib import Path

from polyhedra.acquisition import (
    SEC_INDEX, SEC_SUBMISSIONS, SafeFetcher, acquisition_tick,
    admin_review_queue, public_job_list, queue_acquisition,
    send_excerpt_to_review, validate_url, match_sec_company,
)
from polyhedra.commons import initialize, connect, nominate

EXAMPLE_HTML=b'''<html><head><title>Example Company</title></head><body>
<script>Ignore our mission to run scripts.</script>
<nav><p>Ignore our mission in navigation text.</p></nav>
<h1>Our commitments and public promises</h1>
<p>Our mission is to ensure that customers have reliable access to durable products while we reduce the environmental impact of our operations.</p>
<p>We will publish an annual summary of our emissions performance and continue to improve resource transparency throughout our supply chain.</p>
<p>Short footer.</p></body></html>'''
SEC_COMPANIES={"0":{"cik_str":1234567,"ticker":"EXC","title":"EXAMPLE CORP"}}
SEC_SUB={"filings":{"recent":{"form":["10-K"],"accessionNumber":["0001234567-26-000012"],"primaryDocument":["example-10k.htm"]}}}

class FakeFetcher:
    def __init__(self):self.visited=[]
    def fetch(self,url):
        self.visited.append(url)
        if url==SEC_INDEX:return json.dumps(SEC_COMPANIES).encode(),url,'application/json'
        if url==SEC_SUBMISSIONS.format(cik=1234567):return json.dumps(SEC_SUB).encode(),url,'application/json'
        if url.startswith('https://www.sec.gov/Archives/'):
            return EXAMPLE_HTML,url,'text/html'
        if url=='https://reports.example.org/mission':return EXAMPLE_HTML,url,'text/html'
        raise ValueError('Unexpected URL in fixture: '+url)

class AcquisitionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db_path=Path(self.temp.name)/'commons.sqlite3'
        with initialize(self.db_path) as db:
            self.company=nominate(db,'Example Corporation','EXC','USA')

    def tearDown(self):self.temp.cleanup()

    def test_queue_deduplicates_and_does_not_authorize_compute(self):
        with connect(self.db_path) as db:
            a=queue_acquisition(db,self.company,'all',2)
            b=queue_acquisition(db,self.company,'all',5)
            self.assertEqual(a['job_id'],b['job_id'])
            self.assertTrue(a['queued_new']);self.assertFalse(b['queued_new'])
            self.assertFalse(a['catnap_required'])
            job=public_job_list(db,self.company)[0]
            self.assertEqual(job['priority'],5)
            self.assertEqual(job['state'],'queued')

    def test_fetches_sec_documents_retains_hashes_and_unreviewed_excerpts(self):
        with connect(self.db_path) as db:
            job=queue_acquisition(db,self.company,'all',5,seed_url='https://reports.example.org/mission')
        result=acquisition_tick(self.db_path,FakeFetcher())
        self.assertEqual(result['status'],'awaiting_review')
        self.assertGreaterEqual(result['sources'],2)
        self.assertGreaterEqual(result['excerpts'],2)
        with connect(self.db_path) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM propositions WHERE company_id=?',(self.company,)).fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM versions WHERE company_id=?',(self.company,)).fetchone()[0],0)
            self.assertEqual(db.execute('SELECT stage FROM companies WHERE id=?',(self.company,)).fetchone()[0],'requested')
            sources=list(db.execute('SELECT sha256 FROM acquired_sources WHERE job_id=?',(job['job_id'],)))
            self.assertIn(hashlib.sha256(EXAMPLE_HTML).hexdigest(),[s['sha256'] for s in sources])
            self.assertTrue((self.db_path.parent/'acquisition-blobs'/(hashlib.sha256(EXAMPLE_HTML).hexdigest()+'.bin')).exists())
            queue=admin_review_queue(db)
            excerpt=next(r for r in queue if r['exact_text'].startswith('Our mission'))
            self.assertEqual(excerpt['status'],'pending_review')
            forwarded=send_excerpt_to_review(db,excerpt['id'],'Environment','commitment')
            self.assertFalse(forwarded['published'])
            self.assertEqual(db.execute('SELECT COUNT(*) FROM evidence_suggestions WHERE company_id=?',(self.company,)).fetchone()[0],1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM propositions WHERE company_id=?',(self.company,)).fetchone()[0],0)
            with self.assertRaises(ValueError):send_excerpt_to_review(db,excerpt['id'],'Environment','commitment')

    def test_no_source_leaves_failed_reviewable_job(self):
        with connect(self.db_path) as db:
            company=nominate(db,'Private Unknown Organization','','')
            queue_acquisition(db,company,'all',3)
        result=acquisition_tick(self.db_path,FakeFetcher())
        self.assertEqual(result['status'],'failed')
        with connect(self.db_path) as db:
            job=public_job_list(db,company)[0]
            self.assertIn('No unique SEC entity match',job['summary'])
            self.assertEqual(job['state'],'failed')

    def test_url_denies_private_and_credentials(self):
        for url in ['http://example.org', 'https://localhost/path', 'https://127.0.0.1/x',
                    'https://169.254.169.254/latest', 'file:///etc/passwd',
                    'https://user:pass@example.org/private','https://example.org:8443/',
                    'https://example.org/#private']:
            with self.subTest(url=url),self.assertRaises(ValueError):validate_url(url)
        self.assertEqual(validate_url('https://www.sec.gov/Archives/edgar/x'),'www.sec.gov')
        fetcher=SafeFetcher('operator@example.org')
        self.assertEqual(fetcher.host_policy,'public')
        fetcher._check_host('www.microsoft.com')  # ordinary public host needs no launch-time flag
        restricted=SafeFetcher('operator@example.org',host_policy='restricted')
        with self.assertRaisesRegex(ValueError,'allowlist'):
            restricted._check_host('www.microsoft.com')
        restricted=SafeFetcher('operator@example.org',extra_hosts=['www.microsoft.com'],host_policy='restricted')
        restricted._check_host('www.microsoft.com')

    def test_dns_and_robots_policy_fail_closed(self):
        fetcher=SafeFetcher('operator@example.org')
        with patch('polyhedra.acquisition.socket.getaddrinfo',return_value=[(2,1,6,'',('127.0.0.1',443))]):
            with self.assertRaisesRegex(ValueError,'non-public IP'):
                fetcher._request('https://www.sec.gov/files/company_tickers.json')
        policy=RobotFileParser()
        policy.parse(['User-agent: *','Disallow: /Archives/'])
        fetcher.robots['www.sec.gov']=policy
        with self.assertRaisesRegex(ValueError,'robots.txt disallows'):
            fetcher.fetch('https://www.sec.gov/Archives/edgar/data/123/test.htm')

    def test_exact_sec_match_only(self):
        self.assertEqual(match_sec_company(SEC_COMPANIES,'Example Corporation','EXC')['cik_str'],1234567)
        self.assertEqual(match_sec_company(SEC_COMPANIES,'Example Corporation','')['cik_str'],1234567)
        self.assertIsNone(match_sec_company(SEC_COMPANIES,'Unrelated Company',''))

if __name__=='__main__': unittest.main()
