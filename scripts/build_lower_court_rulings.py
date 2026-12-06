#!/usr/bin/env python3
"""Five hand-verified appellate dispositions, not a population-level voting score."""
import argparse,csv,hashlib,json,pathlib,subprocess,urllib.request
CASES=[
 dict(case_id='or-app-A97632-20000105',title='State v. Anlauf',court='Oregon Court of Appeals',system='State',date='2000-01-05',docket='A97632',citation='164 Or App 672',file='oregon-12426.pdf',url='https://cdm17027.contentdm.oclc.org/digital/api/collection/p17027coll5/id/12426/download',page=2,printed_page='673',quote='Conviction on Count 3 reversed; otherwise affirmed and remanded for resentencing.',affirmed=True,reversed=True,remanded=True,author='Deits',panel='De Muniz; Deits; Haselton'),
 dict(case_id='or-app-A98831-20000105',title='State v. Cunningham',court='Oregon Court of Appeals',system='State',date='2000-01-05',docket='A98831',citation='164 Or App 680',file='oregon-12435.pdf',url='https://cdm17027.contentdm.oclc.org/digital/api/collection/p17027coll5/id/12435/download',page=3,printed_page='681-a',quote='Affirmed.',affirmed=True,reversed=False,remanded=False,author='Edmonds',panel='Edmonds; Deits; Armstrong'),
 dict(case_id='or-app-A96529-20000105',title='State v. Baughman',court='Oregon Court of Appeals',system='State',date='2000-01-05',docket='A96529',citation='164 Or App 715',file='oregon-12424.pdf',url='https://cdm17027.contentdm.oclc.org/digital/api/collection/p17027coll5/id/12424/download',page=2,printed_page='716',quote='Reversed and remanded for new trial.',affirmed=False,reversed=True,remanded=True,author='Haselton',panel='Haselton; Deits; Wollheim'),
 dict(case_id='ca1-99-1758-20000531',title='United States v. Duclos',court='U.S. Court of Appeals, First Circuit',system='Federal',date='2000-05-31',docket='99-1758',citation='',file='ca1-2000-opinion-1.pdf',url='https://www.ca1.uscourts.gov/sites/ca1/files/opnfiles/99-1758-01A.pdf',page=16,printed_page='16',quote='Affirmed.',affirmed=True,reversed=False,remanded=False,author='Bownes',panel='Stahl; Bownes; Lynch'),
 dict(case_id='ca1-99-1701-20000526',title='Oliveras-Sifre v. Puerto Rico Department of Health',court='U.S. Court of Appeals, First Circuit',system='Federal',date='2000-05-26',docket='99-1701',citation='',file='ca1-2000-opinion-2.pdf',url='https://www.ca1.uscourts.gov/sites/ca1/files/opnfiles/99-1701-01A.pdf',page=10,printed_page='10',quote='Affirmed.',affirmed=True,reversed=False,remanded=False,author='Coffin',panel='Torruella; Coffin; Selya'),
]
PINS = {'oregon-12426.pdf': 'd9366ab74eddd45cdcdc01abae2449b9a12e08afafd3459bbcee1317de957089', 'oregon-12435.pdf': 'b3e6b3553fc26c1ab506e6012731892af208d68e4c25499dc7bd2246055c0bb3', 'oregon-12424.pdf': '81d068dd5951d53ed02529146b3f8955aefa3956238c577c67854c7f9f54e155', 'ca1-2000-opinion-1.pdf': '1b5e02105c2efb71e78ee87d16627c8d7b655c4ad8addf0a9e1a3ff93771c8b9', 'ca1-2000-opinion-2.pdf': '4468de8e57be939f02692bdcea3d1fc7c64dee4bb68173349f54e37a314931b8'}

def checked_pdf(name, data):
 if not data.startswith(b"%PDF") or hashlib.sha256(data).hexdigest() != PINS[name]:
  raise ValueError(f"Source differs from the reviewed PDF: {name}")
 return data

