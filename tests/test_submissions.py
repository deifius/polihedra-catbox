import copy
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from polyhedra.commons import initialize, nominate
from polyhedra.provenance import verify
from polyhedra.submissions import inbox, receive, source_digest, source_rows, tfidf_neighbors

class SubmissionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=initialize(Path(self.tmp.name)/'test.db')

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def result(self):
        records=source_rows(self.db,'vaisala','all')
        return {'company_id':'vaisala','focus':'all',
                'method':'browser_tfidf_bigram_cosine','source_digest':source_digest(records),
                'n_propositions':len(records),'comparisons':len(records)*(len(records)-1),
                'neighbors':tfidf_neighbors(records)}

    def test_accept_duplicate_and_provenance(self):
        result=self.result()
        response=receive(self.db,result)
        self.assertTrue(response['accepted'])
        self.assertFalse(response['duplicate'])
        self.assertFalse(response['published'])
        self.assertEqual(len(inbox(self.db)),1)
        self.assertTrue(receive(self.db,result)['duplicate'])
        self.assertEqual(len(inbox(self.db)),1)
        self.assertEqual(verify(self.db)['checked'],1)
        self.assertTrue(verify(self.db)['valid'])

    def test_reject_inaccurate_neighbors_and_digest(self):
        result=self.result()
        bad=copy.deepcopy(result)
        bad['neighbors'][0]['neighbors'][0]['cosine']=0.99
        with self.assertRaisesRegex(ValueError, 'computation'):
            receive(self.db,bad)
        result['source_digest']='f'*64
        with self.assertRaisesRegex(ValueError, 'digest'):
            receive(self.db,result)
        self.assertEqual(inbox(self.db),[])

    def test_reject_unverified_nominations(self):
        company_id=nominate(self.db,'Unsourced Co','USC','US')
        result=self.result()
        result['company_id']=company_id
        with self.assertRaisesRegex(ValueError,'not eligible'):
            receive(self.db,result)

    @unittest.skipUnless(shutil.which('node'),'Node is not available')
    def test_actual_browser_worker_matches_python_validator(self):
        # Run the *real* browser worker under a minimal JS worker shim, then
        # validate its produced geometry with the independent Python reference.
        source=Path(__file__).resolve().parents[1]/'web'/'catnap-worker.js'
        source_url=source.as_uri()
        records=source_rows(self.db,'vaisala','all')
        js=f'''globalThis.self={{postMessage:(value)=>process.stdout.write(JSON.stringify(value))}};
await import({json.dumps(source_url)});
await self.onmessage({{data:{{type:"analyze",company_id:"vaisala",focus:"all",propositions:JSON.parse(process.argv[1])}}}});'''
        proc=subprocess.run(['node','--input-type=module','-e',js,json.dumps(records,ensure_ascii=False)],
                            capture_output=True,text=True,timeout=20)
        self.assertEqual(proc.returncode,0,proc.stderr)
        generated=json.loads(proc.stdout)
        self.assertEqual(generated['source_digest'],source_digest(records))
        self.assertTrue(receive(self.db,generated)['accepted'])

if __name__=='__main__':
    unittest.main()
