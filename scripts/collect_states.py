"""Export whitelisted public-role fields from a pinned Open States people checkout.
Requires PyYAML. Fetch explicitly with --fetch; never exports biography/contact fields.
"""
import argparse,csv,gzip,hashlib,json,subprocess
from collections import Counter
from pathlib import Path
import yaml
PIN='bcdda400007b22d92cc889ca946d44a4c9811a28'
STATES='al ak az ar ca co ct de fl ga hi id il in ia ks ky la me md ma mi mn ms mo mt ne nv nh nj nm ny nc nd oh ok or pa ri sc sd tn tx ut vt va wa wv wi wy'.split()
OBSERVED='2026-11-13'
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=Path(__file__).parent/'upstream');ap.add_argument('--output',type=Path,default=Path(__file__).parent/'data');ap.add_argument('--fetch',action='store_true');a=ap.parse_args()
 if a.fetch:
  if not a.source.exists():subprocess.run(['git','clone','--filter=blob:none','--no-checkout','https://github.com/openstates/people.git',str(a.source)],check=True)
  subprocess.run(['git','-C',str(a.source),'fetch','origin',PIN],check=True);subprocess.run(['git','-C',str(a.source),'checkout','--detach',PIN],check=True)
 head=subprocess.check_output(['git','-C',str(a.source),'rev-parse','HEAD'],text=True).strip();assert head==PIN, f'Expected {PIN}, got {head}'
 a.output.mkdir(parents=True,exist_ok=True)
 people={};roles=[];parties=[];orgs=[];edges=[];sources=[];coverage=[]
 def provenance(path,obj):
  rel=path.relative_to(a.source).as_posix();url=f'https://github.com/openstates/people/blob/{PIN}/{rel}'
  refs=sorted(set(x.get('url','') for k in ['sources','links'] for x in obj.get(k,[]) if isinstance(x,dict) and x.get('url')))
  sources.append([obj.get('id',''),rel,url,hashlib.sha256(path.read_bytes()).hexdigest(),json.dumps(refs),OBSERVED]);return url
 for state in STATES:
  counts=Counter()
  for category in ['legislature','executive','retired']:
   files=sorted((a.source/'data'/state/category).glob('*.yml'))
   for path in files:
    obj=yaml.safe_load(path.read_text());pid=obj['id'];url=provenance(path,obj)
    valid=[r for r in obj.get('roles',[]) if r.get('type') in ['upper','lower','legislature','governor','lt_governor','attorney_general','secretary_of_state','treasurer','comptroller','auditor']]
    if not valid:continue
    counts[category]+=1
    people.setdefault(pid,[pid,obj['name'],state,category,url,OBSERVED])
    for r in valid:roles.append([pid,state,r.get('type',''),r.get('jurisdiction',''),r.get('district',''),str(r.get('start_date','')),str(r.get('end_date','')),category,url,OBSERVED])
    for p in obj.get('party',[]):parties.append([pid,p.get('name',''),str(p.get('start_date','')),str(p.get('end_date','')),url])
  for path in sorted((a.source/'data'/state/'committees').glob('*.yml')):
   obj=yaml.safe_load(path.read_text());oid=obj['id'];url=provenance(path,obj);counts['committees']+=1
   orgs.append([oid,obj['name'],state,obj.get('chamber',''),obj.get('classification',''),obj.get('jurisdiction',''),url,OBSERVED])
   for m in obj.get('members',[]):
    if m.get('person_id'):
     edges.append([m['person_id'],oid,'committee_member',m.get('role',''),state,url,OBSERVED]);counts['committee_edges']+=1
    else:counts['unresolved_committee_members']+=1
  coverage.append([state,*[counts[k] for k in ['legislature','executive','retired','committees','committee_edges','unresolved_committee_members']],OBSERVED])
 def write(name,cols,rows):
  with (a.output/name).open('w',newline='',encoding='utf-8') as f:
   w=csv.writer(f);w.writerow(cols.split(','));w.writerows(sorted(rows,key=lambda r:tuple(map(str,r))))
 write('state_people.csv','person_id,name,state,source_category,source_url,observed_at',people.values())
 write('state_roles.csv','person_id,state,role_type,jurisdiction,district,start_date,end_date,source_category,source_url,observed_at',roles)
 write('state_parties.csv','person_id,party,start_date,end_date,source_url',parties)
 write('state_organizations.csv','organization_id,name,state,chamber,classification,jurisdiction,source_url,observed_at',orgs)
 write('state_relationships.csv','source_id,target_id,relation,role,state,source_url,observed_at',edges)
 write('state_provenance.csv','entity_id,source_path,source_url,sha256,upstream_source_urls,observed_at',sources)
 write('state_coverage.csv','state,legislature_records,executive_records,retired_records,committees,committee_edges,unresolved_committee_members,observed_at',coverage)
 missing=sorted({e[0] for e in edges if e[0] not in people})
 summary={'upstream':'https://github.com/openstates/people','commit':PIN,'observed_at':OBSERVED,'states':len(coverage),'people':len(people),'roles':len(roles),'committees':len(orgs),'committee_edges':len(edges),'unresolved_edge_person_ids':missing,'license':'CC0 per upstream README','limitations':['Snapshot categories reflect upstream curation, not independently checked current officeholding.','Term dates and party intervals are retained as supplied; blank is unknown, not ongoing proof.','Retired data is historical but not an exhaustive state history.','Committee membership is not endorsement, personal coordination, or co-sponsorship.','No bill or roll-call records included.','All 50 state directories processed; DC and territories are excluded from this state layer.','Staff and private family connections are not collected.']}
 (a.output/'state_manifest.json').write_text(json.dumps(summary,indent=2)+'\n')
 compressed=[]
 for f in sorted(a.output.glob('*.csv')):
  if f.stat().st_size<100000:continue
  z=f.with_suffix('.csv.gz')
  with z.open('wb') as stream:
   with gzip.GzipFile(fileobj=stream,mode='wb',filename='',mtime=0,compresslevel=9) as out:out.write(f.read_bytes())
  assert gzip.decompress(z.read_bytes())==f.read_bytes()
  compressed.append({'filename':z.name,'bytes':z.stat().st_size,'sha256':hashlib.sha256(z.read_bytes()).hexdigest(),'uncompressed_bytes':f.stat().st_size})
 (a.output/'compressed_manifest.json').write_text(json.dumps(compressed,indent=2)+'\n')
 assert len(coverage)==50 and all(r[1]>0 for r in coverage)
 print(json.dumps({k:v for k,v in summary.items() if k!='unresolved_edge_person_ids'},indent=2));print('Unresolved committee person IDs:',len(missing))
if __name__=='__main__':main()
