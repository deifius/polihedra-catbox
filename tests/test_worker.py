import tempfile
import unittest
from pathlib import Path
from polyhedra.commons import initialize, archive
from polyhedra.worker import compute

class WorkerTests(unittest.TestCase):
    def test_compute(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = initialize(Path(tmp)/'db.sqlite3')
            path = compute(db,'vaisala',Path(tmp)/'artifacts')
            self.assertTrue(path.exists())
            self.assertEqual(len(archive(db)),1)
            self.assertEqual(len(db.execute('SELECT * FROM versions WHERE company_id=?',('vaisala',)).fetchall()),2)
            db.close()
