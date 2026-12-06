import argparse,csv,gzip,json,hashlib
from collections import Counter
from pathlib import Path
ap=argparse.ArgumentParser(description='Verify every endpoint, partition hash and aggregate count.')
ap.add_argument('--snapshot','--root',dest='snapshot',type=Path,default=Path('studies/whole-graph'))
ap.add_argument('--out',type=Path,help='Validation report directory; defaults to snapshot directory')
a=ap.parse_args();p=a.snapshot;out=a.out or p;out.mkdir(parents=True,exist_ok=True);m=json.loads((p/'manifest.json').read_text());nodes={}
with gzip.open(p/'nodes.csv.gz','rt') as f:
 for r in csv.DictReader(f):
  assert r['node_id'] not in nodes;nodes[r['node_id']]=r['node_type']
counts=Counter();n=0
for part in m['partitions']:
 file=p/part['file'];assert hashlib.sha256(file.read_bytes()).hexdigest()==part['sha256'];k=0
 with gzip.open(file,'rt') as f:
  for r in csv.DictReader(f):
   assert r['source_id'] in nodes and r['target_id'] in nodes
   counts[(nodes[r['source_id']],nodes[r['target_id']],r['relation'])]+=1;k+=1
 assert k==part['edges'];n+=k
with (p/'aggregate_flows.csv').open() as f:expected=Counter({(r['source_type'],r['target_type'],r['relation']):int(r['edge_count']) for r in csv.DictReader(f)})
assert counts==expected and n==m['edges'] and len(nodes)==m['nodes']
(out/'validation.json').write_text(json.dumps({'nodes':len(nodes),'edges':n,'all_endpoints_present':True,'aggregate_equals_full_edges':True,'partition_hashes_valid':True},indent=2)+'\n')
print('Full graph validation passed',len(nodes),n)
