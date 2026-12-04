"""v0.7.2 regression: recover archived SEC HTML, preserve human review & dedup."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from polyhedra.commons import initialize, connect, nominate
from polyhedra.acquisition import (
    extract_candidates, store_document, reprocess_archived_sources,
    EXTRACTOR_VERSION, admin_source_queue, init_acquisition,
)
from polyhedra.coverage import coverage
from polyhedra.observed import extract_reported_passage, public_jobs, queue_observed
from polyhedra.provenance import verify
from polyhedra.atlas import atlas_snapshot

NESTED_10K = b'''<!DOCTYPE html><html><head><title>Form 10-K</title></head><body>
<div class="document"><div><span>ITEM 1. BUSINESS</span></div>
<div style="text-align:justify"><span>Our four guiding principles are customer obsession, invention, operational excellence, and long-term thinking. We prioritize our customers and seek long-term growth through continuous improvement.</span></div>
<div><span>Human Capital</span></div><div><span>Our workforce is central to delivering on our mission, and our human capital program includes annual employee training and workplace safety initiatives.</span></div>
</div></body></html>'''
PUBLISHER=b'''<html><body><article><h1>Acme has announced a facility investment</h1>
<div><span>The company announced a substantial manufacturing facility investment and said it will expand its workforce during the next calendar year.</span></div>
</article></body></html>'''

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.path=Path(self.tmp.name)/'commons.sqlite3'
        initialize(self.path).close()
        with closing(connect(self.path)) as db:
            self.cid=nominate(db,'Acme Corporation','ACME','United States')
            self.jobs=[]
            for focus in ('all','finance'):
                db.execute("INSERT INTO acquisition_jobs(company_id,focus,priority,created_at,updated_at,state) VALUES(?,?,?,?,?,'awaiting_review')",
                           (self.cid,focus,3,'2026-11-01T00:00:00+00:00','2026-11-01T00:00:00+00:00'))
                self.jobs.append(db.execute('SELECT last_insert_rowid()').fetchone()[0])
            db.commit()
    def tearDown(self):self.tmp.cleanup()

    def test_div_only_sec_10k_extracts_claims_not_publications(self):
        candidates,diag=extract_candidates(NESTED_10K,'text/html',with_diagnostics=True)
        self.assertGreaterEqual(len(candidates),2)
        self.assertTrue(any('customer obsession' in t for t,_ in candidates))
        self.assertTrue(any('human capital' in t.lower() for t,_ in candidates))
        self.assertGreater(diag['blocks_seen'],0)

    def test_replays_archived_sources_once_and_keeps_decisions(self):
        sha=hashlib.sha256(NESTED_10K).hexdigest()
        folder=self.path.parent/'acquisition-blobs';folder.mkdir()
        (folder/(sha+'.bin')).write_bytes(NESTED_10K)
        with closing(connect(self.path)) as db:
            for job_id in self.jobs:
                db.execute('''INSERT INTO acquired_sources(job_id,url,sha256,content_type,bytes,fetched_at,kind)
                  VALUES(?,?,?,?,?,?,?)''', (job_id,'https://www.sec.gov/Archives/edgar/data/123/acme-10k.htm',sha,
                  'text/html',len(NESTED_10K),'2026-11-01T00:00:00+00:00','sec-primary-filing'))
            db.commit()
        result=reprocess_archived_sources(self.path,3)
        self.assertEqual(len(result),2)
        self.assertGreater(sum(c for _,c in result),0)
        with closing(connect(self.path)) as db:
            c=coverage(db,self.cid)
            self.assertEqual(c['substantive_sources'],1)
            self.assertEqual(c['metadata_indexes'],0)
            self.assertGreater(c['candidate_excerpts'],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM propositions WHERE company_id=?',(self.cid,)).fetchone()[0],0)
            self.assertTrue(verify(db)['valid'])
            items=admin_source_queue(db)
            self.assertEqual(len(items),2)
            self.assertEqual(items[0]['extractor_version'],EXTRACTOR_VERSION)
            self.assertTrue(items[0]['extraction_diagnostics'])
            first=db.execute('SELECT id FROM acquisition_excerpts ORDER BY id LIMIT 1').fetchone()[0]
            db.execute("UPDATE acquisition_excerpts SET status='rejected' WHERE id=?",(first,));db.commit()
        self.assertEqual(reprocess_archived_sources(self.path,3),[])
        with closing(connect(self.path)) as db:
            self.assertEqual(db.execute('SELECT status FROM acquisition_excerpts WHERE id=?',(first,)).fetchone()[0],'rejected')
            self.assertTrue(verify(db)['valid'])

    def test_news_article_headline_attribution_not_action_truth(self):
        self.assertIn('The company announced',extract_reported_passage(PUBLISHER,'text/html','Acme Corporation',
            'Acme has announced a facility investment'))
        self.assertEqual(extract_reported_passage(PUBLISHER,'text/html','Other Corporation',
            'Another unrelated headline'), '')

    def test_reporting_retry_next_cycle_context(self):
        with closing(connect(self.path)) as db:
            result=queue_observed(db,self.cid,5,cycle='2026-W48')
            db.execute("UPDATE observed_jobs SET state='partial',attempts=2 WHERE id=?",(result['job_id'],));db.commit()
            record=public_jobs(db,self.cid)[0]
            self.assertEqual(record['next_cycle_date'],'2026-11-30')
            self.assertTrue(record['retry_exhausted'])
            self.assertFalse(record['can_retry'])

if __name__=='__main__':unittest.main()
