"""Deterministic, evidence-layered Matplotlib views. Local inputs only; no requests.
Full graph preserves every sourced node/edge in its inputs. Plots do not assert completeness.
"""
from pathlib import Path
import csv,json,os,math,gzip,argparse
from collections import defaultdict,Counter,deque
os.environ.setdefault('MPLCONFIGDIR','/tmp/gvmt-work/studies/mpl-cache')
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
BASE=Path('/tmp/gvmt-work');OUT=BASE/'studies';PILOT=Path('/tmp/us-civic-pilot');CONGRESS=None;CURRENT=None;SESSION=None
plt.rcParams.update({'font.family':'serif','font.serif':['EB Garamond','Garamond','DejaVu Serif'],'font.size':11,'savefig.facecolor':'white'})
CM=plt.get_cmap('RdBu');NM=Normalize(-1,1)
def read(p):
    p=Path(p)
    if not p.exists():return []
    with p.open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))
def title(fig,heading,question):
    fig.suptitle(heading,fontsize=22,y=.986)
    fig.text(.5,.945,question,ha='center',va='top',fontsize=13)
def save(fig,name,foot):
    fig.text(.5,.014,foot,ha='center',fontsize=10)
    fig.savefig(OUT/(name+'.png'),dpi=190,bbox_inches='tight');plt.close(fig)
def spiral(ids,center,radius):
    n=max(1,len(ids));return {p:(center[0]+radius*math.sqrt((i+.5)/n)*math.cos(i*2.399963),center[1]+radius*math.sqrt((i+.5)/n)*math.sin(i*2.399963)) for i,p in enumerate(sorted(ids))}
