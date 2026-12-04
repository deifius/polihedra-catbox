import unittest
from polyhedra.archive import validate_preference, schedule, build_archive

class ArchiveTests(unittest.TestCase):
    def test_preference(self):
        self.assertEqual(validate_preference({'company_id':'A','topic':'balanced','mode':'preferred','include_refresh':True})['company_id'], 'A')
        with self.assertRaises(ValueError):
            validate_preference({'company_id':'A','topic':'invalid','mode':'preferred','include_refresh':True})

    def test_schedule(self):
        companies = [{'company_id':'A','status':'uncharacterized'}, {'company_id':'B','status':'published'}]
        prefs = [{'company_id':'B','topic':'balanced','mode':'preferred','include_refresh':True}]
        result = schedule(companies,prefs,slots=2)
        self.assertEqual(len(result),2)
        self.assertEqual(len({x['company_id'] for x in result}),2)

    def test_archive_requires_sources(self):
        with self.assertRaises(ValueError):
            build_archive([{'publication_status':'published','synopsis':'Text','sources':[]}])

    def test_unpublished_excluded(self):
        self.assertEqual(build_archive([{'publication_status':'draft'}])['profiles'],[])

if __name__ == '__main__':
    unittest.main()
