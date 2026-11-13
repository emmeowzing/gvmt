"""Tests use delivered snapshot hashes and exact identifiers, without network calls."""
import argparse,csv,gzip,hashlib,json
from pathlib import Path
from analyze_oregon import stage
P=Path(__file__).resolve().parent.parent/'data'/'states'/'or'/'2025R1'
def test_stage():
 assert stage('Unrecognized parliamentary action')=='Other/unknown'
 assert stage('Governor signed.')=='Executive'
 assert stage('Chapter 123, 2025 Laws.')=='Law/filed'
def test_hashes_and_counts():
 m=json.loads((P/'sources.json').read_text())
 for name,v in m['tables'].items():
  p=P/(name+'.csv.gz');assert hashlib.sha256(p.read_bytes()).hexdigest()==v['sha256']
  with gzip.open(p,'rt') as f:assert sum(1 for _ in csv.DictReader(f))==v['source_count']
def test_joins():
 def rows(name):
  with gzip.open(P/(name+'.csv.gz'),'rt') as f:return list(csv.DictReader(f))
 actions={r['MeasureHistoryId']:r for r in rows('MeasureHistoryActions')};votes=rows('MeasureVotes');keys=set()
 for r in votes:
  assert r['MeasureVoteId'] not in keys;keys.add(r['MeasureVoteId']);a=actions[r['MeasureHistoryId']]
  assert all(a[k]==r[k] for k in ['SessionKey','MeasurePrefix','MeasureNumber','Chamber'])
 assert len(votes)==72752
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--snapshot',type=Path,required=True);P=ap.parse_args().snapshot
 test_stage();test_hashes_and_counts();test_joins();print('3 test groups passed: categories, source hashes/counts, every vote ID/action join')
