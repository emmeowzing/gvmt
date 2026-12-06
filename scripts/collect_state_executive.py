"""Public state-executive role snapshots; no contacts or inferred personal links."""
import argparse,csv,hashlib,html,json,re,urllib.request
from pathlib import Path
from collections import Counter
from datetime import datetime,timezone
URLS={'ags':'https://www.naag.org/find-my-ag/','nass':'https://www.nass.org/memberships/secretaries-statelieutenant-governors','treasurers':'https://nast.org/find-your-state-treasurer/','ca-cabinet':'https://www.gov.ca.gov/about/cabinet/'}
STATES='Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming'.split('|')
def text(x):return ' '.join(html.unescape(re.sub('<[^>]+>',' ',x)).split())
def slug(x):return re.sub('[^a-z0-9]+','-',x.lower()).strip('-')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=Path(__file__).parent);ap.add_argument('--fetch',action='store_true');a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True);when=datetime.now(timezone.utc).isoformat();data={};sources=[]
 for key,url in URLS.items():
  p=a.out/(key+'.html')
  if a.fetch:
   req=urllib.request.Request(url,headers={'User-Agent':'PublicResearchSnapshot/1.0'})
   with urllib.request.urlopen(req,timeout=45) as r:p.write_bytes(r.read(5_000_000))
  data[key]=p.read_text();sources.append({'source':url,'cached_file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'observed_at':when})
 rows=[];offices={};edges=[]
 def add(state,name,role,org,source,person_source,quality):
  pid='public-executive:'+slug(state)+':'+slug(name);oid='state-executive-office:'+slug(state)+':'+slug(org)
  rows.append(dict(person_id=pid,name=name,state=state,role=role,organization=org,office_id=oid,source_url=source,linked_profile_url=person_source,observed_at=when,verification=quality))
  offices[oid]=dict(office_id=oid,state=state,name=org,source_url=source,linked_url=person_source)
  edges.append(dict(source_id=pid,target_id=oid,relation='listed_public_officeholder',role=role,source_url=source,observed_at=when))
 pattern=r'<h2 class="fl-post-title"><a href=[\'\"]([^\'\"]+)[\'\"][^>]*>(.*?)</a></h2>\s*<div class="fl-post-meta">(.*?)</div>'
 for url,name,state in re.findall(pattern,data['ags'],re.S):
  state=text(state);acting=' (Acting)' in state;state=state.replace(' (Acting)','');add(state,text(name),'Acting Attorney General' if acting else 'Attorney General','Office of the Attorney General',URLS['ags'],html.unescape(url),'association_roster_not_independent_state_site')
 for block in re.findall(r'<article class="secretary .*?</article>',data['nass'],re.S):
  h=re.search(r'<h2><a href="([^"]+)"[^>]*>(.*?)</a></h2>',block,re.S);n=re.search(r'<p><strong><a href="([^"]+)"[^>]*>(.*?)</a></strong></p>\s*<p>(.*?)</p>',block,re.S)
  if not(h and n):raise ValueError('NASS changed structure; refuse guessing')
  state=re.sub(r'\s*\(CEO\)|\*','',text(h[2])).strip();state={'Amer. Samoa':'American Samoa','U.S. Virgin Islands':'Virgin Islands'}.get(state,state)
  name=re.sub(r'\s*\([RDI]\)$','',text(n[2]));role=text(n[3]);add(state,name,role,role.split(' - ')[0],URLS['nass'],html.unescape(n[1]),'association_roster_not_independent_state_site')
 for org,title in re.findall(r'<h2>\s*<a[^>]+>(.*?)</a>.*?</h2>\s*<p class="title">(.*?)</p>',data['ca-cabinet'],re.S):
  title=text(title);m=re.match(r'(Executive Director|Adjutant General|Chief Service Officer|Secretary|Director|President) (.+)',title)
  if not m:raise ValueError('Unrecognized cabinet role '+title)
  add('California',m[2],m[1],text(org),URLS['ca-cabinet'],URLS['ca-cabinet'],'official_governor_cabinet_roster')
 for url,state in re.findall(r'<a href="([^"]+)"[^>]*>([^<>]+)</a>',data['treasurers']):
  state=text(state)
  if state not in STATES:continue
  oid='state-executive-office:'+slug(state)+':treasury-directory-target';offices[oid]=dict(office_id=oid,state=state,name='Treasury-related office (directory label; officer not verified)',source_url=URLS['treasurers'],linked_url=html.unescape(url))
 assert sum(r['role'].endswith('Attorney General') and r['state'] in STATES for r in rows)==50
 assert len({r['person_id'] for r in rows})==len(rows),'Duplicate role identity needs explicit resolution'
 def write(name,rs):
  with (a.out/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
 write('people.csv',rows);write('offices.csv',list(offices.values()));write('relationships.csv',edges)
 cov=[]
 for state in STATES:
  rs=[r for r in rows if r['state']==state];cov.append(dict(state=state,attorney_general=sum(r['role'].endswith('Attorney General') for r in rs),nass_roster=sum(r['source_url']==URLS['nass'] for r in rs),cabinet_rows=sum(r['verification']=='official_governor_cabinet_roster' for r in rs),treasury_office_directory=int('state-executive-office:'+slug(state)+':treasury-directory-target' in offices),cabinet_coverage='partial official roster' if state=='California' else 'not collected',recursive_depth='officeholder-to-office only; subordinate agencies/staff not collected'))
 write('coverage.csv',cov)
 manifest={'sources':sources,'people_rows':len(rows),'states_with_people':len({r['state'] for r in rows if r['state'] in STATES}),'role_counts':dict(Counter(r['role'] for r in rows)),'office_nodes':len(offices),'edges':len(edges),'scope':'All50-state AG roster; NASS published SOS/LG roster; California official cabinet pilot; treasury-office URL inventory only. Not complete state executive trees.','identity':'Source-scoped public identifiers; do not merge with Open States or other namespaces by names alone.','snapshot':'Observed roster, not legal term-start/end attestation. Election winners may differ from serving roster; source discrepancies need review.','known_gaps':['Cabinet and subordinate-agency trees for49 states','Treasurers/auditors/controllers person roster','Staff and appointments evidence','Association roster independent state-office confirmation'],'errors':[{'url':'https://www.naag.org/attorneys-general/whos-my-ag/','status':404,'resolved_by':URLS['ags']},{'url':'https://nast.org/state-treasurer-directory/','status':404,'resolved_by':URLS['treasurers']}]}
 (a.out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps({k:v for k,v in manifest.items() if k!='sources'},indent=2))
if __name__=='__main__':main()
