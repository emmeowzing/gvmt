#!/usr/bin/env python3
"""Snapshot official CONTENTdm index only; archived records are not vote counts."""
import argparse,csv,datetime,hashlib,json,pathlib,time,urllib.request
BASE='https://cdm17027.contentdm.oclc.org/digital/bl/dmwebservices/index.php?q='
FIELDS='title!dated!type!cita!relispt!judge'
def endpoint(coll,year,start,size):
 return BASE+f'dmQuery/{coll}/dated^{year}^all^and/{FIELDS}/dated/{size}/{start}/0/0/json'
def normalize(r,year):
 def val(k):
  v=r.get(k,'');return '' if v is None or v=={} else str(v)
 dates=[x.strip() for x in val('dated').split(';') if x.strip()]
 for d in dates:datetime.date.fromisoformat(d)
 if not any(d.startswith(str(year)+'-') for d in dates):raise ValueError('No target-year date in matching record')
 coll=val('collection').lstrip('/');pointer=val('pointer')
 return dict(archive_key=coll+':'+pointer,collection=coll,pointer=pointer,title=val('title'),record_type=val('type'),dates_raw=val('dated'),decision_dates_json=json.dumps(dates),cross_year_dates=str(any(not d.startswith(str(year)+'-') for d in dates)).lower(),case_number=val('relispt'),citation=val('cita'),author_raw=val('judge'),filetype=val('filetype'),parentobject=val('parentobject'),source_file=val('find'),item_url=f'https://cdm17027.contentdm.oclc.org/digital/collection/{coll}/id/{pointer}',metadata_url=BASE+f'dmGetItemInfo/{coll}/{pointer}/json',votes_coded='false')
def capture(out,year=2000,size=100,offline=False):
 out=pathlib.Path(out);(out/'raw').mkdir(parents=True,exist_ok=True);manifest=[];combined=[];coverage=[]
 for coll in ['p17027coll3','p17027coll5']:
  start=1;total=None;rows=[];seen=set();pages=0
  while total is None or start<=total:
   url=endpoint(coll,year,start,size);p=out/'raw'/f'{coll}-{year}-{start}.json'
   if not offline:
    for attempt in range(5):
     try:
      req=urllib.request.Request(url,headers={'User-Agent':'gvmt-research-index/1.0 (public archive metadata)'})
      b=urllib.request.urlopen(req,timeout=90).read();break
     except Exception:
      if attempt==4:raise
      time.sleep(2**attempt)
    if p.exists() and p.read_bytes()!=b:raise ValueError('Snapshot path exists with differing bytes; choose new output directory')
    if not p.exists():p.write_bytes(b)
   b=p.read_bytes();j=json.loads(b);observed=int(j['pager']['total'])
   if total is None:total=observed
   if observed!=total:raise ValueError('Index total changed during pagination')
   recs=j['records'];pages+=1
   if not recs:raise ValueError('Empty page before total exhausted')
   for r in recs:
    row=normalize(r,year)
    if row['archive_key'] in seen:raise ValueError('Duplicate page record; unstable pagination')
    seen.add(row['archive_key']);rows.append(row)
   manifest.append(dict(path=str(p.relative_to(out)),url=url,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b),response_total=observed,response_records=len(recs),start=start))
   start+=len(recs)
   if not offline:time.sleep(.3)
  if len(rows)!=total:raise ValueError('Count does not match index reported total')
  counts={t:sum(r['record_type']==t for r in rows) for t in sorted({r['record_type'] for r in rows})}
  coverage.append(dict(collection=coll,reported_index_matches=total,captured_unique_records=len(rows),pages=pages,record_types=counts,whole_court_year_completeness='not_established'))
  combined+=rows
 with (out/'records.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(combined[0]));w.writeheader();w.writerows(combined)
 if offline:
  original=json.loads((out/'manifest.json').read_text()) if (out/'manifest.json').exists() else None
  if original is not None:
   expected={x['path']:x['sha256'] for x in original}
   if expected!={x['path']:x['sha256'] for x in manifest}:raise ValueError('Original manifest hash mismatch')
 else:
  completed=datetime.datetime.now(datetime.timezone.utc).isoformat()
  for x in manifest:x['capture_batch_completed_utc']=completed
  (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 (out/('offline-validation.json' if offline else 'coverage.json')).write_text(json.dumps(dict(year=year,mode='offline_replay' if offline else 'network_capture',checked_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),collections=coverage,no_vote_inference=True),indent=2)+'\n')
 return coverage
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--year',type=int,default=2000);p.add_argument('--page-size',type=int,default=100);p.add_argument('--offline',action='store_true');a=p.parse_args()
 print(json.dumps(capture(a.output,a.year,a.page_size,a.offline),indent=2))