def write_csv(path,rows):
 with path.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def build(root,fetch=False):
 data=root/'data/lower-court-rulings';source=data/'sources';study=root/'studies/lower-court-rulings';source.mkdir(parents=True,exist_ok=True);study.mkdir(parents=True,exist_ok=True)
 manifest=[];rows=[];people=[]
 for c in CASES:
  p=source/c['file']
  if fetch and not p.exists():
   b=checked_pdf(c['file'], urllib.request.urlopen(c['url'],timeout=90).read());p.write_bytes(b)
  b=checked_pdf(c['file'], p.read_bytes());t=p.with_suffix('.txt')
  subprocess.run(['pdftotext','-layout',str(p),str(t)],check=True)
  page=t.read_text().split('\f')[c['page']-1]
  if ' '.join(c['quote'].split()) not in ' '.join(page.split()):
   raise ValueError(f"Disposition not found on the cited page: {c['case_id']}")
  digest=hashlib.sha256(b).hexdigest();manifest.append(dict(file=str(p.relative_to(root)),source_url=c['url'],sha256=digest,bytes=len(b)))
  rows.append(dict(case_id=c['case_id'],case_title=c['title'],court=c['court'],jurisdiction_system=c['system'],decision_date=c['date'],docket=c['docket'],citation=c['citation'],court_disposition=c['quote'],affirmed_component=str(c['affirmed']).lower(),reversed_component=str(c['reversed']).lower(),remanded_component=str(c['remanded']).lower(),policy_direction='unknown',party_alignment='not_assessed',judge_vote_count='unknown',source_url=c['url'],source_sha256=digest,pdf_page_1based=c['page'],printed_page=c['printed_page'],source_version='retrieved_official_pdf',selection='purposive_available_source_pilot'))
  for name in c['panel'].split('; '):
   people.append(dict(case_id=c['case_id'],judge_label_as_reported=name,relationship='panel_member',individual_position='not_coded',identity_join_status='unresolved_no_name_only_join',person_id='',source_url=c['url'],pinpoint='opinion opening panel roster'))
  people.append(dict(case_id=c['case_id'],judge_label_as_reported=c['author'],relationship='opinion_author',individual_position='not_inferred_from_authorship',identity_join_status='unresolved_no_name_only_join',person_id='',source_url=c['url'],pinpoint='opinion author heading'))
 people.append(dict(case_id='or-app-A98831-20000105',judge_label_as_reported='Armstrong',relationship='separate_opinion',individual_position='concurring_in_part_dissenting_in_part',identity_join_status='unresolved_no_name_only_join',person_id='',source_url=CASES[1]['url'],pinpoint='printed681-a; PDF3'))
 write_csv(data/'dispositions.csv',rows);write_csv(data/'judge_relationships.csv',people);(data/'source_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 import matplotlib;matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 import numpy as np
 vals=np.array([[c[k] for k in ['affirmed','reversed','remanded']] for c in CASES],dtype=int)
 fig,ax=plt.subplots(figsize=(11.8,5.5));fig.subplots_adjust(left=.42,right=.94,top=.80,bottom=.27)
 from matplotlib.colors import ListedColormap
 ax.imshow(vals,cmap=ListedColormap(['#f1f3f4','#41778d']),vmin=0,vmax=1,aspect='auto')
 ax.set_xticks(range(3),['Affirmed component','Reversed component','Remanded component'])
 labels=['OR · Anlauf · Jan 5, 2000','OR · Cunningham · Jan 5, 2000','OR · Baughman · Jan 5, 2000','1st Cir. · Duclos · May 31, 2000','1st Cir. · Oliveras-Sifre · May 26, 2000'];ax.set_yticks(range(5),labels)
 for i in range(5):
  for j in range(3):ax.text(j,i,'Recorded' if vals[i,j] else 'Not in coded disposition',ha='center',va='center',fontsize=8,color='white' if vals[i,j] else '#444')
 ax.set_xlabel(r'$D_{ij}$: component $j$ explicitly recorded in case $i$',labelpad=12)
 fig.suptitle('Lower-court rulings: five verified appellate dispositions',fontsize=16,y=.96)
 fig.text(.5,.875,'What did these courts do with the judgments under review?',ha='center',fontsize=10)
 fig.text(.04,.045,'Purposive 2000 sample, not representative rates. Components overlap; remand is not an ideology or party score.\nCourt judgments are separate from judge participation. No district/trial-court outcome coverage is claimed.',fontsize=9)
 for ext in ['png','pdf']:fig.savefig(study/f'disposition_components.{ext}',dpi=180)
 plt.close(fig)
 return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,default=pathlib.Path(__file__).resolve().parents[1]);p.add_argument('--fetch',action='store_true');a=p.parse_args();print(len(build(a.root,a.fetch)))
