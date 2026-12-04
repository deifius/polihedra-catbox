"""Provisional source visibility and automatic geometry, without publishing findings."""
import hashlib
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from polyhedra.acquisition import queue_acquisition, store_document, reject_excerpt, send_excerpt_to_review
from polyhedra.atlas import atlas_snapshot
from polyhedra.commons import initialize, connect, nominate
from polyhedra.geometry import tick, input_rows
from polyhedra.provenance import verify
from polyhedra.shared import review_evidence, verify_company_identity, propose, review, publish_reviewed

TEST_HTML=b'''<html><body>
<p>Our mission is to make trustworthy tools available to all customers, and our ongoing commitment is to deliver accessible and reliable products.</p>
<p>We strive to reduce the environmental impact of our operations, and we will disclose annual emissions metrics publicly to our stakeholders.</p>
<p>Our values include integrity in governance, transparency in reporting, and responsibility for our product safety processes and promises.</p>
<p>We aim to advance technological innovation while supporting safe workplaces and improving the wellbeing of the people who use our services.</p>
</body></html>'''


class LivingAtlasTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.path=Path(self.tmp.name)/'atlas.sqlite3'
        initialize(self.path).close()
        with closing(connect(self.path)) as db:
            self.org=nominate(db,'Living Atlas Example Corp','LAX','US')
            self.job=queue_acquisition(db,self.org,'all',5)['job_id']
            self.source='https://reports.example.org/public-values'
            store_document(db,self.path,{'id':self.job},self.source,TEST_HTML,'text/html','operator-allowlisted-seed')

    def tearDown(self):self.tmp.cleanup()

    def company(self):
        with closing(connect(self.path)) as db:
            return next(o for o in atlas_snapshot(db)['organizations'] if o['id']==self.org)

    def run_geometry(self):
        for _ in range(12):
            if tick(self.path) is None:break

    def test_provisional_excerpts_visible_without_operator_or_catnap(self):
        org=self.company()
        self.assertEqual(org['declaration_count'],0)
        self.assertEqual(org['reviewed_declaration_count'],0)
        self.assertGreaterEqual(org['provisional_count'],3)
        self.assertIn('PROVISIONAL / NOT REVIEWED',org['facades'][0])
        self.assertEqual(org['publication_status'],'not_published')
        self.assertEqual(org['observation_count'],0)
        self.assertTrue(all(x is None for x in org['assessments'].values()))
        self.assertIsNone(org['provisional_projection'])
        self.run_geometry()
        org=self.company()
        self.assertIsNotNone(org['provisional_projection'])
        self.assertGreaterEqual(len(org['provisional_projection']['points']),3)
        self.assertTrue(all(p['confidence']=='unreviewed_source_excerpt' for p in org['provisional_projection']['points']))
        with closing(connect(self.path)) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM propositions WHERE company_id=?',(self.org,)).fetchone()[0],0)
            self.assertGreaterEqual(db.execute('SELECT COUNT(*) FROM geometry_history WHERE company_id=?',(self.org,)).fetchone()[0],1)
            self.assertTrue(verify(db)['valid'])

    def test_rejection_removes_from_active_city_without_erasing_history(self):
        self.run_geometry()
        with closing(connect(self.path)) as db:
            first=db.execute('''SELECT e.id FROM acquisition_excerpts e JOIN acquired_sources s ON s.id=e.source_id
               WHERE s.job_id=? ORDER BY e.id LIMIT 1''',(self.job,)).fetchone()['id']
            original=self.company()['provisional_count']
            reject_excerpt(db,first,'This source passage is not relevant to the investigated declarations.')
        self.run_geometry()
        now=self.company()
        self.assertEqual(now['provisional_count'],original-1)
        self.assertTrue(all(p['id']!=f'ACQ-{first:08d}' for p in now['provisional_projection']['points']))
        with closing(connect(self.path)) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM geometry_history WHERE company_id=? AND tier=?',
                                         (self.org,'provisional')).fetchone()[0],2)
            self.assertTrue(verify(db)['valid'])

    def test_publishing_sources_triggers_reviewed_geometry_automatically(self):
        with closing(connect(self.path)) as db:
            rows=db.execute('''SELECT e.id FROM acquisition_excerpts e JOIN acquired_sources s ON s.id=e.source_id
               WHERE s.job_id=? ORDER BY e.id LIMIT 4''',(self.job,)).fetchall()
            for r in rows:
                result=send_excerpt_to_review(db,r['id'],'Governance','value')
                review_evidence(db,result['source_review_id'],'approve','Exact source passage independently checked against original URL.')
            verify_company_identity(db,self.org,'Legal identity checked using authoritative public records.')
            prop=propose(db,self.org,'0.1-reviewed','Operator-checked public declarations only, with no behavioral or corruption findings.')
            review(db,prop['proposal_id'],'approve','Source evidence confirmed, clear scope and no adverse assessments.')
            publish_reviewed(db,prop['proposal_id'])
        self.run_geometry()
        org=self.company()
        self.assertEqual(org['reviewed_declaration_count'],4)
        self.assertEqual(org['declaration_count'],4)
        self.assertEqual(org['publication_status'],'operator_reviewed_published')
        self.assertIsNotNone(org['projection'])
        self.assertEqual(len(org['projection']['points']),4)
        self.assertIsNone(org['assessments']['hypocrisy'])
        with closing(connect(self.path)) as db:
            self.assertTrue(verify(db)['valid'])
            self.assertGreaterEqual(db.execute('SELECT COUNT(*) FROM geometry_history WHERE company_id=?',(self.org,)).fetchone()[0],2)


if __name__=='__main__':unittest.main()
