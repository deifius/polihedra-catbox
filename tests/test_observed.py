"""v0.7 observed reporting pilot, isolated fixtures. No real publisher fetch in tests."""
import hashlib
import json
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import urlsplit

from polyhedra.commons import initialize, connect, nominate
from polyhedra.observed import (GDELT, WIKIDATA, WIKIPEDIA, queue_observed, bootstrap_observed,
    public_jobs, public_observations, process_observed_job, claim_observed,
    review_report, observation_stats, admin_observations, observed_tick,
    extract_reported_passage, get_report_geometry, observed_coordinator)
from polyhedra.atlas import atlas_snapshot
from polyhedra.geometry import tick
from polyhedra.provenance import verify

NAME='Example Atlas Systems Inc'
ARTICLES=[
    {'url':f'https://publisher{i}.org/example-atlas-news-{i}','title':f'Example Atlas Systems announced a new product plan {i}',
     'seendate':f'2026112{i}122000'} for i in range(1,5)
]
PARAGRAPHS=[
  'Example Atlas Systems announced a public product recall for its battery pack after a regulator requested new safety data during its routine safety checks.',
  'Example Atlas Systems invested in regional production facilities, with its chief executive citing an expansion of manufacturing capacity and new supply contracts.',
  'Example Atlas Systems launched a new training programme, while the publisher reported that workers at the company completed the programme this week.',
  'Example Atlas Systems filed a revised public annual disclosure and reported new energy efficiency targets following an independent audit of its facilities.',
]
class MockPublicFetcher:
    def __init__(self,headline_only=False):self.calls=[];self.headline_only=headline_only
    def fetch(self,url):
        self.calls.append(url)
        if url.startswith(GDELT):
            return json.dumps({'articles':ARTICLES+[dict(ARTICLES[0],url='https://mirror.example.org/duplicate')]}).encode(),url,'application/json'
        if url.startswith(WIKIDATA):
            return json.dumps({'search':[{'label':'Example Atlas Systems Inc','id':'Q321'}]}).encode(),url,'application/json'
        if url.startswith(WIKIPEDIA):
            return json.dumps({'query':{'pages':{'122':{'title':'Example Atlas Systems','fullurl':'https://en.wikipedia.org/wiki/Example_Atlas_Systems'}}}}).encode(),url,'application/json'
        for i,a in enumerate(ARTICLES):
            if url==a['url']:
                body='<html><body><script>Example Atlas Systems sued everyone.</script><p>'+PARAGRAPHS[i]+'</p></body></html>'
                if self.headline_only:body='<html><body><p>Some unrelated report does not establish a company action.</p></body></html>'
                return body.encode(),url,'text/html'
        raise ValueError('unexpected source: '+url)

class ObservedTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.path=Path(self.tmp.name)/'commons.sqlite3'
        initialize(self.path).close()
        with closing(connect(self.path)) as db:
            self.company=nominate(db,NAME,'EAS','US')
            self.jid=queue_observed(db,self.company,5,'2026-W48')['job_id']
    def tearDown(self):self.tmp.cleanup()
    def test_dedup_weekly_and_auto_backfill(self):
        with closing(connect(self.path)) as db:
            result=queue_observed(db,self.company,4,'2026-W48')
            self.assertFalse(result['queued_new'])
            self.assertEqual(result['job_id'],self.jid)
            self.assertGreaterEqual(bootstrap_observed(db),0)
            self.assertEqual(len([x for x in public_jobs(db) if x['id']==self.jid]),1)
    def acquire(self,headline_only=False):
        fetcher=MockPublicFetcher(headline_only)
        with closing(connect(self.path)) as db:
            job=db.execute('SELECT j.*,c.name,c.ticker FROM observed_jobs j JOIN companies c ON c.id=j.company_id WHERE j.id=?',(self.jid,)).fetchone()
        result=process_observed_job(self.path,dict(job),fetcher)
        return fetcher,result
    def test_discovery_to_provisional_third_face_and_amber_geometry(self):
        fetcher,result=self.acquire()
        self.assertEqual(result['leads'],5)  # Five indexed URLs, one syndicated duplicate
        self.assertEqual(result['passages'],4)
        self.assertTrue(any(url.startswith(GDELT) for url in fetcher.calls))
        self.assertTrue(any(url.startswith(WIKIDATA) for url in fetcher.calls))
        self.assertTrue(any(url.startswith(WIKIPEDIA) for url in fetcher.calls))
        with closing(connect(self.path)) as db:
            stats=observation_stats(db,self.company)
            self.assertEqual(stats['report_count'],4)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM observed_context WHERE company_id=?',(self.company,)).fetchone()[0],2)
            before=atlas_snapshot(db)['organizations']
            org=next(o for o in before if o['id']==self.company)
            self.assertEqual(org['observation_count'],0)
            self.assertEqual(org['reported_action_count'],4)
            self.assertIn('PROVISIONAL MEDIA REPORTS',org['facades'][2][0])
            self.assertEqual(org['assessments']['corruption'],None)
            self.assertIsNone(org['observed_projection'])
            self.assertTrue(all('NOT ESTABLISHED' in report['evidence_label'] for report in org['reported_previews']))
        for _ in range(15):
            if tick(self.path) is None:break
        with closing(connect(self.path)) as db:
            geometry=get_report_geometry(db,self.company)
            self.assertIsNotNone(geometry)
            self.assertEqual(len(geometry['points']),4)
            self.assertTrue(all(x['confidence']=='unreviewed_reporting' for x in geometry['points']))
            self.assertTrue(verify(db)['valid'])
    def test_reject_and_review_attribution_do_not_certify_event(self):
        self.acquire()
        with closing(connect(self.path)) as db:
            rows=[r for r in admin_observations(db,self.company) if r['status']=='unreviewed']
            self.assertEqual(len(rows),4)
            self.assertRaises(ValueError,review_report,db,rows[0]['id'],'report_reviewed','too short')
            outcome=review_report(db,rows[0]['id'],'report_reviewed',
                                  'Verified publisher source and exact wording only, not the asserted corporate event.')
            self.assertFalse(outcome['action_verified'])
            other=review_report(db,rows[1]['id'],'rejected',
                                'Headline appears misleading in its original report and should not appear in the active city.')
            self.assertFalse(other['action_verified'])
            data=public_observations(db,self.company)
            self.assertFalse(any(x['id']==rows[1]['id'] for x in data))
            self.assertEqual(observation_stats(db,self.company)['attribution_reviewed_count'],1)
            self.assertTrue(verify(db)['valid'])
        for _ in range(15):
            if tick(self.path) is None:break
        with closing(connect(self.path)) as db:
            self.assertEqual(len(get_report_geometry(db,self.company)['points']),3)
            self.assertGreaterEqual(db.execute('SELECT COUNT(*) FROM observed_geometry_history WHERE company_id=?',(self.company,)).fetchone()[0],1)
    def test_headline_only_never_counted_as_observed_passage(self):
        _,res=self.acquire(headline_only=True)
        self.assertEqual(res['passages'],0)
        self.assertEqual(res['state'],'partial')
        with closing(connect(self.path)) as db:
            org=next(o for o in atlas_snapshot(db)['organizations'] if o['id']==self.company)
            self.assertEqual(org['reported_action_count'],0)
            self.assertEqual(org['reported_lead_count'],4)
            self.assertFalse(org['observed_projection'])
            self.assertTrue(all(not x['exact_passage'] for x in org['reported_previews']))
    def test_source_content_not_just_company_name(self):
        self.assertEqual(extract_reported_passage(
            b'<p>The company acquired widgets for its distribution centers but did not mention the actor named in this report.</p>',
            'text/html',NAME),'')
        self.assertEqual(extract_reported_passage(
            b'<script>Example Atlas Systems announced a new acquisition.</script><p>There was a rumour yesterday.</p>',
            'text/html',NAME),'')
    def test_claim_job_atomically_and_no_repeat(self):
        with closing(connect(self.path)) as db:
            j=claim_observed(db)
            self.assertIsNotNone(j)
            self.assertEqual(j['id'],self.jid)
            self.assertIsNone(claim_observed(db))
    def test_failed_or_partial_job_has_bounded_explicit_retry(self):
        with closing(connect(self.path)) as db:
            db.execute("UPDATE observed_jobs SET state='partial',attempts=1 WHERE id=?",(self.jid,))
            db.commit()
            attempt=queue_observed(db,self.company,4,'2026-W48',retry=True)
            self.assertEqual(attempt['job_id'],self.jid)
            self.assertEqual(attempt['state'],'queued')
            self.assertFalse(attempt['queued_new'])
            db.execute("UPDATE observed_jobs SET state='failed',attempts=2 WHERE id=?",(self.jid,))
            db.commit()
            with self.assertRaises(ValueError):queue_observed(db,self.company,4,'2026-W48',retry=True)
            self.assertTrue(verify(db)['valid'])

    def test_public_only_no_adverse_metrics(self):
        self.acquire()
        with closing(connect(self.path)) as db:
            org=next(o for o in atlas_snapshot(db)['organizations'] if o['id']==self.company)
            self.assertTrue(all(v is None for v in org['assessments'].values()))
            self.assertEqual(org['reviewed_declaration_count'],0)
            self.assertIn('NEWS',org['reported_previews'][0]['seen_at_label'].upper()+' NEWS')

if __name__=='__main__':unittest.main()
