"""Career versus latest-Congress caucus-relative roll-call alignment.
Only actual Yea/Nay (cast_code 1/6); never infer ideology from this index.
Modern Voteview party codes 100/200 are period-specific reference cohorts.
"""
import argparse,csv,gzip,json,re,math,hashlib
from pathlib import Path
from collections import defaultdict,Counter

def normalize_party(value):
 try:
  number=float(value)
  return str(int(number)) if math.isfinite(number) and number.is_integer() else str(value)
 except (ValueError,TypeError):return str(value)

def read(path):
 with (gzip.open(path,'rt',newline='') if str(path).endswith('.gz') else open(path,newline='')) as f:yield from csv.DictReader(f)
def caucus_delta(ballot,ds,dn,rs,rn,minimum):
 """Leave the focal person's own reference ballot out; None for inadequate support."""
 value,party=ballot
 if party=='100':ds-=value;dn-=1
 if party=='200':rs-=value;rn-=1
 if dn<minimum or rn<minimum:return None
 return (ds/dn-rs/rn)/2

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--votes',type=Path,required=True,help='Directory of congress-NNN.csv.gz normalized Voteview partitions')
 p.add_argument('--roster',type=Path,required=True,help='Current roster CSV with bioguide_id,name,organization')
 p.add_argument('--terms',type=Path,required=True,help='Voteview member_terms.csv; exact ICPSR/Bioguide/party mapping')
 p.add_argument('--out',type=Path,default=Path('career-alignment'))
 p.add_argument('--min-caucus-votes',type=int,default=5)
 p.add_argument('--min-member-votes',type=int,default=20)
 p.add_argument('--min-separation',type=float,default=.2)
 a=p.parse_args();assert a.min_caucus_votes>=1 and a.min_member_votes>=1 and 0<a.min_separation<=1
 a.out.mkdir(parents=True,exist_ok=True)
 roster={r.get('bioguide_id') or r['person_id'].removeprefix('bioguide:'):r for r in read(a.roster) if (r.get('bioguide_id') or r.get('person_id','').startswith('bioguide:'))}
 mapping={};relevant=set();term_chambers=defaultdict(set)
 for t in read(a.terms):
  c=int(t['congress']);key=(c,t['chamber'],t['person_id']);pid='bioguide:'+t['bioguide_id'] if t['bioguide_id'] else t['person_id'];val=(pid,normalize_party(t['party_code']))
  if key in mapping and mapping[key]!=val:raise ValueError('Conflicting source term mapping '+str(key))
  mapping[key]=val;term_chambers[c].add(t['chamber'])
  if t['bioguide_id'] in roster:relevant.add(c)
 files={int(re.search(r'congress-(\d+)',f.name).group(1)):f for f in a.votes.glob('congress-*.csv*') if re.search(r'congress-(\d+)',f.name)}
 common=[c for c in files if {'House','Senate'}<=term_chambers[c]]
 if not common:raise ValueError('No common Congress with House and Senate source terms')
 latest=max(common); stats=defaultdict(lambda:dict(numerator=0.,denominator=0.,n_scored=0,n_actual=0,n_inadequate_reference=0,n_low_separation=0,first_date='',last_date=''))
 audit=[];target_ids={'bioguide:'+b for b in roster}
 for c in sorted(set(files)&relevant):
  events={};conflicts=set();unmapped=0;raw=0
  for r in read(files[c]):
   raw+=1
   if r['cast_code'] not in ['1','6']:continue
   ch=r['chamber'];key=(c,ch,r['person_id']);mapped=mapping.get(key)
   if not mapped:unmapped+=1;continue
   pid,party=mapped;event=(ch,r['event_id']);value=1 if r['cast_code']=='1' else -1
   e=events.setdefault(event,{'date':r['date'],'ballots':{}})
   if e['date']!=r['date']:raise ValueError('Event date mismatch')
   prev=e['ballots'].get(pid)
   if prev is not None and prev!=(value,party):conflicts.add((event,pid));e['ballots'][pid]=None
   elif (event,pid) not in conflicts:e['ballots'][pid]=(value,party)
  for (ch,eid),e in events.items():
   ballots={k:v for k,v in e['ballots'].items() if v is not None}
   d=[v for v,party in ballots.values() if party=='100'];r=[v for v,party in ballots.values() if party=='200'];ds,dn,rs,rn=sum(d),len(d),sum(r),len(r)
   for pid in ballots.keys()&target_ids:
    s=stats[(pid,c,ch)];s['n_actual']+=1;date=e['date'];s['first_date']=min(s['first_date'],date) if s['first_date'] else date;s['last_date']=max(s['last_date'],date)
    delta=caucus_delta(ballots[pid],ds,dn,rs,rn,a.min_caucus_votes)
    if delta is None:s['n_inadequate_reference']+=1;continue
    if abs(delta)<a.min_separation:s['n_low_separation']+=1;continue
    s['numerator']+=ballots[pid][0]*delta;s['denominator']+=abs(delta);s['n_scored']+=1
  audit.append({'congress':c,'raw_rows':raw,'events':len(events),'chambers_with_actual_votes':sorted({ch for ch,eid in events}),'conflicting_person_events_excluded':len(conflicts),'unmapped_actual_ballots_excluded':unmapped,'source':str(files[c]),'sha256':hashlib.sha256(files[c].read_bytes()).hexdigest()})
  print(f'Congress {c}: {len(events)} events',flush=True)
 observed_common=[d['congress'] for d in audit if {'House','Senate'}<=set(d['chambers_with_actual_votes'])]
 if not observed_common:raise ValueError('No partition contains observed actual votes for both chambers')
 latest=max(observed_common)
 def score(s):return s['numerator']/s['denominator'] if s['n_scored']>=a.min_member_votes and s['denominator'] else ''
 per=[]
 for (pid,c,ch),s in sorted(stats.items()):per.append(dict(person_id=pid,congress=c,chamber=ch,alignment=score(s),**s))
 results=[]
 for bid,r in roster.items():
  pid='bioguide:'+bid;allrows=[(c,ch,s) for (p,c,ch),s in stats.items() if p==pid];recent=[s for c,ch,s in allrows if c==latest]
  career={k:sum(s[k] for c,ch,s in allrows) for k in ['numerator','denominator','n_scored','n_actual','n_inadequate_reference','n_low_separation']}
  now={k:sum(s[k] for s in recent) for k in career};cs,ns=score(career),score(now)
  row=dict(person_id=pid,name=r.get('name',pid),current_chamber=r.get('organization',''),latest_common_congress=latest,career_alignment=cs,latest_alignment=ns,latest_minus_career=ns-cs if cs!='' and ns!='' else '',career_n_scored=career['n_scored'],latest_n_scored=now['n_scored'],career_n_actual=career['n_actual'],latest_n_actual=now['n_actual'],career_first_date=min((s['first_date'] for c,ch,s in allrows),default=''),career_last_date=max((s['last_date'] for c,ch,s in allrows),default=''),congresses_observed=';'.join(str(c) for c in sorted({c for c,ch,s in allrows})),chambers_observed=';'.join(sorted({ch for c,ch,s in allrows})),status='scored_both' if cs!='' and ns!='' else 'insufficient_observed_votes',career_includes_latest='true',latest_first_date=min((s['first_date'] for s in recent),default=''),latest_last_date=max((s['last_date'] for s in recent),default=''))
  results.append(row)
 def write(name,data):
  if not data:return
  with (a.out/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
 write('career_alignment.csv',results);write('alignment_by_congress_chamber.csv',per)
 metadata={'metric':'sum(actual_vote * leave_one_out_caucus_delta) / sum(abs(delta)), per event then pooled; delta=(D mean-R mean)/2','meaning':'+1 Democratic-caucus alignment; -1 Republican-caucus alignment; not ideology/extremism','minimum_caucus_actual_votes_after_self_exclusion':a.min_caucus_votes,'minimum_member_scored_votes':a.min_member_votes,'minimum_absolute_caucus_separation':a.min_separation,'latest_common_congress':latest,'career_includes_latest':True,'career_aggregation':'roll-call-weighted across observed historical chambers/congresses, not equal-year weighted','source':'https://voteview.com/','coverage_warning':'Observed roll calls only; voice votes absent; a current member without data stays missing. Latest dataset may be incomplete. Source party codes 100/200 are not a cross-century ideological scale.','roster_sha256':hashlib.sha256(a.roster.read_bytes()).hexdigest(),'terms_sha256':hashlib.sha256(a.terms.read_bytes()).hexdigest(),'partitions_processed':audit,'roster_count':len(roster),'both_scored':sum(r['status']=='scored_both' for r in results)}
 (a.out/'career_alignment_method.json').write_text(json.dumps(metadata,indent=2))
 import matplotlib;matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 plt.rcParams.update({'font.family':'serif','font.serif':['Garamond','DejaVu Serif'],'mathtext.fontset':'dejavuserif'})
 fig,axes=plt.subplots(1,2,figsize=(14,7));fig.suptitle('Current officeholders: career versus recent voting alignment',fontsize=18,y=.98);fig.text(.5,.92,f'How does each member\'s observed career compare with the {latest}th Congress?',ha='center',fontsize=12)
 for ax,ch in zip(axes,['House','Senate']):
  rr=[r for r in results if ch in r['current_chamber'] and r['status']=='scored_both'];x=[r['career_alignment'] for r in rr];y=[r['latest_alignment'] for r in rr]
  scatter=ax.scatter(x,y,s=[12+min(60,math.sqrt(r['latest_n_scored'])) for r in rr],c=y,cmap='coolwarm_r',vmin=-1,vmax=1,alpha=.65,edgecolors='none');ax.plot([-1,1],[-1,1],color='.4',ls='--',lw=1);ax.set(xlim=(-1.05,1.05),ylim=(-1.05,1.05),xlabel=r'Career alignment $A_{\mathrm{career}}$ (includes latest)',ylabel=rf'{latest}th Congress alignment $A_{{{latest}}}$',title=f'{ch}: {len(rr)} scored current members');ax.grid(alpha=.15)
 fig.subplots_adjust(top=.83,bottom=.20,wspace=.28);fig.text(.5,.09,'$-1$ Republican-caucus / $+1$ Democratic-caucus alignment. Own ballot excluded from reference.\nObserved actual Yea/Nay votes only; career comparison is descriptive, not ideological or causal.',ha='center',fontsize=10);fig.savefig(a.out/'career_alignment.png',dpi=180);plt.close(fig)
 print(json.dumps({'roster':len(roster),'both_scored':metadata['both_scored'],'output':str(a.out)}))
if __name__=='__main__':main()