def write(name,rows,fields):
    with (OUT/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def graph_metrics(nodes,edges):
    adj=defaultdict(set);indeg={n:0 for n in nodes};parent={n:n for n in nodes}
    def find(n):
        while parent[n]!=n:parent[n]=parent[parent[n]];n=parent[n]
        return n
    for u,v in edges:
        if v not in adj[u]:adj[u].add(v);indeg[v]+=1
        a,b=find(u),find(v)
        if a!=b:parent[a]=b
    q=deque(n for n,d in indeg.items() if not d);processed=0
    while q:
        u=q.popleft();processed+=1
        for v in adj[u]:
            indeg[v]-=1
            if not indeg[v]:q.append(v)
    depth=width=0
    for root in list(adj):
        seen={root};q=deque([(root,0)]);counts=Counter()
        while q:
            u,d=q.popleft();counts[d]+=1;depth=max(depth,d)
            for v in adj.get(u,()):
                if v not in seen:seen.add(v);q.append((v,d+1))
        width=max(width,max(counts.values()))
    comp=Counter(find(n) for n in nodes)
    return dict(nodes=len(nodes),unique_directed_edges=sum(len(x) for x in adj.values()),weak_components=len(comp),largest_weak_component=max(comp.values(),default=0),directed_cycle_exists=processed<len(nodes),maximum_directed_shortest_path=depth,maximum_directed_BFS_level_width=width,note='Typed source-action graph. Directions mainly person-to-bill/committee, so cycles and depth reflect this schema, not absence of political feedback loops. Isolated roster nodes included.')

def vote_studies():
    terms=read(BASE/'votes/data/member_terms.csv')
    latest=CONGRESS or max(int(t['congress']) for t in terms if t['chamber'] in ['House','Senate'])
    raw_members={(t['person_id'],t['chamber']):t for t in terms if int(t['congress'])==latest and t['chamber'] in ['House','Senate']}
    canonical={key:('bioguide:'+t['bioguide_id'] if t.get('bioguide_id') else t['person_id']) for key,t in raw_members.items()}
    members={(canonical[key],key[1]):t for key,t in raw_members.items()}
    paths=list((BASE/'votes/data').glob(f'votes-{latest}.csv*'))+list((BASE/'votes/data/votes-by-congress').glob(f'*{latest}*.csv*'))
    vote_path=next((p for p in paths if 'votes' in p.name),BASE/'votes/data/votes.csv.gz')
    selected_events={r['event_id'] for r in read(BASE/'votes/data/rollcalls.csv') if int(r['congress'])==latest and (SESSION is None or r['session']==str(SESSION))}
    by_ch=defaultdict(list)
    opener=gzip.open if str(vote_path).endswith('.gz') else open
    with opener(vote_path,'rt',newline='') as f:
        for r in csv.DictReader(f):
            if int(r['congress'])==latest and r['chamber'] in ['House','Senate'] and r['event_id'] in selected_events:
                key=(r['person_id'],r['chamber']);r['party_at_event']=raw_members.get(key,{}).get('party_code','');r['person_id']=canonical.get(key,r['person_id']);by_ch[r['chamber']].append(r)
    align={};study=[];coverage=[];manifest={}
    fig,axes=plt.subplots(2,2,figsize=(17,13));title(fig,f'{latest}th Congress | roll-call patterns'+(' | current roster only' if CURRENT is not None else ' | all recorded members'),'Which voting patterns cluster together, and how much evidence supports each alignment score?')
    for ci,ch in enumerate(['House','Senate']):
        rows=by_ch[ch];ids=sorted({r['person_id'] for r in rows});events=sorted({r['event_id'] for r in rows});ip={p:i for i,p in enumerate(ids)};ep={e:i for i,e in enumerate(events)}
        X=np.full((len(ids),len(events)),np.nan);P=np.full(X.shape,'',dtype='U8');dates={}
        for r in rows:
            if r['cast_code']=='0':continue
            v=1 if r['cast_code']=='1' else -1 if r['cast_code']=='6' else np.nan
            X[ip[r['person_id']],ep[r['event_id']]]=v;P[ip[r['person_id']],ep[r['event_id']]]=r['party_at_event'];dates[r['event_id']]=r['date']
        party=np.array([members.get((p,ch),{}).get('party_code','') for p in ids])
        with np.errstate(invalid='ignore',divide='ignore'):
            d=np.nanmean(np.where(P=='100',X,np.nan),axis=0);rr=np.nanmean(np.where(P=='200',X,np.nan),axis=0)
        delta=(d-rr)/2;valid=np.isfinite(delta)&(np.abs(delta)>=.2)
        score=[];ns=[]
        for i,p in enumerate(ids):
            mask=valid&np.isfinite(X[i]);n=int(mask.sum());s=float(np.sum(X[i,mask]*delta[mask])/np.abs(delta[mask]).sum()) if n else np.nan
            score.append(s);ns.append(n);align[p]=s
            study.append(dict(person_id=p,name=members.get((p,ch),{}).get('name',p),chamber=ch,congress=latest,alignment=s if n else '',n_scored=n,n_actual_yea_nay=int(np.isfinite(X[i]).sum()),available_rollcalls=len(events)))
        score=np.array(score);ns=np.array(ns);show=np.array([CURRENT is None or members.get((p,ch),{}).get('bioguide_id') in CURRENT for p in ids]);ax=axes[ci,1];ax.scatter(score[show],ns[show],c=score[show],cmap=CM,norm=NM,s=25,alpha=.6);ax.set(xlabel=r'Caucus alignment $A$: Republican $-1$ to Democratic $+1$',ylabel=r'Disputed Yea/Nay ballots, $n$',title=ch+' | alignment and evidence count');ax.grid(alpha=.15);ax.set_xlim(-1.05,1.05)
        observed=np.sum(np.isfinite(X),axis=1);keep=show&(observed>=20)&(observed>=.5*len(events));ax=axes[ci,0]
        Z=X[keep];ks=[p for p,k in zip(ids,keep) if k]
        if len(ks)>=4:
            columns=np.any(np.isfinite(Z),axis=0);Z=Z[:,columns];mean=np.nanmean(Z,axis=0);Z=np.where(np.isfinite(Z),Z,mean);Z=StandardScaler().fit_transform(Z);Z=Z[:,np.std(Z,axis=0)>1e-9]
            if Z.shape[1]>=2:
                k=min(3,len(np.unique(Z,axis=0)));km=KMeans(n_clusters=k,random_state=42,n_init=20).fit(Z);pca=PCA(n_components=2,svd_solver='full');Y=pca.fit_transform(Z)
                for c in range(k):
                    mask=km.labels_==c;ax.scatter(Y[mask,0],Y[mask,1],s=22,alpha=.65,label=f'Cluster {c+1}: {mask.sum()}')
                ax.set(xlabel=f'$PC_1$: {pca.explained_variance_ratio_[0]:.1%} variance',ylabel=f'$PC_2$: {pca.explained_variance_ratio_[1]:.1%} variance',title=ch+' | standardized-vote K-means');ax.legend(fontsize=9);ax.grid(alpha=.15)
                write(f'{ch.lower()}_clusters.csv',[{'person_id':p,'cluster':int(c)+1,'pc1':float(y[0]),'pc2':float(y[1])} for p,c,y in zip(ks,km.labels_,Y)],['person_id','cluster','pc1','pc2'])
        else:ax.text(.5,.5,'Insufficient data for clustering',ha='center',transform=ax.transAxes)
        manifest[ch]={'people':len(ids),'events':len(events),'date_min':min(dates.values()),'date_max':max(dates.values()),'displayed_current_members':int(show.sum()),'cluster_included':len(ks),'cluster_excluded':int(show.sum())-len(ks),'outside_display_cohort':len(ids)-int(show.sum()),'disputed_events':int(valid.sum())}
        coverage.append((ch,len(events),len(ids),len(ks)))
    fig.tight_layout(rect=(0,.08,1,.92));save(fig,'rollcall_patterns','Actual Yea/Nay only. Polarity is caucus-relative, not ideology. Missing ballots are not No.\nK-means: ≥20 observed votes and ≥50% coverage, mean imputation, standardized columns, k=3, seed=42; PCA for display only. Chambers fitted separately.')
    write('alignment.csv',study,['person_id','name','chamber','congress','alignment','n_scored','n_actual_yea_nay','available_rollcalls']);(OUT/'vote_study_coverage.json').write_text(json.dumps(manifest,indent=2)+'\n')
    # Historical terms, not inferred continuous tenure or seniority.
    hist=Counter((int(t['congress']),t['chamber']) for t in terms if t['chamber'] in ['House','Senate'])
    fig,ax=plt.subplots(figsize=(16,7));title(fig,'Historical membership coverage','How far back do the available member-term records extend?')
    for ch,color in [('House','#236b8e'),('Senate','#b66c31')]:
        xs=sorted(c for c,cc in hist if cc==ch);ax.plot(xs,[hist[c,ch] for c in xs],label=ch,color=color)
    ax.set(xlabel='Congress',ylabel='Member-term rows (includes mid-term replacements)');ax.legend();ax.grid(alpha=.15);fig.tight_layout(rect=(0,.08,1,.88));save(fig,'historical_coverage','Source: Voteview bulk member terms. This counts recorded terms, not vote availability or career depth. Older party systems are not mapped to today’s poles.')
    return align,members,manifest

def direction_study(align):
    people={r['person_id']:r for r in read(PILOT/'people.csv')};bills={r['bill_id']:r for r in read(PILOT/'bills.csv')};rels=read(PILOT/'relationships.csv')
    groups=[]
    for b in sorted(bills):groups.append((b,[r for r in rels if r['target_id']==b]))
    staff=[r for r in rels if r['relation']=='works_in_office'][:3]
    if staff:groups.append((staff[0]['target_id'],staff))
    fig,axes=plt.subplots(len(groups),1,figsize=(16,10),squeeze=False);title(fig,'Relationship direction | selected evidence examples','What does an arrow actually mean, and how is that different from voting polarity?')
    for ax,(center,rs) in zip(axes.flat,groups):
        ax.set(xlim=(-1.3,1.3),ylim=(-.5,.65));ax.axis('off')
        name=bills.get(center,{}).get('title') or people.get(center,{}).get('name',center)
        ax.scatter([0],[0],s=400,c=['#d1ad45' if center in bills else '#777777'],marker='s' if center in bills else 'o');ax.text(0,.18,name,ha='center',fontweight='bold')
        for i,r in enumerate(rs):
            side=-1 if i%2==0 else 1;y=.25-.5*(i//2)/max(1,(len(rs)+1)//2-1);pid=r['source_id'];sc=align.get(pid,np.nan)
            ax.scatter([side],[y],s=180,c=[CM(NM(sc)) if np.isfinite(sc) else '#999999']);ax.text(side,y+.09,people.get(pid,{}).get('name',pid),ha='center',fontsize=10)
            ax.annotate('',xy=(0,0),xytext=(side,y),arrowprops={'arrowstyle':'-|>','color':'#666666','lw':1.5,'shrinkA':12,'shrinkB':16})
            ax.text(side*.5,y*.5+.04,r['relation'].replace('_',' '),ha='center',fontsize=8,bbox={'facecolor':'white','edgecolor':'none'})
    fig.tight_layout(rect=(0,.08,1,.9));save(fig,'relationship_semantics','Selected sourced examples, not the full network. Arrows record actions; red/blue node fill records legislative voting alignment where matched; gray = unscored/unmatched.\nStaff are not assigned beliefs from their employer. Shared bill participation is not automatically a personal endorsement.')

def graph_studies(align,members,current_only=False):
    bill_congress=CONGRESS or 119
    bdir=BASE/'bills'/str(bill_congress)
    if not bdir.exists():
        if bill_congress!=119:raise ValueError(f'No collected bill snapshot for Congress {bill_congress}')
        bdir=BASE/'bills'
    people={p['person_id']:p for p in read(bdir/'people.csv')}
    bills={b['bill_id']:b for b in read(bdir/'bills.csv')};rels=read(bdir/'relationships.csv')
    if current_only:
        people={p:r for p,r in people.items() if p.removeprefix('bioguide:') in CURRENT}
        for (pid,ch),r in members.items():
            if r.get('bioguide_id') in CURRENT:people.setdefault('bioguide:'+r['bioguide_id'],{'person_id':'bioguide:'+r['bioguide_id'],'name':r['name'],'role':ch+' member'})
    pilot=read(PILOT/'people.csv');pidmap={}
    for (pid,ch),p in members.items():
        if p.get('bioguide_id'):pidmap['bioguide:'+p['bioguide_id']]=pid
    score={p:align.get(pidmap.get(p,p),np.nan) for p in people}
    for p in pilot:
        if p['person_id'] not in people and (not current_only or p.get('role') in ['President','Governor'] or p['person_id'].startswith('staff-') or 'justice' in p.get('role','').lower()):people[p['person_id']]=p
    staffrels=[r for r in read(PILOT/'relationships.csv') if r['relation']=='works_in_office']
    for r in staffrels:
        if r['target_id']=='senate-lis:S362':r['target_id']='bioguide:K000384'
    rels+=staffrels
    # All state roster nodes are kept. Committee edges retain their separate official organizational endpoints.
    states=read(BASE/'states/data/state_people.csv');stateedges=read(BASE/'states/data/state_relationships.csv');orgs=read(BASE/'states/data/state_organizations.csv')
    if current_only:states=[p for p in states if p['source_category']!='retired']
    state_by=defaultdict(list)
    for p in states:state_by[p['state']].append(p['person_id'])
    for p in orgs:state_by[p['state']].append(p['organization_id'])
    pos={};pos.update(spiral(bills,(-.6,0),1.7));federal=[p for p in people if p.startswith('bioguide:')];pos.update(spiral(federal,(-3.4,0),1.2))
    staff=[p['person_id'] for p in pilot if p['person_id'].startswith('staff-')];pos.update(spiral(staff,(-4.9,-2.2),.45))
    justices=[p['person_id'] for p in pilot if 'justice' in p.get('role','').lower()];pos.update(spiral(justices,(-4.9,2.2),.45))
    executive=[p['person_id'] for p in pilot if p.get('role')=='President'];pos.update(spiral(executive,(1.4,0),.12))
    governors=[p['person_id'] for p in pilot if p.get('role')=='Governor'];pos.update(spiral(governors,(1.4,-2.6),.55))
    for i,(st,ids) in enumerate(sorted(state_by.items())):
        theta=2*np.pi*i/max(1,len(state_by));center=(4.8+2.3*np.cos(theta),2.3*np.sin(theta));pos.update(spiral(ids,center,.22))
    # Retain roster-only nodes omitted from classification in a separately labeled group.
    remaining=[p for p in people if p not in pos];pos.update(spiral(remaining,(-2.1,-2.9),.6))
    edges=[(r['source_id'],r['target_id']) for r in rels+stateedges if r['source_id'] in pos and r['target_id'] in pos]
    gm=graph_metrics(pos,edges);(OUT/('current_graph_metrics.json' if current_only else 'all_source_graph_metrics.json')).write_text(json.dumps(gm,indent=2)+'\n')
    fig,ax=plt.subplots(figsize=(23,13));title(fig,'Public-office evidence graph | '+('current-roster view' if current_only else 'all available source nodes'),'Where do recorded sponsorship and office links exist, and where is this still only a roster?')
    ax.add_collection(LineCollection([[pos[s],pos[t]] for s,t in edges],colors='#455f76',linewidths=.12,alpha=.05,rasterized=True,zorder=0))
    for category,ids,col,size in [('Bills',list(bills),'#c29b33',2),('Federal people',federal,None,10),(('State current-directory + committees' if current_only else 'State records incl. retired + committees'),[p for v in state_by.values() for p in v],'#537d62',3),('Staff',staff,'#888888',12),('Justices',justices,'#775597',35),('President',executive,'#888888',70),('Governors',governors,'#888888',12),('Other roster',remaining,'#888888',8)]:
        ids=[p for p in ids if p in pos]
        if not ids:continue
        xy=np.array([pos[p] for p in ids]);colors=[CM(NM(score[p])) if np.isfinite(score.get(p,np.nan)) else '#999999' for p in ids] if col is None else col
        ax.scatter(xy[:,0],xy[:,1],c=colors,s=size,label=f'{category} ({len(ids):,})',linewidths=0,rasterized=True,zorder=2)
    for i,(st,ids) in enumerate(sorted(state_by.items())):
        theta=2*np.pi*i/max(1,len(state_by));ax.text(4.8+2.65*np.cos(theta),2.65*np.sin(theta),st,fontsize=8,ha='center')
    for x,y,label in [(-3.4,1.5,'Congressional people'),(-.6,2,f'{bill_congress}th Congress bills'),(-4.9,2.8,'Supreme Court'),(-4.9,-2.8,'Published staff'),(1.4,.45,'President'),(1.4,-3.3,'Governors'),(4.8,0,'State rosters /\ncommittee links')]:ax.text(x,y,label,ha='center',fontsize=12,fontweight='bold')
    ax.legend(loc='lower center',bbox_to_anchor=(.5,-.05),ncol=4,fontsize=10,markerscale=2);ax.set_aspect('equal');ax.axis('off');fig.tight_layout(rect=(0,.13,1,.9));cax=fig.add_axes([.31,.07,.38,.012]);cb=fig.colorbar(ScalarMappable(norm=NM,cmap=CM),cax=cax,orientation='horizontal');cb.set_label('Federal roll-call alignment: −1 Republican caucus • +1 Democratic caucus; gray unknown',fontsize=9);save(fig,'current_evidence_graph' if current_only else 'all_source_evidence_graph',f'{len(pos):,} plotted nodes; {len(edges):,} sourced relationship rows. {'Current-directory state records (not independent live verification).' if current_only else 'Retired state records included.'} Cross-source IDs not fully resolved; layout is not evidence.\nLines summarize direction at this scale; directed source/target and evidence remain in CSV. Unlinked roles mean missing relationship coverage, not no connections.')
    # State scope matrix, distinguish size from relationship completeness.
    fig,ax=plt.subplots(figsize=(17,9));title(fig,'State roster and committee coverage','Which jurisdictions have people recorded, and which have sourced committee links?')
    sts=sorted(state_by);pc=Counter(p['state'] for p in states);ec=Counter(r['state'] for r in stateedges);x=np.arange(len(sts))
    ax.bar(x-.2,[pc[s] for s in sts],.4,label='People',color='#537d62');ax.bar(x+.2,[ec[s] for s in sts],.4,label='Committee relationship rows',color='#b88d44');ax.set_xticks(x,sts,rotation=90);ax.set_ylabel('Count');ax.legend();ax.grid(axis='y',alpha=.15);fig.tight_layout(rect=(0,.08,1,.9));save(fig,'state_current_coverage' if current_only else 'state_coverage','Source: pinned Open States current + retired records. Committee links are organizational memberships, not endorsements; counts are not a current-office census.')
    # Sponsorship pairs retained only as derived co-participation, not personal endorsement.
    billgroups=defaultdict(list);party={}
    for r in rels:
        if r['relation'] in ['sponsored','cosponsored','sponsor','cosponsor'] and (not current_only or r['source_id'] in people):
            billgroups[r['target_id']].append(r['source_id']);party[(r['target_id'],r['source_id'])]=r.get('party_at_event','')
    shared=Counter();bridges=Counter();totals=Counter()
    for b,ids in billgroups.items():
        ids=sorted(set(ids))
        for i,p in enumerate(ids):
            totals[p]+=1
            for q in ids[i+1:]:
                shared[p,q]+=1
                if party.get((b,p)) in ['D','R'] and party.get((b,q)) in ['D','R'] and party[b,p]!=party[b,q]:bridges[p]+=1;bridges[q]+=1
    top=sorted(totals,key=lambda p:(-bridges[p],-totals[p],p))[:25]
    fig,ax=plt.subplots(figsize=(14,12));title(fig,'Cross-party legislative participation','Who shares the most sponsor/cosponsor bill memberships across party lines in this snapshot?')
    labels=[people.get(p,{}).get('name',p) for p in top];ax.barh(np.arange(len(top)),[bridges[p] for p in top],color='#4f7a94');ax.set_yticks(np.arange(len(top)),labels);ax.invert_yaxis();ax.set_xlabel('Cross-party member–bill pair occurrences (not unique contacts)');ax.grid(axis='x',alpha=.15);fig.tight_layout(rect=(0,.07,1,.9));save(fig,'current_cross_party_bridges' if current_only else 'cross_party_bridges',f'Top 25 in the available {bill_congress}th Congress bill snapshot. Shared participation is not proof of coordination, friendship or endorsement.\nLarge cosponsor lists contribute many pairs; counts are exposure measures, not causal influence.')
    write('current_sponsorship_bridge_metrics.csv' if current_only else 'sponsorship_bridge_metrics.csv',[{'person_id':p,'name':people.get(p,{}).get('name',p),'bill_memberships':totals[p],'cross_party_pair_occurrences':bridges[p]} for p in sorted(totals)],['person_id','name','bill_memberships','cross_party_pair_occurrences'])
    return {'all_plotted_nodes':len(pos),'all_plotted_edge_rows':len(edges),'sponsorship_pair_types':len(shared),'state_people':len(states),'state_edges':len(stateedges),'bill_nodes':len(bills),'source_relationship_rows':len(rels)}
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--base',default='/tmp/gvmt-work');parser.add_argument('--pilot',default='/tmp/us-civic-pilot');parser.add_argument('--out');parser.add_argument('--congress',type=int);parser.add_argument('--session',type=int,choices=[1,2]);parser.add_argument('--current-roster');args=parser.parse_args()
    BASE=Path(args.base);OUT=Path(args.out) if args.out else BASE/'studies';PILOT=Path(args.pilot);CONGRESS=args.congress;SESSION=args.session
    if args.current_roster:
        CURRENT={r.get('bioguide_id') or r.get('person_id','').removeprefix('bioguide:') for r in read(args.current_roster)}
        if not CURRENT:raise ValueError('Current roster missing or empty')
    OUT.mkdir(exist_ok=True,parents=True);a,m,v=vote_studies();direction_study(a);g=graph_studies(a,m);
    if CURRENT is not None:g['current_view']=graph_studies(a,m,current_only=True)
    (OUT/'study_manifest.json').write_text(json.dumps({'votes':v,'graph':g,'session':SESSION,'congress':CONGRESS or 119,'notes':'Bill views retain whole-Congress sponsorship history; --session filters roll calls only. All study titles include an analytical question. No political beliefs inferred for nonvoters. No network requests or publication.'},indent=2)+'\n')
