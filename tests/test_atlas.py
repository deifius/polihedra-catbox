import json
import tempfile
import unittest
from pathlib import Path
from polyhedra.atlas import atlas_snapshot, _load_lexical, _facades_for_propositions
from polyhedra.commons import initialize, nominate, preference
from polyhedra.provenance import verify, ledger

class GibsonAtlasTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = initialize(Path(self.tmp.name)/'atlas.sqlite3')

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def test_real_atlas_never_claims_observations_or_scores(self):
        payload = atlas_snapshot(self.db)
        self.assertEqual(payload['schema_version'], '0.8.0')
        self.assertFalse(payload['semantic_comparability'])
        self.assertEqual(len(payload['organizations']), 1)
        item = payload['organizations'][0]
        self.assertEqual(item['name'], 'Vaisala Oyj')
        self.assertEqual(item['declaration_count'], 50)
        self.assertEqual(len(item['facades']), 4)
        self.assertTrue(any('Vaisala' in text or len(text)>50 for text in item['facades'][0]+item['facades'][1]))
        self.assertIn('NO INDEPENDENT ACTIONS INGESTED',item['facades'][2])
        self.assertTrue(all('UNASSESSED' in entry for entry in item['facades'][3]))
        self.assertEqual(item['observation_count'], 0)
        self.assertIsNone(item['headquarters'])
        self.assertEqual(item['relationships'], [])
        self.assertTrue(all(score is None for score in item['assessments'].values()))
        self.assertIsNone(item['projection'])
        self.assertEqual(item['provisional_projection']['kind'], 'lexical_point_cloud')
        self.assertEqual(len(item['provisional_projection']['points']), 50)
        self.assertIn('PROVISIONAL', item['provisional_projection']['status'])

    def test_nominations_remain_source_empty(self):
        company_id = nominate(self.db, 'Imaginary Demo Ltd', 'IDL', 'US')
        match = next(x for x in atlas_snapshot(self.db)['organizations'] if x['id']==company_id)
        self.assertEqual(match['declaration_count'], 0)
        self.assertEqual(match['observation_count'], 0)
        self.assertFalse(match['compute_eligible'])
        self.assertEqual(match['facades'][0],['NO CLASSIFIED PRINCIPLE STATEMENTS'])
        self.assertEqual(match['facades'][1],['NO CLASSIFIED PUBLIC INTENTIONS'])
        self.assertEqual(match['facades'][2][0],'NO INDEPENDENT ACTIONS INGESTED')
        self.assertIsNone(match['projection'])
        self.assertFalse(match['verified_identity'])

    def test_facade_classification_keeps_declarations_out_of_observations(self):
        items = [
            {'modality':'value', 'text':'Public integrity matters'},
            {'modality':'commitment', 'text':'We intend to report quarterly'},
            {'modality':'value', 'text':'X'*300},
        ]
        faces = _facades_for_propositions(items)
        self.assertEqual(len(faces),4)
        self.assertIn('Public integrity matters',faces[0])
        self.assertEqual(faces[1], ['We intend to report quarterly'])
        self.assertEqual(faces[2][0], 'NO INDEPENDENT ACTIONS INGESTED')
        self.assertTrue(all(x.startswith('UNASSESSED') for x in faces[3]))
        self.assertLessEqual(max(map(len,faces[0])),190)

    def test_artifact_paths_restricted(self):
        match = _load_lexical('not-vaisala', [{'artifact_path': '../../../../etc/passwd'}])
        self.assertIsNone(match)

    def test_provenance_chain_and_tamper_detection(self):
        company_id = nominate(self.db, 'Another Test PLC', 'ATP', 'UK')
        preference(self.db,company_id,'all',3)
        self.assertEqual(len(ledger(self.db)),2)
        self.assertTrue(verify(self.db)['valid'])
        self.assertFalse(verify(self.db)['independently_witnessed'])
        self.db.execute("UPDATE events SET kind='silent_rewrite' WHERE id=1")
        self.assertFalse(verify(self.db)['valid'])

if __name__ == '__main__':
    unittest.main()
