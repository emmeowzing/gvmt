"""Cross-check the expanded latest vote snapshot against downloaded official pilot XML."""
import csv,gzip,json,xml.etree.ElementTree as ET
from pathlib import Path
p=Path(__file__).parent
member={}
with (p/'data/member_terms.csv').open() as f:
 for r in csv.DictReader(f):
  if r['congress']=='119' and r['chamber']=='House':member[r['person_id']]=r['bioguide_id']
events={}
with (p/'data/rollcalls.csv').open() as f:
 for r in csv.DictReader(f):
  if r['congress']=='119' and r['chamber']=='House' and r['date'].startswith('2025'):
   events[r['event_id']]=r
votes={}
with gzip.open(p/'data/votes-119.csv.gz','rt') as f:
 for r in csv.DictReader(f):
  if r['event_id'] in events and r['cast_code'] in ('1','6') and member.get(r['person_id']):votes[(r['event_id'],member[r['person_id']])]='Yea' if r['cast_code']=='1' else 'Nay'
checks=[]
for event,r in events.items():
 path=Path('/tmp/us-civic-pilot/cache')/f"House-{int(r['clerk_rollnumber'])}.xml"
 if not path.exists():continue
 root=ET.parse(path);compared=0;different=[]
 for row in root.findall('./vote-data/recorded-vote'):
  choice=row.findtext('vote');person=row.find('legislator').get('name-id');other=votes.get((event,person))
  if choice in ('Yea','Nay') and other:
   compared+=1
   if choice!=other:different.append(person)
 checks.append({'event_id':event,'official_url':f"https://clerk.house.gov/evs/2025/roll{int(r['clerk_rollnumber']):03}.xml",'matched_actual_yea_nay':compared,'different':different})
report={'matched_rollcalls':len(checks),'matched_actual_yea_nay':sum(x['matched_actual_yea_nay'] for x in checks),'disagreements':sum(len(x['different']) for x in checks),'checks':checks,'limits':'Only overlapping named actual Yea/Nay House ballots tested; not validation of the entire historical dataset.'}
(p/'data/official_crosscheck.json').write_text(json.dumps(report,indent=2)+'\n');print({k:v for k,v in report.items() if k!='checks'})
assert report['disagreements']==0
