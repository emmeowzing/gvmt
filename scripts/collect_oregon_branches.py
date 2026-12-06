"""Normalize Oregon official judiciary and supplied public executive source rows."""
import argparse,csv,html,hashlib,json,re,urllib.request
from pathlib import Path
from datetime import datetime,timezone
COURT_URL="https://www.courts.oregon.gov/courts/_api/web/lists/getbytitle(%27Judges%27)/items?$select=ID,Title,FirstName,Job_x0020_Title,Company_x0020_Name,Judicial_x0020_District,FullName&$top=1000"
def main():
 a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);a.add_argument('--court-cache',type=Path,required=True);a.add_argument('--fetch',action='store_true');a.add_argument('--executive-csv',type=Path);a.add_argument('--governors-csv',type=Path);x=a.parse_args();x.out.mkdir(parents=True,exist_ok=True);now=datetime.now(timezone.utc).isoformat()
 if x.fetch:
  req=urllib.request.Request(COURT_URL,headers={'Accept':'application/json;odata=verbose'})
  with urllib.request.urlopen(req,timeout=60) as r:x.court_cache.write_bytes(r.read())
 raw=x.court_cache.read_bytes();j=json.loads(raw);assert '__next' not in j['d'],'Pagination must be followed before claiming complete list';rows=[]
 for r in j['d']['results']:
  name=' '.join(html.unescape(re.sub('<[^>]+>',' ',r['FullName'] or '')).split()) or ' '.join([r['FirstName'] or '',r['Title'] or ''])
  rows.append({'person_id':'or-judicial-list:'+str(r['ID']),'name':name,'role':r['Job_x0020_Title'],'court':r['Company_x0020_Name'],'judicial_district':r['Judicial_x0020_District'],'source_url':COURT_URL,'observed_at':now,'scope':'listed_in_current_official_directory_not_legal_term_attestation'})
 with (x.out/'Judiciary.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 executive=[];sources=[]
 for p in [x.executive_csv,x.governors_csv]:
  if not p:continue
  sources.append({'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
  with p.open() as f:
   for r in csv.DictReader(f):
    if (r.get('state') or r.get('jurisdiction')) not in ['Oregon','OR']:continue
    executive.append({'person_id':r['person_id'],'name':r['name'],'role':r['role'],'organization':r['organization'],'source_url':r['source_url'],'observed_at':r.get('observed_at') or r.get('as_of'),'scope':'association_roster_not_independent_state_office_confirmation'})
 if executive:
  with (x.out/'Executive.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(executive[0]));w.writeheader();w.writerows(executive)
 (x.out/'branch_sources.json').write_text(json.dumps({'judiciary':{'source_url':COURT_URL,'raw_sha256':hashlib.sha256(raw).hexdigest(),'rows':len(rows),'observed_at':now,'pagination_complete':True},'executive':{'rows':len(executive),'input_sources':sources},'gaps':['No judicial opinions/case outcomes modeled','No judge ideology or legislative vote comparison','Executive appointments/subordinate staff incomplete','No election-date join or PC2 comparison reproduced']},indent=2)+'\n');print(len(rows),'judicial directory rows;',len(executive),'executive rows')
if __name__=='__main__':main()
