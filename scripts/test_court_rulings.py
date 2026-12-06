import unittest,csv
from pathlib import Path
from build_court_rulings import CASES,validate_case
class PilotTests(unittest.TestCase):
 def test_rosters(self):
  for c in CASES:validate_case(c)
 def test_no_recusal_as_dissent(self):
  c=CASES[0];self.assertEqual(c['no_part'],['Jackson']);self.assertEqual(len(c['dissent']),2)
 def test_bad_roster_rejected(self):
  c=dict(CASES[0]);c['dissent']=c['dissent']+['Jackson']
  with self.assertRaises(AssertionError):validate_case(c)
 def test_csv_integrity(self):
  p=Path(__file__).resolve().parent.parent / "data" / "court-rulings"
  def read(n):
   with (p/n).open() as f:return list(csv.DictReader(f))
  nodes=read('nodes.csv');ids={r['node_id'] for r in nodes};self.assertEqual(len(ids),15)
  for e in read('edges.csv'):self.assertIn(e['source'],ids);self.assertIn(e['target'],ids)
  v=read('justice_case_positions.csv');self.assertEqual(len(v),27);self.assertEqual(sum(x['judgment_position']=='nonparticipating' for x in v),1)
if __name__=='__main__':unittest.main()
