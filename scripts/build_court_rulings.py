"""Bounded hand-reviewed Court/law joins; not a general opinion classifier."""
from pathlib import Path
import argparse,csv,json,hashlib,subprocess,urllib.request
ROOT=Path(__file__).resolve().parent.parent
P=ROOT/'data'/'court-rulings'
PIN=P/'manifest.json'
SOURCES={
 '22-451_7m58.pdf':'https://www.supremecourt.gov/opinions/23pdf/22-451_7m58.pdf',
 '22-448_o7jp.pdf':'https://www.supremecourt.gov/opinions/23pdf/22-448_o7jp.pdf',
 '22-976_e29g.pdf':'https://www.supremecourt.gov/opinions/23pdf/22-976_e29g.pdf',
 '5usc706.html':'https://www.govinfo.gov/content/pkg/USCODE-2023-title5/html/USCODE-2023-title5-partI-chap7-sec706.htm',
 '12usc5497.html':'https://www.govinfo.gov/content/pkg/USCODE-2023-title12/html/USCODE-2023-title12-chap53-subchapV-partA-sec5497.htm',
 '26usc5845.html':'https://www.govinfo.gov/content/pkg/USCODE-2023-title26/html/USCODE-2023-title26-subtitleE-chap53-subchapB-partI-sec5845.htm',
 'court-policies.html':'https://www.supremecourt.gov/policies/web_policies_and_notices.aspx',
 '17usc105.html':'https://www.govinfo.gov/content/pkg/USCODE-2023-title17/html/USCODE-2023-title17-chap1-sec105.htm',
}
for d in ['22-451','22-448','22-976']:SOURCES[d+'.html']='https://www.supremecourt.gov/docket/docketfiles/html/public/'+d+'.html'
JUSTICES=['Roberts','Thomas','Alito','Sotomayor','Kagan','Gorsuch','Kavanaugh','Barrett','Jackson']
CASES=[dict(docket='22-451',case_name='Loper Bright Enterprises v. Raimondo',date='2024-06-28',file='22-451_7m58.pdf',disposition='vacated_and_remanded',majority=['Roberts','Thomas','Alito','Gorsuch','Kavanaugh','Barrett'],dissent=['Sotomayor','Kagan'],no_part=['Jackson'],author='Roberts',concurrences=['Thomas','Gorsuch'],vote_page=8,law='5usc706',law_label='Administrative Procedure Act: scope of review, 5 USC 706',law_page=3,relation='interprets',holding='Independent judicial judgment on statutory interpretation; Chevron deference overruled. This is not an invalidation of the APA.',guard='JACKSON, J., took no part',note='Companion Relentless 22-1219 is NOT a second case here; Jackson joined dissent only in that companion.'),
 dict(docket='22-448',case_name='CFPB v. Community Financial Services Association',date='2024-05-16',file='22-448_o7jp.pdf',disposition='reversed_and_remanded',majority=['Thomas','Roberts','Sotomayor','Kagan','Kavanaugh','Barrett','Jackson'],dissent=['Alito','Gorsuch'],no_part=[],author='Thomas',concurrences=['Kagan','Jackson'],vote_page=4,law='12usc5497',law_label='CFPB funding, 12 USC 5497',law_page=5,relation='rejects_constitutional_challenge_to',holding='CFPB funding mechanism complies with the Appropriations Clause; no judgment on all possible constitutional challenges.',guard='ALITO,',note='7–2 holding is issue-specific; no party or ideological coding.'),
 dict(docket='22-976',case_name='Garland v. Cargill',date='2024-06-14',file='22-976_e29g.pdf',disposition='affirmed',majority=['Thomas','Roberts','Alito','Gorsuch','Kavanaugh','Barrett'],dissent=['Sotomayor','Kagan','Jackson'],no_part=[],author='Thomas',concurrences=['Alito'],vote_page=4,law='26usc5845',law_label='National Firearms Act definition, 26 USC 5845(b)',law_page=5,relation='interprets',holding='ATF rule exceeded the statute’s definition; statutory interpretation, not a Second Amendment holding or invalidation of the statute.',guard='which KAGAN and JACKSON',note='Affirms lower court judgment against agency statutory interpretation.')]
