import csv,hashlib,json,pathlib,unittest
from build_lower_court_rulings import CASES
ROOT=pathlib.Path(__file__).resolve().parents[1];DATA=ROOT/'data/lower-court-rulings'
def read(name):
 with (DATA/name).open() as f:return list(csv.DictReader(f))
class LowerCourt(unittest.TestCase):
 def test_disposition_pinpoints(self):
  for c in CASES:
   t=(DATA/'sources'/c['file']).with_suffix('.txt').read_text().split('\f')[c['page']-1]
   self.assertIn(' '.join(c['quote'].split()),' '.join(t.split()))
 def test_hashes(self):
  for m in json.loads((DATA/'source_manifest.json').read_text()):self.assertEqual(hashlib.sha256((ROOT/m['file']).read_bytes()).hexdigest(),m['sha256'])
 def test_no_vote_inference(self):
  d=read('dispositions.csv');self.assertEqual(len(d),5);self.assertTrue(all(x['policy_direction']=='unknown' and x['judge_vote_count']=='unknown' for x in d))
  p=read('judge_relationships.csv');self.assertEqual(len([x for x in p if x['relationship']=='panel_member']),15);self.assertTrue(all(not x['person_id'] for x in p))
 def test_mixed_disposition_and_partial_dissent(self):
  r=read('dispositions.csv')[0];self.assertTrue(all(r[k]=='true' for k in ['affirmed_component','reversed_component','remanded_component']))
  t=(DATA/'sources/oregon-12435.txt').read_text().split('\f')[2];self.assertIn('concurring in part and dissenting in part',' '.join(t.split()))
 def test_source_dates_and_noninventory(self):
  self.assertTrue(all(x['decision_date']>='2000-01-01' for x in read('dispositions.csv')));self.assertEqual(len({x['case_id'] for x in read('dispositions.csv')}),5)
if __name__=='__main__':unittest.main()
