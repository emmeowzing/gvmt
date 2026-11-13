"""Deterministic official-roster parser. Raw inputs cached separately, professional fields only exported.
No term-end inference of living status: official current Congress lists establish service;
FJC active/senior are explicit source-snapshot classifications, not Nov13 certification.
"""
import csv,json,re,hashlib
from pathlib import Path
import xml.etree.ElementTree as ET
import yaml
R=Path(__file__).resolve().parent; P=Path(__import__('os').environ.get('GVMT_FEDERAL_SEEDS','/tmp/us-civic-pilot')); ASOF='2026-11-13'; FJC_ASOF='2026-10-23'
FIELDS=['person_id','name','role','organization','jurisdiction','source_url','as_of','source_as_of','service_status','current_default','bioguide_id','lis_id','party','term_start','term_end','coverage_note']
rows=[]; services=[]; notes=[]
def write(fn,data,fields):
 with (R/fn).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(data)
def add(**kw): rows.append({k:kw.get(k,'') for k in FIELDS})
lookup={x['id']['bioguide']:x for x in yaml.safe_load((P/'legislators-current.yaml').read_text())}
for fn,chamber,url in [('house-current.xml','House','https://clerk.house.gov/xml/lists/MemberData.xml'),('senate-current.xml','Senate','https://www.senate.gov/general/contact_information/senators_cfm.xml')]:
 root=ET.parse(R/fn).getroot()
 for m in root.findall('.//member'):
  info=m.find('member-info') if chamber=='House' else m
  if info is None: continue
  bid=info.findtext('bioguideID' if chamber=='House' else 'bioguide_id','').strip()
  if not re.fullmatch('[A-Z][0-9]{6}',bid):
   notes.append({'type':'vacancy_or_unresolved','source':fn,'district':m.findtext('statedistrict','')});continue
  name=info.findtext('official-name','') if chamber=='House' else (info.findtext('first_name','')+' '+info.findtext('last_name','')).strip()
  state=info.find('state'); jurisdiction=state.get('postal-code','') if chamber=='House' else info.findtext('state','')
  role='U.S. Senator' if chamber=='Senate' else ('Delegate / Resident Commissioner' if jurisdiction in ['DC','PR','GU','AS','MP','VI'] else 'U.S. Representative')
  y=lookup.get(bid,{}); terms=[t for t in y.get('terms',[]) if t.get('type')==('sen' if chamber=='Senate' else 'rep') and str(t.get('start',''))<=ASOF<str(t.get('end',''))]
  term=terms[-1] if terms else {}
  add(person_id='bioguide:'+bid,name=name,role=role,organization='U.S. '+chamber,jurisdiction=jurisdiction,source_url=url,as_of=ASOF,source_as_of=root.get('publish-date',ASOF),service_status='current_official_roster',current_default='true',bioguide_id=bid,lis_id=y.get('id',{}).get('lis',''),party=info.findtext('party',''),term_start=term.get('start',''),term_end=term.get('end',''),coverage_note='Name/current status from official chamber roster; auxiliary LIS/term from community YAML by exact Bioguide ID' if y else 'Official roster; no auxiliary YAML match')
  for i,t in enumerate(y.get('terms',[])):
   services.append({'service_id':f'congress:{bid}:{i}','person_id':'bioguide:'+bid,'organization':'U.S. '+('Senate' if t['type']=='sen' else 'House'),'role':t['type'],'start':str(t['start']),'end':str(t['end']),'senior_date':'','termination_reason':'','source_url':'https://github.com/unitedstates/congress-legislators/blob/main/legislators-current.yaml','source_as_of':ASOF})
write('congress_current.csv',rows,FIELDS)
# FJC service history preserves terminated services; active and senior kept separate.
judges={x['nid']:x for x in csv.DictReader((R/'fjc-judges.csv').open(encoding='utf-8-sig'))}
fjc_rows=[]
for s in csv.DictReader((R/'fjc-service.csv').open(encoding='utf-8-sig')):
 nid=s['nid']; j=judges[nid]; pid='fjc:'+nid; start=s['Commission Date'] or s['Recess Appointment Date']; end=s['Termination Date']
 services.append({'service_id':f'fjc:{nid}:{s["Sequence"]}','person_id':pid,'organization':s['Court Name'],'role':s['Appointment Title'],'start':start,'end':end,'senior_date':s['Senior Status Date'],'termination_reason':s['Termination'],'source_url':'https://www.fjc.gov/node/'+nid,'source_as_of':FJC_ASOF})
 if not start or start>FJC_ASOF or end or j['Death Year']: continue
 status='senior' if s['Senior Status Date'] and s['Senior Status Date']<=FJC_ASOF else 'active'
 name=' '.join(j[k] for k in ['First Name','Middle Name','Last Name','Suffix'] if j[k])
 fjc_rows.append({k:v for k,v in dict(person_id=pid,name=name,role=s['Appointment Title'],organization=s['Court Name'],jurisdiction='United States',source_url='https://www.fjc.gov/node/'+nid,as_of=ASOF,source_as_of=FJC_ASOF,service_status=status+'_as_of_fjc_snapshot',current_default='false',term_start=start,term_end=end,coverage_note='FJC updates paused; service ongoing as of 2026-10-23 only. Excluded from strict Nov13 current default pending freshness verification. Article III scope excludes magistrate/bankruptcy judges.').items()})
write('judiciary_snapshot_ongoing.csv',fjc_rows,FIELDS)
# Historical identity dictionary exports only names and source IDs; no demographics.
write('judiciary_people_history.csv',[{'person_id':'fjc:'+nid,'name':' '.join(j[k] for k in ['First Name','Middle Name','Last Name','Suffix'] if j[k]),'source_url':'https://www.fjc.gov/node/'+nid,'source_as_of':FJC_ASOF} for nid,j in judges.items()],['person_id','name','source_url','source_as_of'])
write('federal_service_history.csv',services,['service_id','person_id','organization','role','start','end','senior_date','termination_reason','source_url','source_as_of'])
# Keep the verified latest SCOTUS and president pilot, excluding all governors here.
extra=[]
for fn in ['public_staff_justices.csv','roster-people-executive.csv']:
 for x in csv.DictReader((P/fn).open()):
  if not (x['person_id'].startswith('scotus-') or x['role']=='President'):continue
  x.update(source_as_of=x['as_of'],as_of=ASOF,service_status='current_official_roster',current_default='true',coverage_note='Reused official-source pilot; exact source URL retained')
  extra.append(x)
write('executive_scotus_current.csv',extra,FIELDS)
write('people_current_default.csv',rows+extra,FIELDS)
manifest={'retrieved_at':ASOF,'scope':'Current official Congress roster plus president/SCOTUS; separate FJC 2026-10-23 ongoing-service snapshot','counts':{'congress':len(rows),'house':sum(x['organization']=='U.S. House' for x in rows),'senate':sum(x['organization']=='U.S. Senate' for x in rows),'executive_scotus':len(extra),'fjc_ongoing_services':len(fjc_rows),'fjc_unique_people':len(set(x['person_id'] for x in fjc_rows)),'fjc_active':sum(x['service_status'].startswith('active') for x in fjc_rows),'fjc_senior':sum(x['service_status'].startswith('senior') for x in fjc_rows)},'exceptions':notes,'source_freshness_note':'https://www.fjc.gov/history/judges says updates paused; current through October 23, 2026','sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [R/'house-current.xml',R/'senate-current.xml',R/'fjc-service.csv',R/'fjc-judges.csv',P/'legislators-current.yaml']}}
(R/'coverage.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest['counts']))
