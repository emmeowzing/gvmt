"""Render identically structured, comparable studies for the 50-state snapshot."""
import argparse,csv,gzip,json
from collections import Counter,defaultdict
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

STATES=dict(zip(
 'ak al ar az ca co ct de fl ga hi ia id il in ks ky la ma md me mi mn mo ms mt nc nd ne nh nj nm nv ny oh ok or pa ri sc sd tn tx ut va vt wa wi wv wy'.split(),
 'Alaska|Alabama|Arkansas|Arizona|California|Colorado|Connecticut|Delaware|Florida|Georgia|Hawaii|Iowa|Idaho|Illinois|Indiana|Kansas|Kentucky|Louisiana|Massachusetts|Maryland|Maine|Michigan|Minnesota|Missouri|Mississippi|Montana|North Carolina|North Dakota|Nebraska|New Hampshire|New Jersey|New Mexico|Nevada|New York|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Virginia|Vermont|Washington|Wisconsin|West Virginia|Wyoming'.split('|')))
def read(folder,name):
 p=folder/name
 f=p.open(newline='',encoding='utf-8') if p.exists() else gzip.open(str(p)+'.gz','rt',newline='',encoding='utf-8')
 with f: return list(csv.DictReader(f))

def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,default=Path('data/states'));p.add_argument('--out',type=Path,default=Path('studies/states'));a=p.parse_args()
 coverage={x['state']:x for x in read(a.data,'state_coverage.csv')}
 people=read(a.data,'state_people.csv');orgs=read(a.data,'state_organizations.csv');links=read(a.data,'state_relationships.csv')
 assert set(coverage)==set(STATES)
 org={r['organization_id']:r for r in orgs}; sizes=defaultdict(Counter)
 for r in links:sizes[r['state']][r['target_id']]+=1
 plt.rcParams.update({'svg.fonttype':'none','svg.hashsalt':'gvmt-states-v1','font.family':'serif','font.serif':['EB Garamond','Garamond','DejaVu Serif']})
 a.out.mkdir(parents=True,exist_ok=True)
 index=['# State studies','','One directory for each of the 50 states. Directory and committee coverage is not state bill or vote coverage.','']
 for state,name in sorted(STATES.items(),key=lambda x:x[1]):
  s=a.out/state;s.mkdir(exist_ok=True);c=coverage[state]
  current=[r for r in people if r['state']==state and r['source_category']=='legislature']
  # Store observed data as-is; never fabricate a committee absence.
  bars=sorted(((n,org[k]['name']+' ('+(org[k]['chamber'] or 'unspecified')+')') for k,n in sizes[state].items() if k in org),reverse=True)[:8]
  fig,ax=plt.subplots(figsize=(7,3.3));fig.subplots_adjust(left=.47,right=.97,top=.74,bottom=.22)
  fig.suptitle(f'{name} legislative committees',y=.98,fontsize=17)
  fig.text(.5,.86,'Which committees have the most documented member links?',ha='center',fontsize=11)
  if bars:
   ax.barh(range(len(bars)),[n for n,_ in bars],color='#326d73');ax.set_yticks(range(len(bars)),[label[:57] for _,label in bars],fontsize=8);ax.invert_yaxis()
   ax.set_xlabel('Documented membership links',fontsize=9)
  else:
   ax.axis('off');ax.text(.5,.55,'No documented committee links in snapshot',ha='center',va='center',transform=ax.transAxes)
  fig.text(.5,.035,'Open States directory snapshot. Missing records are not evidence of zero membership.',ha='center',fontsize=7)
  fig.savefig(s/'committee-membership.svg',metadata={'Date':None});plt.close(fig)
  (s/'README.md').write_text(f"""# {name}

[Committee membership study](committee-membership.svg)

| Source measure | Count |
|---|---:|
| Legislative directory records | {c['legislature_records']} |
| Executive directory records | {c['executive_records']} |
| Historical directory records | {c['retired_records']} |
| Committee records | {c['committees']} |
| Documented membership links | {c['committee_edges']} |
| Unresolved committee member IDs | {c['unresolved_committee_members']} |

Source: pinned Open States People snapshot; source categories are not a live roster guarantee. State bill histories, roll-call alignment, and K-means are **not collected** in this study. No blank value is imputed as zero.
""")
  index.append(f'- [{name}]({state}/README.md)')
 (a.out/'README.md').write_text('\n'.join(index)+'\n')
if __name__=='__main__':main()
