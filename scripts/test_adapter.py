import unittest
from scdb_adapter import congress_for_date, summarize


class AdapterTests(unittest.TestCase):
    def test_congress_boundaries(self):
        self.assertEqual(congress_for_date('01/02/2025'), 118)
        self.assertEqual(congress_for_date('01/04/2025'), 119)
        self.assertEqual(congress_for_date('06/01/2026'), 119)
        with self.assertRaises(ValueError):
            congress_for_date('01/03/2025')

    def test_unknown_not_conservative(self):
        rows = [dict(caseId=str(i), justice='test-only', justiceName='TEST FIXTURE',
                     dateDecision='06/01/2025', direction=d, issueArea='1')
                for i, d in enumerate(['1', '2', ''])]
        got = summarize(rows)[0]
        self.assertEqual(got['liberal_share'], 0.5)
        self.assertEqual(got['classified'], 2)
        self.assertEqual(got['unclassified'], 1)

    def test_duplicate_rejected(self):
        r = dict(caseId='TEST', justice='TEST', justiceName='TEST',
                 dateDecision='06/01/2025', direction='2', issueArea='1')
        with self.assertRaises(ValueError):
            summarize([r, r])


if __name__ == '__main__':
    unittest.main()
