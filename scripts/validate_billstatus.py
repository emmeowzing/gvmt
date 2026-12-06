import argparse,csv,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('directory');a=p.parse_args();d=Path(a.directory)
def read(n):
 with (d/n).open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
b=read('bills.csv');p=read('people.csv');e=read('relationships.csv');a=read('actions.csv');m=json.loads((d/'coverage.json').read_text())
bids={x['bill_id'] for x in b};pids={x['person_id'] for x in p}
assert all(re.fullmatch(r'\d+-(?:HR|S|HRES|SRES|HJRES|SJRES|HCONRES|SCONRES)-\d+', x) for x in bids)
assert len(bids)==len(b) and len(pids)==len(p)
assert all(x['source_id'] in pids and x['target_id'] in bids for x in e)
assert all(x['bill_id'] in bids for x in a)
assert all(x['source_url'].startswith('https://www.govinfo.gov/bulkdata/BILLSTATUS/') for x in b+e+a)
assert not m['parse_errors']
assert m['counts']['relationships']==len(e) and m['counts']['bills']==len(b)
print(json.dumps({'verified':True,'people':len(p),'bills':len(b),'relationships':len(e),'actions':len(a),'archives_ok':sum(not x['error'] for x in m['archives']),'archives_requested':len(m['archives'])}))
