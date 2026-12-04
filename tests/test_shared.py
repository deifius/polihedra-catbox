"""v0.4 shared-archive, collaboration, publication and task-lease regressions."""
import concurrent.futures
import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from polyhedra.atlas import atlas_snapshot
from polyhedra.commons import company_detail, connect, initialize, nominate
from polyhedra.provenance import verify
from polyhedra.shared import (claim, release, propose, review, publish_reviewed,
    page_companies, public_status, review_evidence, suggest_evidence, verify_company_identity,
    review_submission, revision)
from polyhedra.submissions import source_rows, source_digest, tfidf_neighbors, receive
from polyhedra.webapp import Handler

SAMPLE_SOURCE = 'https://example.org/research/annual-report'


class SharedDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db_path=Path(self.tmp.name)/'shared.sqlite3'
        self.db=initialize(self.db_path)

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def test_paginated_search_covers_more_than_50_and_respects_wildcards(self):
        for i in range(170):
            nominate(self.db,f'Research Entity {i:04d}',f'T{i:04d}','US')
        allids=[]
        for offset in (0,50,100,150):
            rows,total=page_companies(self.db,50,offset)
            self.assertEqual(total,171)
            allids.extend(x['id'] for x in rows)
        self.assertEqual(len(set(allids)),171)
        self.assertEqual(len(atlas_snapshot(self.db,limit=150)['organizations']),150)
        self.assertEqual(len(atlas_snapshot(self.db,limit=150,offset=150)['organizations']),21)
        matched,n=page_companies(self.db,75,0,'Entity 0012')
        self.assertEqual(n,1)
        self.assertEqual(matched[0]['name'],'Research Entity 0012')
        escaped,n=page_companies(self.db,75,0,'Entity %')
        self.assertEqual(n,0)
        self.assertEqual(escaped,[])

    def test_multiple_connections_share_nominations_and_revisions(self):
        old=revision(self.db)
        company=nominate(self.db,'A Shared Research Organization','ASRO','US')
        with connect(self.db_path) as visitor2:
            self.assertEqual(page_companies(visitor2,50)[1],2)
            self.assertGreater(revision(visitor2),old)
            self.assertEqual(company_detail(visitor2,company)['name'],'A Shared Research Organization')

    def test_concurrent_claim_is_exclusive_and_releases(self):
        def take():
            db=connect(self.db_path)
            try:return claim(db,mode='directed',company_id='vaisala',focus='all')
            finally:db.close()
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            replies=list(executor.map(lambda _:take(),range(2)))
        assigned=[r['task'] for r in replies if r['task']]
        self.assertEqual(len(assigned),1)
        t=assigned[0]
        self.assertEqual(t['company_id'],'vaisala')
        self.assertFalse(release(self.db,t['task_id'],'wrong-token')['released'])
        self.assertTrue(release(self.db,t['task_id'],t['lease_token'])['released'])
        reclaimed=claim(self.db,'directed','vaisala','all')['task']
        self.assertEqual(reclaimed['task_id'],t['task_id'])
        self.assertNotEqual(reclaimed['lease_token'],t['lease_token'])

    def test_lease_validated_submission_and_compute_never_publishes(self):
        task=claim(self.db,'directed','vaisala','all')['task']
        rows=source_rows(self.db,'vaisala','all')
        data={'company_id':'vaisala','focus':'all','method':'browser_tfidf_bigram_cosine',
              'source_digest':source_digest(rows),'n_propositions':len(rows),
              'comparisons':len(rows)*(len(rows)-1),'neighbors':tfidf_neighbors(rows),
              'task_id':task['task_id'],'lease_token':task['lease_token']}
        wrong={**data,'lease_token':'somebody-else'}
        with self.assertRaisesRegex(ValueError,'lease'):
            receive(self.db,wrong)
        result=receive(self.db,data)
        self.assertTrue(result['accepted'])
        self.assertFalse(result['published'])
        self.assertIsNone(claim(self.db,'directed','vaisala','all')['task'])
        reviewed=review_submission(self.db,result['submission_id'],'accept',
                       'Verified that only the lexical algorithm was calculated.')
        self.assertFalse(reviewed['published'])
        self.assertEqual(public_status(self.db)['operator_reviewed_publications'],0)
        self.assertTrue(verify(self.db)['valid'])

    def test_crowdsourced_evidence_remains_private_until_published(self):
        company=nominate(self.db,'Public Example Organization','PEO','US')
        suggestions=[]
        for i in range(3):
            suggestions.append(suggest_evidence(self.db,company,'Governance','commitment',
                f'The organization publicly committed to publish policy item {i}.',SAMPLE_SOURCE))
        self.assertEqual(len(company_detail(self.db,company)['propositions']),0)
        self.assertEqual(public_status(self.db)['pending_evidence_review'],3)
        for item in suggestions:
            review_evidence(self.db,item['suggestion_id'],'approve',
                'Operator verified the source citation for this proposition.')
        self.assertEqual(len(company_detail(self.db,company)['propositions']),0)
        verify_company_identity(self.db,company,'Checked legal identity against public corporate registry.')
        proposed=propose(self.db,company,'0.4-source-v1',
                        'A limited declaration-only company profile derived from three reviewed public statements.')
        self.assertEqual(proposed['status'],'pending_review')
        self.assertEqual(len(company_detail(self.db,company)['propositions']),0)
        with self.assertRaisesRegex(ValueError,'approved'):
            publish_reviewed(self.db,proposed['proposal_id'])
        review(self.db,proposed['proposal_id'],'approve',
            'All source statements were inspected and the digest is unchanged.')
        published=publish_reviewed(self.db,proposed['proposal_id'])
        self.assertTrue(published['operator_reviewed'])
        detail=company_detail(self.db,company)
        self.assertEqual(len(detail['propositions']),3)
        self.assertEqual(detail['versions'][0]['version'],'0.4-source-v1')
        self.assertEqual(len(detail['versions'][0]['proposition_ids']),3)
        org=next(x for x in atlas_snapshot(self.db)['organizations'] if x['id']==company)
        self.assertEqual(org['publication_status'],'operator_reviewed_published')
        self.assertEqual(org['observation_count'],0)
        self.assertTrue(all(v is None for v in org['assessments'].values()))
        task=claim(self.db,'directed',company,'all')['task']
        self.assertEqual(len(task['propositions']),3)
        self.assertTrue(verify(self.db)['valid'])

    def test_stale_proposal_cannot_be_reviewed_or_published(self):
        first=suggest_evidence(self.db,'vaisala','Governance','value',
            'This is an operator reviewed candidate about policy transparency.',SAMPLE_SOURCE)
        review_evidence(self.db,first['suggestion_id'],'approve',
            'Original source checked by an operator against public text.')
        proposal=propose(self.db,'vaisala','0.4-stale-test',
                         'This is a preliminary source-only version proposed for explicit operator review.')
        second=suggest_evidence(self.db,'vaisala','People','commitment',
            'This organization states a commitment to employee development.',SAMPLE_SOURCE)
        review_evidence(self.db,second['suggestion_id'],'approve',
            'The additional source was inspected for correct attribution.')
        with self.assertRaisesRegex(ValueError,'changed'):
            review(self.db,proposal['proposal_id'],'approve','Reviewed sources but snapshot is stale.')
        self.assertEqual(company_detail(self.db,'vaisala')['versions'][0]['version'],'0.1-source-baseline')

    def test_version_membership_does_not_mutate_after_new_evidence(self):
        baseline=company_detail(self.db,'vaisala')['versions'][0]
        self.assertEqual(len(baseline['proposition_ids']),50)
        proposed=propose(self.db,'vaisala','0.4-vaisala-test',
            'A reviewed preliminary declaration-only publication without any behavioral assessments.')
        review(self.db,proposed['proposal_id'],'approve',
            'The exact source digest and set of 50 declarations were checked.')
        publish_reviewed(self.db,proposed['proposal_id'])
        item=suggest_evidence(self.db,'vaisala','Governance','commitment',
            'This is another source-linked declaration-only public statement.',SAMPLE_SOURCE)
        review_evidence(self.db,item['suggestion_id'],'approve',
            'Operator reviewed the source and its attribution manually.')
        next_version=propose(self.db,'vaisala','0.4-vaisala-test2',
            'Another source-only record documenting a further public statement after review.')
        review(self.db,next_version['proposal_id'],'approve',
            'New source was checked and snapshots stay versioned.')
        publish_reviewed(self.db,next_version['proposal_id'])
        self.db.close()
        self.db=initialize(self.db_path)
        vs=company_detail(self.db,'vaisala')['versions']
        self.assertEqual([len(v['proposition_ids']) for v in vs],[51,50,50])

    def test_rejected_evidence_stays_out(self):
        s=suggest_evidence(self.db,'vaisala','Finance','value',
            'A claim with a public URL that cannot be substantiated.',SAMPLE_SOURCE)
        result=review_evidence(self.db,s['suggestion_id'],'reject',
            'Source review did not support the proposed claim.')
        self.assertFalse(result['published'])
        self.assertEqual(len(company_detail(self.db,'vaisala')['propositions']),50)
        with self.assertRaisesRegex(ValueError,'already reviewed'):
            review_evidence(self.db,s['suggestion_id'],'approve','Cannot approve twice now.')


class SharedHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.path=Path(cls.tmp.name)/'http.sqlite3'
        initialize(cls.path).close()
        handler=type('SharedTestHandler',(Handler,),{'db_path':cls.path,'admin_token':'X'*40})
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),handler)
        cls.base=f'http://127.0.0.1:{cls.server.server_port}'
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join(timeout=3)
        cls.tmp.cleanup()

    def request(self,path,data=None,admin=False):
        headers={'Content-Type':'application/json'} if data is not None else {}
        if admin:headers['Authorization']='Bearer '+'X'*40
        req=Request(self.base+path, data=json.dumps(data).encode() if data is not None else None, headers=headers)
        with urlopen(req,timeout=4) as res:return res.status,json.loads(res.read())

    def test_admin_required_and_two_clients_receive_same_publication(self):
        company=self.request('/api/nominate',{'name':'Integration Research PLC','ticker':'ITR','jurisdiction':'US'})[1]['company_id']
        self.assertEqual(self.request('/api/status')[1]['organizations'],2)
        with self.assertRaises(HTTPError) as failure:
            self.request('/api/admin/research/proposals')
        self.assertEqual(failure.exception.code,401)
        s=self.request('/api/research/suggest',{
            'company_id':company,'domain':'Governance','modality':'commitment',
            'text':'The board has declared an intention to publish governance policies.',
            'source_url':SAMPLE_SOURCE})[1]
        public=self.request('/api/company/'+company)[1]
        self.assertEqual(public['propositions'],[])
        self.assertEqual(self.request('/api/status')[1]['pending_evidence_review'],1)
        self.request('/api/admin/company/verify',{'company_id':company,
            'note':'Verified corporate registry identity with independent public listing.'},admin=True)
        self.request('/api/admin/research/evidence-review',{'suggestion_id':s['suggestion_id'],
            'decision':'approve','note':'Original public source checked by the operator.'},admin=True)
        p=self.request('/api/admin/research/propose',{'company_id':company,'version':'v1',
            'synopsis':'A narrow, declaration-only organizational profile with one source-supported statement.'},admin=True)[1]
        self.assertEqual(self.request('/api/company/'+company)[1]['propositions'],[])
        self.request('/api/admin/research/review',{'proposal_id':p['proposal_id'],
            'decision':'approve','note':'Source and company identity reviewed by operator.'},admin=True)
        self.request('/api/admin/research/publish',{'proposal_id':p['proposal_id']},admin=True)
        client_a=self.request('/api/atlas?limit=1&offset=0')[1]
        client_b=self.request('/api/atlas?limit=1&offset=1')[1]
        self.assertEqual(client_a['revision'],client_b['revision'])
        self.assertEqual(client_a['total'],2)
        self.assertIn('operator_reviewed_published',[o['publication_status'] for o in client_a['organizations']+client_b['organizations']])
        self.assertEqual(len(self.request('/api/company/'+company)[1]['propositions']),1)
        self.assertEqual(self.request('/api/status')[1]['operator_reviewed_publications'],1)
        self.assertEqual(self.request('/api/ledger')[1]['verification']['valid'],True)


if __name__=='__main__':unittest.main()
