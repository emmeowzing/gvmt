import unittest,tempfile,pathlib,json,hashlib
from collect_oregon_court_index import normalize,capture,endpoint
class CollectorTests(unittest.TestCase):
 def record(self,coll,pointer,kind='Opinion',dates='2000-01-05'):
  return {'collection':'/'+coll,'pointer':pointer,'title':'sample','dated':dates,'type':kind,'judge':{}}
 def test_types_dates_no_inference(self):
  r=normalize(self.record('p17027coll5',1,'AWOP','1999-12-29 ; 2000-01-05'),2000)
  self.assertEqual(r['record_type'],'AWOP');self.assertEqual(r['cross_year_dates'],'true');self.assertEqual(r['author_raw'],'');self.assertEqual(r['votes_coded'],'false')
 def test_invalid_date_rejected(self):
  with self.assertRaises(ValueError):normalize(self.record('x',1,dates='1999-01-01'),2000)
 def test_offline_pagination(self):
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d);(root/'raw').mkdir()
   for coll in ['p17027coll3','p17027coll5']:
    for start,ids in [(1,[1,2]),(3,[3])]:
     (root/'raw'/f'{coll}-2000-{start}.json').write_text(json.dumps({'pager':{'total':3},'records':[self.record(coll,i) for i in ids]}))
   manifest=[dict(path=str(p.relative_to(root)),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),capture_batch_completed_utc='2000-01-01T00:00:00Z') for p in sorted((root/'raw').glob('*.json'))]; (root/'manifest.json').write_text(json.dumps(manifest)); before=(root/'manifest.json').read_bytes()
   c=capture(root,2000,2,True);self.assertEqual(before,(root/'manifest.json').read_bytes());self.assertEqual([x['captured_unique_records'] for x in c],[3,3]);self.assertEqual(len(json.loads((root/'manifest.json').read_text())),4)
 def test_duplicate_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d);(root/'raw').mkdir()
   (root/'raw'/'p17027coll3-2000-1.json').write_text(json.dumps({'pager':{'total':2},'records':[self.record('p17027coll3',1),self.record('p17027coll3',1)]}))
   with self.assertRaises(ValueError):capture(root,2000,2,True)
if __name__=='__main__':unittest.main()
