"""Collect a full Oregon legislative session from official public OData."""
import argparse,csv,gzip,hashlib,io,json,time,urllib.request,urllib.parse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
BASE='https://api.oregonlegislature.gov/odata/odataservice.svc/'
FIELDS={
'Measures':'SessionKey,MeasurePrefix,MeasureNumber,CatchLine,CurrentLocation,ChapterNumber,Vetoed,CreatedDate,ModifiedDate',
'MeasureHistoryActions':'MeasureHistoryId,SessionKey,MeasurePrefix,MeasureNumber,Chamber,ActionDate,ActionText,VoteText,CreatedDate,ModifiedDate',
'MeasureVotes':'MeasureVoteId,MeasureHistoryId,SessionKey,MeasurePrefix,MeasureNumber,Vote,Chamber,ActionDate,ActionText,VoteName,CreatedDate,ModifiedDate',
'Legislators':'SessionKey,LegislatorCode,FirstName,LastName,Title,Chamber,Party,DistrictNumber,WebSiteUrl,CreatedDate,ModifiedDate',
'MeasureSponsors':'MeasureSponsorId,SessionKey,MeasurePrefix,MeasureNumber,SponsorType,LegislatoreCode,CommitteeCode,SponsorLevel,CreatedDate,ModifiedDate'}
ORDER={'Measures':'MeasurePrefix,MeasureNumber','MeasureHistoryActions':'MeasureHistoryId','MeasureVotes':'MeasureVoteId','Legislators':'LegislatorCode','MeasureSponsors':'MeasureSponsorId'}
def fetch(url):
 for attempt in range(4):
  try:
   with urllib.request.urlopen(url,timeout=100) as r:raw=r.read()
   json.loads(raw) # Reject empty/HTML responses as failed reads, never successful pages.
   return raw
  except Exception:
   if attempt==3:raise
   time.sleep(2**attempt)
def table(entity,session,out):
 q={'$format':'json','$filter':"SessionKey eq '"+session+"'",'$select':FIELDS[entity],'$orderby':ORDER[entity],'$inlinecount':'allpages','$top':'5000'}
 url=BASE+entity+'?'+urllib.parse.urlencode(q);initial=url;rows=[];pages=[];expected=None;seen=set()
 while url:
  assert url not in seen,'Repeated pagination URL';seen.add(url)
  raw=fetch(url);j=json.loads(raw);batch=j['value'];rows.extend(batch);pages.append({'url':url,'sha256':hashlib.sha256(raw).hexdigest(),'rows':len(batch),'retrieved_at':datetime.now(timezone.utc).isoformat()})
  if expected is None:expected=int(j['odata.count'])
  link=j.get('odata.nextLink') or j.get('@odata.nextLink')
  if link:url=urllib.parse.urljoin(BASE,link)
  elif len(rows)<expected:
   assert batch,'Empty page before count reached';q['$skip']=str(len(rows));url=BASE+entity+'?'+urllib.parse.urlencode(q)
  else:url=None
 assert len(rows)==expected,(entity,len(rows),expected)
 cols=FIELDS[entity].split(',')
 with (out/(entity+'.csv.gz')).open('wb') as raw:
  with gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0) as z:
   with io.TextIOWrapper(z,encoding='utf8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows([{k:r.get(k) for k in cols} for r in rows])
 print(entity,len(rows),'pages',len(pages),flush=True)
 return entity,{'rows':len(rows),'source_count':expected,'pages':pages,'sha256':hashlib.sha256((out/(entity+'.csv.gz')).read_bytes()).hexdigest()}
def main():
 a=argparse.ArgumentParser();a.add_argument('--session',default='2025R1');a.add_argument('--out',type=Path,required=True);args=a.parse_args();args.out.mkdir(parents=True,exist_ok=True)
 with ThreadPoolExecutor(max_workers=3) as pool:results=dict(pool.map(lambda e:table(e,args.session,args.out),FIELDS))
 (args.out/'sources.json').write_text(json.dumps({'state':'Oregon','session':args.session,'tables':results,'scope':'Full source-count-verified session tables, not all Oregon history. No contacts requested.'},indent=2)+'\n')
if __name__=='__main__':main()
