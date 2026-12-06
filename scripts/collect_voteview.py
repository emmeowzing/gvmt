"""Deterministic dated normalization of the documented Voteview bulk exports.
No inferred identity merging; vote codes 2–5 are NOT actual Yea/Nay casts.
"""
import argparse,csv,gzip,hashlib,json,time,urllib.request
from pathlib import Path
from collections import Counter
BASE='https://voteview.com/static/data/out/'
CODES={'0':'not_member','1':'yea','2':'paired_yea','3':'announced_yea','4':'announced_nay','5':'paired_nay','6':'nay','7':'present','8':'present','9':'not_voting'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--as-of',default='2026-11-13');p.add_argument('--directory',default=str(Path(__file__).parent));p.add_argument('--refresh',action='store_true');a=p.parse_args();d=Path(a.directory);(d/'raw').mkdir(parents=True,exist_ok=True);(d/'data').mkdir(exist_ok=True)
 sources=[]
 for kind in ['members','rollcalls','votes']:
  f=d/'raw'/f'HSall_{kind}.csv';url=f'{BASE}{kind}/HSall_{kind}.csv'
  if not f.exists() or a.refresh:
   for attempt in range(3):
    try:
     with urllib.request.urlopen(url,timeout=180) as r,f.with_suffix('.part').open('wb') as out:
      while b:=r.read(1024*1024):out.write(b)
     f.with_suffix('.part').replace(f);break
    except Exception:
     if attempt==2:raise
     time.sleep(2**attempt)
  h=hashlib.sha256()
  with f.open('rb') as inp:
   while b:=inp.read(1024*1024):h.update(b)
  sources.append({'url':url,'bytes':f.stat().st_size,'sha256':h.hexdigest()})
 def key(r):return (int(r['congress']),r['chamber'],int(r['rollnumber']))
 events={};future=0
 with (d/'raw/HSall_rollcalls.csv').open(newline='',encoding='utf-8-sig') as f,(d/'data/rollcalls.csv').open('w',newline='',encoding='utf-8') as g:
  w=csv.writer(g);w.writerow(['event_id','congress','chamber','voteview_rollnumber','date','session','clerk_rollnumber','bill_number','vote_question','vote_result','description','source_url'])
  for r in csv.DictReader(f):
   if not r['date'] or r['date']>a.as_of:future+=1;continue
   k=key(r);assert k not in events,k; eid=f'vv:{k[0]}:{k[1]}:{k[2]}';events[k]=(eid,r['date'])
   w.writerow([eid,*k,r['date'],r['session'],r['clerk_rollnumber'],r['bill_number'],r['vote_question'],r['vote_result'],r['vote_desc'] or r['dtl_desc'],f'https://voteview.com/rollcall/{"RH" if k[1]=="House" else "RS"}{k[0]:03}{k[2]:04}'])
 valid_terms={(k[0],k[1]) for k in events}; members={}; duplicates=0
 with (d/'raw/HSall_members.csv').open(newline='',encoding='utf-8-sig') as f,(d/'data/member_terms.csv').open('w',newline='',encoding='utf-8') as g:
  w=csv.writer(g);w.writerow(['person_id','congress','chamber','icpsr','bioguide_id','name','state','district','party_code','source_url'])
  for r in csv.DictReader(f):
   if (int(r['congress']),r['chamber']) not in valid_terms or r['chamber'] not in ('House','Senate'):continue
   k=(int(r['congress']),r['chamber'],int(float(r['icpsr'])))
   if k in members:duplicates+=1;continue
   # ICPSR aliases deliberately retained. bioguide_id supports downstream documented merges.
   pid='icpsr:'+r['icpsr'];members[k]=pid
   w.writerow([pid,r['congress'],r['chamber'],r['icpsr'],r['bioguide_id'],r['bioname'],r['state_abbrev'],r['district_code'],r['party_code'],'https://voteview.com/person/'+r['icpsr']])
 counts=Counter();codes=Counter();missing_events=0;missing_members=0;president_rows=0;n=0
 with (d/'raw/HSall_votes.csv').open(newline='',encoding='utf-8-sig') as f,gzip.GzipFile(filename=str(d/'data/votes.csv.gz'),mode='wb',compresslevel=1,mtime=0) as gz:
  import io
  with io.TextIOWrapper(gz,encoding='utf-8',newline='') as g:
   w=csv.writer(g);w.writerow(['person_id','event_id','date','congress','chamber','cast_code','choice'])
   for r in csv.DictReader(f):
    if r['chamber'] not in ('House','Senate'):president_rows+=1;continue
    k=key(r);event=events.get(k)
    if not event:missing_events+=1;continue
    pid=members.get((k[0],k[1],int(float(r['icpsr']))))
    if not pid:missing_members+=1;continue
    assert r['cast_code'] in CODES,r['cast_code']
    w.writerow([pid,*event,k[0],k[1],r['cast_code'],CODES[r['cast_code']]])
    n+=1;counts[(k[0],k[1])]+=1;codes[r['cast_code']]+=1
 with (d/'data/coverage.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['congress','chamber','person_vote_rows','rollcalls','member_terms'])
  for (c,h),nrows in sorted(counts.items()):w.writerow([c,h,nrows,sum(k[:2]==(c,h) for k in events),sum(k[:2]==(c,h) for k in members)])
 manifest={'as_of':a.as_of,'citation':'Lewis, Jeffrey B., Keith Poole, Howard Rosenthal, Adam Boche, Aaron Rudkin, and Luke Sonnet (2026). Voteview: Congressional Roll-Call Votes Database. https://voteview.com/','documentation':['https://voteview.com/articles/data_help_votes','https://voteview.com/articles/data_help_members','https://voteview.com/articles/data_help_rollcalls'],'sources':sources,'rollcalls':len(events),'member_terms':len(members),'unique_icpsr_ids':len(set(members.values())),'person_vote_rows':n,'cast_code_counts':dict(codes),'excluded_missing_or_future_event_rows':missing_events,'excluded_nonlegislative_chamber_rows':president_rows,'unmatched_member_rows':missing_members,'duplicate_term_rows':duplicates,'excluded_future_or_undated_rollcalls':future,'date_min':min(x[1] for x in events.values()),'date_max':max(x[1] for x in events.values()),'congress_min':min(k[0] for k in events),'congress_max':max(k[0] for k in events),'limitations':['Third-party curated source, not a substitute for original-record validation.','Source rollnumber is not the House/Senate official roll number; use clerk_rollnumber/session for matching.','ICPSR IDs are not necessarily one-to-one with a human; crosswalk only with documented IDs.','Voice votes, quorum calls and vacated votes are not complete in this source.','Presidential positions are excluded: they are not congressional ballots.','Historical parties must not be projected onto modern D/R labels. Party codes 100 and 200 anchor modern alignment only.']}
 (d/'data/manifest.json').write_text(json.dumps(manifest,indent=2)+'\n'); print(json.dumps({k:v for k,v in manifest.items() if k not in ('sources','documentation','limitations','citation')},indent=2))
if __name__=='__main__':main()
