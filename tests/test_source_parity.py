"""Multi-source research breadth: no fabricated claims, no uncontrolled crawling."""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from polyhedra.commons import connect, initialize, nominate
from polyhedra.acquisition import (SEC_INDEX, WIKIDATA_SEARCH, acquisition_tick,
                                   queue_acquisition, expansion_urls, wikidata_site_lead, bootstrap_acquisition)
from polyhedra.atlas import atlas_snapshot
from polyhedra.coverage import coverage
from polyhedra.provenance import verify
from polyhedra.acquisition import init_acquisition

SITE='https://www.example.org'
PAGE='''<html><nav>
<a href="/about/values">Our Values</a><a href="/about/mission">Our Mission</a>
<a href="/investors/strategy">Strategy and targets</a>
<a href="/sustainability">Sustainability</a>
<a href="/compliance/ethics">Ethics and governance</a>
<a href="/company/people">Our People</a><a href="/company/policies">Policies and standards</a>
<a href="https://elsewhere.org/about/values">Other Site Values</a>
<a href="https://www.example.org/login">Login Account</a>
<a href="/annual-report.pdf">Annual Report</a>
</nav>
<p>Our mission is to help customers achieve quality and sustainability through reliable services, and we publish our values and corporate governance policy online.</p>
</html>'''
POLICY='''<html><p>Our commitments include fair treatment of our customers and annual disclosure of our activities, targets, and corporate governance practices.</p></html>'''

class DiscoveryFetcher:
    def __init__(self):self.visited=[]
    def fetch(self,url):
        self.visited.append(url)
        if url.startswith(WIKIDATA_SEARCH):
            if 'wbsearchentities' in url:
                return json.dumps({'search':[{'id':'Q1234','label':'Example Atlas Corporation'}]}).encode(),url,'application/json'
            return json.dumps({'entities':{'Q1234':{'claims':{'P249':[{'mainsnak':{'datavalue':{'value':'EXA'}}}],
                                                'P856':[{'mainsnak':{'datavalue':{'value':SITE+'/about'}}}]}}}}).encode(),url,'application/json'
        if url==SEC_INDEX:return json.dumps([]).encode(),url,'application/json'
        if url==SITE+'/about':return PAGE.encode(),url,'text/html'
        if url.startswith(SITE):return POLICY.encode(),url,'text/html'
        raise ValueError('Unexpected URL '+url)

class SourceParityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.path=Path(self.tmp.name)/'shared.sqlite3'
        initialize(self.path).close()
        with closing(connect(self.path)) as db:self.cid=nominate(db,'Example Atlas Corporation','EXA','US')
    def tearDown(self):self.tmp.cleanup()
    def test_vaisala_reference_matches_the_bundled_50_paraphrases(self):
        with closing(connect(self.path)) as db:
            c=coverage(db,'vaisala')
            self.assertEqual((c['classified_propositions'],c['source_urls'],c['classified_domains']),(50,7,10))
            self.assertEqual(c['reviewed_propositions'],0)
            self.assertIn('analyst',c['reference']['provenance'].lower())
    def test_link_expansion_only_uses_public_same_site_topical_urls(self):
        urls=expansion_urls(PAGE.encode(),SITE+'/about')
        self.assertLessEqual(len(urls),6)
        self.assertTrue(urls)
        self.assertTrue(all(u.startswith(SITE+'/') for u,_ in urls))
        self.assertFalse(any('login' in u or 'pdf' in u or 'elsewhere' in u for u,_ in urls))
        self.assertEqual(len({kind for _,kind in urls}),len(urls))
    def test_wikidata_lead_expands_sources_provisionally_without_review(self):
        fetcher=DiscoveryFetcher()
        self.assertEqual(wikidata_site_lead(fetcher,'Example Atlas Corporation','EXA'),SITE+'/about')
        with closing(connect(self.path)) as db:queue_acquisition(db,self.cid,'all',5)
        result=acquisition_tick(self.path,fetcher)
        self.assertEqual(result['status'],'awaiting_review')
        self.assertGreaterEqual(result['sources'],5)
        self.assertEqual(result['excerpts'],2) # Identical linked page bodies are deduplicated by SHA-256
        self.assertFalse(any('elsewhere.org' in url for url in fetcher.visited))
        with closing(connect(self.path)) as db:
            c=coverage(db,self.cid)
            self.assertGreaterEqual(c['source_urls'],5)
            self.assertEqual(c['reviewed_propositions'],0)
            self.assertEqual(c['classified_propositions'],0)
            self.assertTrue(verify(db)['valid'])
            org=next(o for o in atlas_snapshot(db)['organizations'] if o['id']==self.cid)
            self.assertGreater(org['provisional_count'],0)
            self.assertEqual(org['declaration_count'],0)
            self.assertEqual(org['assessments']['corruption'],None)
            self.assertTrue(org['semantic_terms'])
    def test_bootstrap_research_one_time_and_legacy_job_migration(self):
        with closing(connect(self.path)) as db:
            task=queue_acquisition(db,self.cid,'all',4)
            db.execute("UPDATE acquisition_jobs SET acquisition_version=1,state='awaiting_review' WHERE id=?",(task['job_id'],))
            db.commit()
            self.assertEqual(bootstrap_acquisition(db),1)
            j=db.execute('SELECT state,acquisition_version FROM acquisition_jobs WHERE id=?',(task['job_id'],)).fetchone()
            self.assertEqual((j['state'],j['acquisition_version']),('queued',2))
            self.assertEqual(bootstrap_acquisition(db),0)
            self.assertTrue(verify(db)['valid'])
            new=nominate(db,'Another Nominee Corp','ANC','Canada')
            self.assertEqual(bootstrap_acquisition(db),1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM acquisition_jobs WHERE company_id=?',(new,)).fetchone()[0],1)

    def test_wikidata_ticker_mismatch_refuses_unverified_site(self):
        self.assertIsNone(wikidata_site_lead(DiscoveryFetcher(),'Example Atlas Corporation','OTHER'))

if __name__=='__main__':unittest.main()
