"""Render descriptive cluster composition; no party-driven orientation."""
import os,tempfile
os.environ.setdefault('MPLCONFIGDIR',os.path.join(tempfile.gettempdir(),'civic-matplotlib-cache'))
import csv,json,argparse
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent);a=p.parse_args()
with open(a.out/'cluster_composition.csv') as f:rows=list(csv.DictReader(f))
fig,axes=plt.subplots(1,4,figsize=(16,10),gridspec_kw={'width_ratios':[3,1.3,3,1.3]});fig.suptitle('Pre-election clusters | membership and local PC2 means',fontsize=17,y=.98);fig.text(.5,.942,'Are the local clusters party-homogeneous, and do their sizes explain extreme centroids?',ha='center',fontsize=11);fig.subplots_adjust(left=.10,right=.97,top=.87,bottom=.20,wspace=.45)
for ix,ch in enumerate(['House','Senate']):
    rr=[r for r in rows if r['chamber']==ch and int(r['congress'])>=112];y=np.arange(len(rr));left=np.zeros(len(rr));ax=axes[ix*2]
    for code,label,color in [('100','Democratic','#3973a3'),('200','Republican','#b44a4a'),('other','Other/mixed','#999999')]:
        vals=[]
        for r in rr:
            ct=json.loads(r['party_composition']);v=ct.get(code,0) if code!='other' else sum(n for k,n in ct.items() if k not in ['100','200']);vals.append(100*v/int(r['n']))
        ax.barh(y,vals,left=left,label=label,color=color);left+=vals
    ax.set_yticks(y,[f"{1788+2*int(r['congress'])} C{r['cluster']} (n={r['n']})" for r in rr],fontsize=8);ax.invert_yaxis();ax.set_xlim(0,100);ax.set_xlabel('Source party composition (%)');ax.set_title(ch+' | separate local clusters',fontsize=11)
    if ix==0:fig.legend(*ax.get_legend_handles_labels(),loc='lower center',bbox_to_anchor=(.5,.10),ncol=3,fontsize=9)
    ax=axes[ix*2+1];ax.scatter([float(r['mean_pc2_within_sd']) for r in rr],y,s=25,color='#333333');ax.axvline(0,lw=.8,color='#999999');ax.invert_yaxis();ax.set_yticks(y,[]);ax.set_title('Local centroid',fontsize=11);ax.set_xlabel(r'$\overline{\mathrm{PC}}_2/s_2$');ax.grid(axis='x',alpha=.2)
fig.text(.5,.035,'Party composition is descriptive: no party information chose PC2 signs or clusters. No common cross-Congress PC2 scale is established.\nC1/C2/C3 are independent local cluster IDs, not enduring political groups. Senate 2022 has an arbitrary sign reset.\nBallots stop September 30 before each election. Small clusters can have extreme means; n is shown for every cluster.',ha='center',fontsize=9)
fig.savefig(a.out/'cluster_party_composition.png',dpi=100);plt.close(fig)
with Image.open(a.out/'cluster_party_composition.png') as im:im.load()