def write_csv(p,rows):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def validate_case(c):
 groups=c['majority']+c['dissent']+c['no_part'];assert len(groups)==9 and set(groups)==set(JUSTICES) and len(set(groups))==9
 assert c['author'] in c['majority'];assert not set(c['no_part'])&set(c['majority']+c['dissent'])
def build(root,fetch=False):
 pins={Path(r['file']).name:r for r in json.loads(PIN.read_text())}
 if set(pins)!=set(SOURCES):raise ValueError('Court source pin does not match source list')
 src=root/'sources';src.mkdir(parents=True,exist_ok=True)
 for name,url in SOURCES.items():
  dest=src/name
  pin=pins[name]
  if pin['url']!=url:raise ValueError(f'Pinned URL mismatch: {name}')
  if fetch and not dest.exists():
   with urllib.request.urlopen(url,timeout=60) as response:blob=response.read()
   if hashlib.sha256(blob).hexdigest()!=pin['sha256']:raise ValueError(f'Upstream changed; re-review required: {name}')
   dest.write_bytes(blob)
  if not dest.exists():raise FileNotFoundError(f'Missing source: {dest}; run --fetch')
  if hashlib.sha256(dest.read_bytes()).hexdigest()!=pin['sha256']:raise ValueError(f'Unreviewed source bytes: {name}')
  if name.endswith('.pdf'):subprocess.run(['pdftotext','-layout',str(dest),str(dest.with_suffix('.txt'))],check=True)
 nodes=[];edges=[];cases=[];votes=[]
 for j in JUSTICES:nodes.append(dict(node_id='justice:'+j,node_type='justice',label=j,source_url='https://www.supremecourt.gov/about/biographies.aspx'))
 for c in CASES:
  validate_case(c);url=SOURCES[c['file']];text=(src/c['file']).with_suffix('.txt').read_text();page=text.split('\f')[c['vote_page']-1];assert c['guard'] in page
  law_num=c['law'].split('usc')[1];assert law_num in text.split('\f')[c['law_page']-1]
  cid='scotus:'+c['docket'];lid='usc:'+c['law'];nodes.extend([dict(node_id=cid,node_type='case',label=c['case_name'],source_url=url),dict(node_id=lid,node_type='statutory_provision',label=c['law_label'],source_url=SOURCES[c['law']+'.html'])])
  cases.append(dict(case_id=cid,docket=c['docket'],case_name=c['case_name'],decision_date=c['date'],congress=118,disposition=c['disposition'],majority=len(c['majority']),dissent=len(c['dissent']),nonparticipating=len(c['no_part']),holding_summary=c['holding'],notes=c['note'],source_url=url,vote_pdf_page=c['vote_page'],docket_source=SOURCES[c['docket']+'.html']))
  edges.append(dict(source=cid,target=lid,relation=c['relation'],date=c['date'],source_url=url,evidence_pdf_page=c['law_page']))
  for j in JUSTICES:
   status='majority' if j in c['majority'] else 'dissent' if j in c['dissent'] else 'nonparticipating'
   votes.append(dict(case_id=cid,justice_id='justice:'+j,judgment_position=status,opinion_author=j==c['author'],separate_concurrence_author=j in c['concurrences'],date=c['date'],source_url=url,evidence_pdf_page=c['vote_page']))
   edges.append(dict(source='justice:'+j,target=cid,relation='joined_'+status if status!='nonparticipating' else 'did_not_participate',date=c['date'],source_url=url,evidence_pdf_page=c['vote_page']))
 for name,rows in [('nodes',nodes),('edges',edges),('cases',cases),('justice_case_positions',votes)]:write_csv(root/(name+'.csv'),rows)
 (root/'coverage.json').write_text(json.dumps(dict(cases=3,justices=9,justice_case_records=27,participating_votes=26,statutory_links=3,graph_nodes=len(nodes),graph_edges=len(edges),method='hand-reviewed official opinion/docket pilot; source-page guards; no ideology inference',lower_federal_courts=0,complete_court_history=False),indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,default=P);p.add_argument('--fetch',action='store_true');a=p.parse_args();build(a.directory,a.fetch)
