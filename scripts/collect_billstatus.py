"""Collect official GPO bulk Bill Status without guessing individual bill numbers."""
import argparse,csv,datetime,hashlib,json,time,urllib.request,zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import xml.etree.ElementTree as E
ROOT=Path(__file__).resolve().parent
TYPES=['hr','s','hres','sres','hjres','sjres','hconres','sconres']
def fetch(job):
 congress,kind,offline=job
 url=f'https://www.govinfo.gov/bulkdata/BILLSTATUS/{congress}/{kind}/BILLSTATUS-{congress}-{kind}.zip'
 path=ROOT/'raw'/f'BILLSTATUS-{congress}-{kind}.zip';error=''
 for attempt in range(3):
  try:
   if not path.exists():
    if offline:raise FileNotFoundError(path.name)
    with urllib.request.urlopen(url,timeout=90) as r:data=r.read(150_000_000)
    with zipfile.ZipFile(__import__('io').BytesIO(data)) as z:assert z.testzip() is None
    path.write_bytes(data)
   return path,url,''
  except Exception as exc:
   error=type(exc).__name__+': '+str(exc)
   if offline:break
   time.sleep(2**attempt)
 return path,url,error
def write(name,cols,rows):
 with (ROOT/name).open('w',newline='',encoding='utf-8') as f:
  w=csv.writer(f);w.writerow(cols.split(','));w.writerows(rows)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--congresses',default='119');ap.add_argument('--offline',action='store_true');a=ap.parse_args()
 (ROOT/'raw').mkdir(exist_ok=True)
 jobs=[(int(c),t,a.offline) for c in a.congresses.split(',') for t in TYPES]
 with ThreadPoolExecutor(max_workers=4) as p:files=list(p.map(fetch,jobs))
 people={};bills=[];rels=[];actions=[];related=[];manifest=[];errors=[];quarantined=[]
 for path,url,error in files:
  if error:manifest.append(dict(source_url=url,error=error));continue
  digest=hashlib.sha256(path.read_bytes()).hexdigest();count=0
  with zipfile.ZipFile(path) as z:
   for entry in sorted(z.namelist()):
    if not entry.endswith('.xml'):continue
    try:
     bill=E.fromstring(z.read(entry)).find('bill')
     if bill is None:continue
     c,t,n=[bill.findtext(x,'') for x in ('congress','type','number')]
     if not(c and t and n):
      quarantined.append({'archive':url,'file':entry,'reason':'Missing bill identity; official reserved placeholder or incomplete source','title':bill.findtext('title','')});continue
     bid=f'{c}-{t}-{n}'
     src=f'https://www.govinfo.gov/bulkdata/BILLSTATUS/{c}/{t.lower()}/BILLSTATUS-{c}{t.lower()}{n}.xml'
     intro=bill.findtext('introducedDate','');updated=bill.findtext('updateDate','')
     bills.append((bid,c,t,n,bill.findtext('title',''),intro,updated,src));count+=1
     for tag,relation in [('sponsors','sponsored'),('cosponsors','cosponsored')]:
      for person in bill.findall(f'./{tag}/item'):
       bio=person.findtext('bioguideId','')
       if not bio:continue
       pid='bioguide:'+bio
       name=' '.join(person.findtext(x,'') for x in ('firstName','middleName','lastName')).replace('  ',' ').strip()
       rec=(pid,name,bill.findtext('originChamber','')+' member','U.S. Congress',person.findtext('state',''),src,updated)
       if pid not in people or updated>people[pid][-1]:people[pid]=rec
       rels.append((pid,bid,relation,bid,person.findtext('sponsorshipDate',intro),person.findtext('sponsorshipWithdrawnDate',''),person.findtext('isOriginalCosponsor',''),person.findtext('party',''),src))
     for i,act in enumerate(bill.findall('./actions/item')):
      actions.append((bid+':action:'+str(i),bid,act.findtext('actionDate',''),act.findtext('actionCode',''),act.findtext('type',''),act.findtext('text',''),src))
     for item in bill.findall('./relatedBills/item'):
      other='-'.join(item.findtext(x,'') for x in ('congress','type','number'))
      for det in item.findall('./relationshipDetails/item'):related.append((bid,other,det.findtext('type',''),det.findtext('identifiedBy',''),src))
    except Exception as exc:errors.append({'file':entry,'error':repr(exc)})
  manifest.append(dict(source_url=url,local_file=str(path.relative_to(ROOT)),sha256=digest,xml_records=count,error=''))
 write('people.csv','person_id,name,role,organization,jurisdiction,source_url,as_of',sorted(people.values()))
 write('bills.csv','bill_id,congress,type,number,title,introduced_date,updated_at,source_url',sorted(bills))
 write('relationships.csv','source_id,target_id,relation,event_id,event_date,withdrawn_date,is_original,party_at_event,source_url',sorted(set(rels)))
 write('actions.csv','action_id,bill_id,event_date,action_code,type,text,source_url',sorted(actions))
 write('related_bills.csv','source_id,target_id,relation,identified_by,source_url',sorted(set(related)))
 out={'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'requested_congresses':a.congresses,'archives':manifest,'parse_errors':errors,'quarantined':quarantined,'counts':{'people':len(people),'bills':len(bills),'relationships':len(set(rels)),'actions':len(actions),'related_bills':len(set(related))},'limitations':['Current archive snapshot, not exhaustive historical Congress coverage.','Bill-mediated edges are not personal endorsements or evidence of private coordination.','Actions retain source text; no personal floor-mover edge inferred from unstructured text.','Cosponsorship withdrawal dates retained.','A member can have multiple chamber roles over time; person role is latest observed record, event retains source.']}
 (ROOT/'coverage.json').write_text(json.dumps(out,indent=2));print(json.dumps(out['counts']),flush=True)
if __name__=='__main__':main()
