import tempfile
import unittest
from pathlib import Path
from polyhedra.commons import initialize, archive, company_detail, nominate, preference, queue

class CommonsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = initialize(Path(self.tmp.name)/'test.db')

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def test_archive_seed(self):
        entries = archive(self.db)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]['proposition_count'],50)
        self.assertEqual(entries[0]['reviewed'],0)
        self.assertEqual(len(company_detail(self.db,'vaisala')['propositions']),50)

    def test_nominate_and_prioritize(self):
        id = nominate(self.db,'Example Corp','EXM','US')
        self.assertEqual(nominate(self.db,'Example Corp','EXM','US'),id)
        result = preference(self.db,id,'people',5,True)
        self.assertFalse(result['compute_started'])
        entry = next(r for r in queue(self.db) if r['id']==id)
        self.assertEqual(entry['priority_points'],5)
        self.assertFalse(entry['compute_eligible'])
        self.assertEqual(entry['catnap_interest'],1)

    def test_validation(self):
        with self.assertRaises(ValueError):
            preference(self.db,'vaisala','anything',3)
        with self.assertRaises(ValueError):
            preference(self.db,'vaisala','all',100)
        with self.assertRaises(ValueError):
            nominate(self.db,'<script>')
