import unittest
from polyhedra.cli import profile

class ProfileTests(unittest.TestCase):
    def test_demo(self):
        result = profile({'company_id': 'X', 'propositions': [{'text': 'A', 'modality': 'obligation', 'source_url': 'https://example.org'}]})
        self.assertEqual(result['normative_proposition_count'], 1)
        self.assertIsNone(result['corruption'])
    def test_missing_evidence(self):
        with self.assertRaises(ValueError):
            profile({'company_id': 'X', 'propositions': [{'text': 'A', 'modality': 'obligation'}]})
