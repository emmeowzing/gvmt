from pathlib import Path
import os,tempfile,csv,argparse
os.environ.setdefault('MPLCONFIGDIR',str(Path(tempfile.gettempdir())/'court-rulings-mpl'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap,BoundaryNorm
from matplotlib.patches import Patch
import numpy as np
ROOT=Path(__file__).resolve().parent.parent
p=argparse.ArgumentParser();p.add_argument('--data',type=Path,default=ROOT/'data'/'court-rulings');p.add_argument('--out',type=Path,default=ROOT/'studies'/'court-rulings');a=p.parse_args();P=a.data;a.out.mkdir(parents=True,exist_ok=True)
with (P/'justice_case_positions.csv').open() as f:v=list(csv.DictReader(f))
with (P/'cases.csv').open() as f:cases=sorted(csv.DictReader(f),key=lambda x:x['decision_date'])
js=sorted({r['justice_id'] for r in v});code={'dissent':0,'nonparticipating':1,'majority':2};lookup={(r['case_id'],r['justice_id']):r for r in v};m=np.array([[code[lookup[(c['case_id'],j)]['judgment_position']] for j in js] for c in cases]);colors=['#b67831','#dddddd','#31738d']
fig,ax=plt.subplots(figsize=(13,5));fig.suptitle('Court judgments linked to federal statutes: a three-case pilot',fontsize=16,y=.97);fig.text(.5,.89,'Which justices joined the judgment, dissented, or did not participate?',ha='center',fontsize=9)
ax.imshow(m,cmap=ListedColormap(colors),norm=BoundaryNorm([-.5,.5,1.5,2.5],3),aspect='auto');ax.set_xticks(range(9),[j.split(':')[1] for j in js]);ax.set_yticks(range(3),[c['docket']+' · '+c['decision_date'] for c in cases]);
for i in range(3):
 for j in range(9):ax.text(j,i,['D','NP','M'][m[i,j]],ha='center',va='center',color='black' if m[i,j]==1 else 'white',fontsize=12)
ax.legend(handles=[Patch(color=colors[k],label=l) for k,l in enumerate(['D: dissent','NP: nonparticipating','M: joined majority judgment'])],loc='upper center',bbox_to_anchor=(.5,-.15),ncol=3,frameon=False)
fig.text(.02,.045,'22-448: CFPB funding · 12 USC 5497    |    22-976: Cargill · 26 USC 5845(b)    |    22-451: Loper Bright · 5 USC 706\nAlphabetical justice order. Official Court opinions/dockets; selected cases, not a representative sample or ideological scale. Jackson did not participate in 22-451.',fontsize=9)
fig.subplots_adjust(left=.18,right=.98,top=.79,bottom=.28);fig.savefig(a.out/'case_judgment_matrix.png',dpi=170);fig.savefig(a.out/'case_judgment_matrix.pdf',metadata={'CreationDate':None,'ModDate':None})
