"""Pre-election, chamber-specific exploratory PCA diagnostics. No outcome-driven orientation."""
import os,tempfile
os.environ.setdefault('MPLCONFIGDIR',os.path.join(tempfile.gettempdir(),'civic-matplotlib-cache'))
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import csv,gzip,json,argparse,hashlib
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from PIL import Image
HERE=Path(__file__).resolve().parent

def read(p):
    with open(p,newline='') as f:return list(csv.DictReader(f))
def write(p,rows):
    if not rows:return
    with open(p,'w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def run(data,out,start,end):
    vdir=data/'votes';vdir=vdir/'data' if (vdir/'data/member_terms.csv').exists() else vdir
    terms=defaultdict(dict)
    for t in read(vdir/'member_terms.csv'):
        if t['chamber'] in ['House','Senate']:terms[int(t['congress'])][t['person_id'],t['chamber']]=t
    prev={};features=[];people=[];compositions=[];audit=[]
    for c in range(start,end+1):
        # September 30 is fixed in advance and precedes November general elections.
        year=1788+2*c;cutoff=f'{year}-09-30';raw=terms[c];canon={k:'bioguide:'+t['bioguide_id'] if t['bioguide_id'] else k[0] for k,t in raw.items()};rows=defaultdict(list);parties=defaultdict(set);names={}
        path=vdir/f'votes-by-congress/congress-{c:03}.csv.gz'
        with gzip.open(path,'rt',newline='') as f:
            for r in csv.DictReader(f):
                key=(r['person_id'],r['chamber'])
                if key not in raw or not r['date'] or r['date']>cutoff:continue
                pid=canon[key];t=raw[key];names[pid]=t['name'];rows[r['chamber']].append((pid,r))
                if r['cast_code'] in ['1','6'] and t['party_code']:parties[pid,r['chamber']].add(str(int(float(t['party_code']))))
        for ch in ['House','Senate']:
            rr=rows[ch];ids=sorted({p for p,r in rr});events=sorted({r['event_id'] for p,r in rr});ip={p:i for i,p in enumerate(ids)};ep={e:i for i,e in enumerate(events)};X=np.full((len(ids),len(events)),np.nan)
            for pid,r in rr:
                if r['cast_code'] not in ['1','6']:continue
                i,j=ip[pid],ep[r['event_id']];v=1 if r['cast_code']=='1' else -1
                if np.isfinite(X[i,j]) and X[i,j]!=v:raise ValueError('Conflicting canonical ballots')
                X[i,j]=v
            n=np.isfinite(X).sum(axis=1);keep=(n>=20)&(n>=.5*len(events));pids=np.array(ids)[keep];Z=X[keep];Z=Z[:,np.any(np.isfinite(Z),axis=0)];means=np.nanmean(Z,axis=0);Z=StandardScaler().fit_transform(np.where(np.isfinite(Z),Z,means));Z=Z[:,Z.std(axis=0)>1e-9]
            if min(Z.shape)<4:raise ValueError(f'{c} {ch}: insufficient support')
            pca=PCA(n_components=3,svd_solver='full');Y=pca.fit_transform(Z);pc2=Y[:,1];eig=pca.explained_variance_;gap=min((eig[0]-eig[1])/eig[0],(eig[1]-eig[2])/eig[1]);last=prev.get(ch,{});common=[(i,last[p]) for i,p in enumerate(pids) if p in last];corr=float(np.corrcoef([pc2[i] for i,v in common],[v for i,v in common])[0,1]) if len(common)>=10 else np.nan
            anchored=np.isfinite(corr) and abs(corr)>=.2
            if anchored:sign=1 if corr>=0 else -1;orientation='previous_congress_overlap'
            else:
                ix=sorted(range(len(pids)),key=lambda i:(-abs(pc2[i]),pids[i]))[0];sign=1 if pc2[ix]>=0 else -1;orientation='arbitrary_largest_absolute_member'
            pc2=sign*pc2;prev[ch]=dict(zip(pids,pc2));labels=KMeans(n_clusters=3,random_state=42,n_init=10).fit_predict(Z)
            # Scaling by within-Congress SD is descriptive, not a common ideological scale.
            sd=float(pc2.std());party={p:next(iter(parties[p,ch])) if len(parties[p,ch])==1 else 'mixed_or_unknown' for p in pids}
            for i,p in enumerate(pids):people.append(dict(congress=c,chamber=ch,election_year=year,cutoff=cutoff,person_id=p,name=names[p],party_code=party[p],cluster=int(labels[i])+1,pc2=float(pc2[i]),pc2_within_sd=float(pc2[i]/sd),n_actual=int(n[keep][i])))
            for k in range(3):
                ix=labels==k;ct=Counter(party[p] for p in pids[ix]);compositions.append(dict(congress=c,chamber=ch,cluster=k+1,n=int(ix.sum()),mean_pc2=float(pc2[ix].mean()),mean_pc2_within_sd=float(pc2[ix].mean()/sd),party_composition=json.dumps(dict(sorted(ct.items())),sort_keys=True)))
            d=np.array([party[p]=='100' for p in pids]);r=np.array([party[p]=='200' for p in pids]);contrast=float((pc2[d].mean()-pc2[r].mean())/sd) if d.any() and r.any() else np.nan
            features.append(dict(congress=c,chamber=ch,election_year=year,cutoff=cutoff,n_members=len(pids),n_rollcalls=len(events),party_pc2_contrast_within_sd=contrast,orientation=orientation,overlap_members=len(common),absolute_overlap_correlation=abs(corr) if np.isfinite(corr) else '',nearest_relative_eigenvalue_gap=float(gap),near_degenerate=bool(gap<.10),predictive_scale_valid=False))
            audit.append(dict(congress=c,chamber=ch,input_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),latest_vote_used=max(r['date'] for p,r in rr),cutoff=cutoff,orientation_sign=sign,pc_variance_ratios=pca.explained_variance_ratio_.tolist()))
        print(c,flush=True)
    write(out/'person_coordinates.csv',people);write(out/'cluster_composition.csv',compositions);write(out/'features.csv',features);(out/'diagnostics.json').write_text(json.dumps(audit,indent=2)+'\n')
    fig,axes=plt.subplots(2,2,figsize=(12,8));fig.suptitle('Pre-election voting geometry | two-year Congress bins',fontsize=16,y=.98);fig.text(.5,.936,'How stable is the second voting dimension before we compare it with later election outcomes?',ha='center',fontsize=10);fig.subplots_adjust(top=.84,bottom=.22,hspace=.43,wspace=.28)
    for i,ch in enumerate(['House','Senate']):
        fs=[r for r in features if r['chamber']==ch];years=[r['election_year'] for r in fs];ax=axes[i,0]
        for k in [1,2,3]:
            rs=[r for r in compositions if r['chamber']==ch and r['cluster']==k];ax.scatter(years,[r['mean_pc2_within_sd'] for r in rs],label=f'Local cluster {k}',s=32)
        ax.set_title(ch+' | local cluster centroids',fontsize=11);ax.set_xlabel('Election year (September 30 cutoff)');ax.set_ylabel(r'Within-bin $\overline{\mathrm{PC}}_2/s_2$');ax.legend(fontsize=7);ax.grid(alpha=.2)
        ax=axes[i,1];ax.plot(years,[r['nearest_relative_eigenvalue_gap'] for r in fs],marker='o',label='Nearest eigenvalue gap');ax.axhline(.1,color='#b34343',ls='--',label='Instability flag threshold');ax.set_title(ch+' | axis-separation diagnostic',fontsize=11);ax.set_xlabel('Election year');ax.set_ylabel(r'Relative eigenvalue gap $g_2$');ax.legend(fontsize=7);ax.grid(alpha=.2)
    fig.text(.5,.045,'Orientation uses previous-Congress shared members, never election outcomes; first/weak anchors are explicitly arbitrary.\nPC2 is not a common ideological scale. Local cluster numbers do not identify the same group across bins.\nParty composition is descriptive, not validation. Election tests await official matched outcomes and dated control/cohort evidence.',ha='center',fontsize=8)
    fig.savefig(out/'pre_election_diagnostics.png',dpi=110);plt.close(fig)
    with Image.open(out/'pre_election_diagnostics.png') as im:im.load()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,default=HERE.parent.parent/'data');p.add_argument('--out',type=Path,default=HERE);p.add_argument('--start',type=int,default=111);p.add_argument('--end',type=int,default=118);a=p.parse_args()
    if a.end>118:p.error('Unfinished Congresses are excluded from this completed-election study')
    a.out.mkdir(parents=True,exist_ok=True);run(a.data,a.out,a.start,a.end)
