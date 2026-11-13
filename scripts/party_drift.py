"""Two distinct studies: same-party majority disagreement and longitudinal relative alignment.
Neither study labels beliefs, motives, loyalty, or ideological extremism.
"""
import argparse,csv,gzip,json,re,hashlib,math
from pathlib import Path
from collections import defaultdict

def normalize_party(value):
 try:
  number=float(value)
  return str(int(number)) if math.isfinite(number) and number.is_integer() else str(value)
 except (ValueError,TypeError):return str(value)

def read(p):
 with (gzip.open(p,'rt',newline='') if str(p).endswith('.gz') else open(p,newline='')) as f:yield from csv.DictReader(f)
def disagreement(value,party,ds,dn,rs,rn,minimum=5):
 """Self excluded; disputed=opposing non-tied D/R actual-ballot majorities."""
 if party not in ('100','200'):return None,'no_dr_baseline'
 if party=='100':ds-=value;dn-=1
 else:rs-=value;rn-=1
 if dn<minimum or rn<minimum:return None,'small_reference'
 if ds==0 or rs==0:return None,'tied_reference'
 if ds*rs>0:return None,'not_disputed'
 own=ds if party=='100' else rs
 return int(value*own<0),'scored'
def write(p,rows):
 if not rows:return
 with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--votes',type=Path,required=True);p.add_argument('--roster',type=Path,required=True);p.add_argument('--terms',type=Path,required=True);p.add_argument('--alignment',type=Path,required=True,help='career_alignment.py alignment_by_congress_chamber.csv');p.add_argument('--out',type=Path,default=Path('drift-study'));p.add_argument('--min-caucus-votes',type=int,default=5);p.add_argument('--min-member-votes',type=int,default=30);a=p.parse_args();assert a.min_caucus_votes>0 and a.min_member_votes>0;a.out.mkdir(parents=True,exist_ok=True)
 roster={r['bioguide_id']:r for r in read(a.roster) if r.get('bioguide_id')};targets={'bioguide:'+x for x in roster};mapping={};relevant=set()
 for r in read(a.terms):
  c=int(r['congress']);pid='bioguide:'+r['bioguide_id'] if r['bioguide_id'] else r['person_id'];mapping[(c,r['chamber'],r['person_id'])]=(pid,normalize_party(r['party_code']))
  if r['bioguide_id'] in roster:relevant.add(c)
 files={int(re.search(r'congress-(\d+)',x.name).group(1)):x for x in a.votes.glob('congress-*.csv*')};stats=defaultdict(lambda:dict(actual=0,scored=0,disagreed=0,no_dr_baseline=0,small_reference=0,tied_reference=0,not_disputed=0,comparison_n=0,comparison_actual_numerator=0.,comparison_reference_numerator=0.,comparison_denominator=0.,parties=set(),first_date='',last_date=''));audit=[]
 for c in sorted(set(files)&relevant):
  events={};conflicts=set()
  for r in read(files[c]):
   if r['cast_code'] not in ('1','6'):continue
   ch=r['chamber'];mapped=mapping.get((c,ch,r['person_id']))
   if not mapped:continue
   pid,party=mapped;key=(ch,r['event_id']);value=1 if r['cast_code']=='1' else -1;e=events.setdefault(key,{'date':r['date'],'ballots':{}});old=e['ballots'].get(pid)
   if old is not None and old!=(value,party):conflicts.add((key,pid));e['ballots'][pid]=None
   elif (key,pid) not in conflicts:e['ballots'][pid]=(value,party)
  for (ch,eid),e in events.items():
   b={pid:v for pid,v in e['ballots'].items() if v is not None};d=[v for v,p in b.values() if p=='100'];r=[v for v,p in b.values() if p=='200'];ds,dn,rs,rn=sum(d),len(d),sum(r),len(r)
   for pid in b.keys()&targets:
    s=stats[(pid,c,ch)];v,party=b[pid];s['actual']+=1;s['parties'].add(party);s['first_date']=min(s['first_date'],e['date']) if s['first_date'] else e['date'];s['last_date']=max(s['last_date'],e['date']);out,status=disagreement(v,party,ds,dn,rs,rn,a.min_caucus_votes);s[status]+=1
    if out is not None:s['disagreed']+=out
    # Comparable +D/-R alignment and empirical own-caucus reference, same vote subset.
    if party in ('100','200'):
     dds,ddn,rrs,rrn=ds,dn,rs,rn
     if party=='100':dds-=v;ddn-=1
     else:rrs-=v;rrn-=1
     if ddn>=a.min_caucus_votes and rrn>=a.min_caucus_votes:
      delta=(dds/ddn-rrs/rrn)/2
      if abs(delta)>=.2:
       ownmean=dds/ddn if party=='100' else rrs/rrn;s['comparison_n']+=1;s['comparison_actual_numerator']+=v*delta;s['comparison_reference_numerator']+=ownmean*delta;s['comparison_denominator']+=abs(delta)
  audit.append({'congress':c,'events':len(events),'chambers':sorted({ch for ch,eid in events}),'conflicting_person_events':len(conflicts),'sha256':hashlib.sha256(files[c].read_bytes()).hexdigest()});print(c,flush=True)
 latest=max(x['congress'] for x in audit if set(x['chambers'])=={'House','Senate'})
 period=[]
 for (pid,c,ch),s in sorted(stats.items()):period.append(dict(person_id=pid,congress=c,chamber=ch,**{k:(';'.join(sorted(v)) if k=='parties' else v) for k,v in s.items()},disagreement_rate=s['disagreed']/s['scored'] if s['scored']>=a.min_member_votes else ''))
 align=list(read(a.alignment));ranking=[];drifts=[]
 for bid,r in sorted(roster.items()):
  pid='bioguide:'+bid;ch='Senate' if 'Senate' in r['organization'] else 'House';ss=[(c,cc,s) for (p,c,cc),s in stats.items() if p==pid];ls=[s for c,cc,s in ss if c==latest and cc==ch];n=sum(s['scored'] for s in ls);k=sum(s['disagreed'] for s in ls);parties=set().union(*(s['parties'] for s in ls)) if ls else set();historical=set().union(*(s['parties'] for c,cc,s in ss)) if ss else set();non_dr=sum(s['no_dr_baseline'] for s in ls)
  status=('ranked' if r.get('party') in ('D','R') else 'no_current_dr_party_baseline') if n>=a.min_member_votes else 'no_dr_baseline' if non_dr and not n else 'insufficient_eligible_votes';ranking.append(dict(person_id=pid,name=r['name'],chamber=ch,congress=latest,rank='',disagreement_rate=k/n if status=='ranked' else '',disagreed_votes=k,eligible_disputed_votes=n,actual_votes=sum(s['actual'] for s in ls),no_dr_baseline_votes=non_dr,source_party_codes=';'.join(sorted(parties)),current_roster_party=r.get('party',''),party_code_change_observed=len(historical)>1,status=status))
  # Compare like chamber with prior-only career to avoid mixing House and Senate agendas.
  aa=[x for x in align if x['person_id']==pid and x['chamber']==ch];prior=[x for x in aa if int(x['congress'])<latest];recent=[x for x in aa if int(x['congress'])==latest]
  def pool(rr):
   n=sum(int(x['n_scored']) for x in rr);den=sum(float(x['denominator']) for x in rr);num=sum(float(x['numerator']) for x in rr);return (num/den if n>=a.min_member_votes and den else '',n)
  before,bn=pool(prior);after,an=pool(recent);change=after-before if before!='' and after!='' else '';drifts.append(dict(person_id=pid,name=r['name'],chamber=ch,latest_congress=latest,rank='',prior_career_alignment=before,latest_alignment=after,signed_change=change,absolute_change=abs(change) if change!='' else '',prior_n_scored=bn,latest_n_scored=an,prior_congresses=';'.join(sorted({x['congress'] for x in prior},key=int)),historical_party_codes=';'.join(sorted(historical)),party_code_change_observed=len(historical)>1,current_roster_party=r.get('party',''),status=('ranked_relative_change' if r.get('party') in ('D','R') else 'no_current_dr_party_baseline') if change!='' else 'insufficient_prior_or_latest_evidence'))
 for data,value,status in [(ranking,'disagreement_rate','ranked'),(drifts,'absolute_change','ranked_relative_change')]:
  for ch in ['House','Senate']:
   group=sorted([x for x in data if x['chamber']==ch and x['status']==status],key=lambda x:(-x[value],x['person_id']));last=None;rank=0
   for index,x in enumerate(group,1):
    if x[value]!=last:rank=index
    x['rank']=rank;last=x[value]
 comparison=[]
 for (pid,c,ch),s in sorted(stats.items()):
  valid=s['comparison_n']>=a.min_member_votes and s['comparison_denominator']>0
  comparison.append(dict(person_id=pid,name=roster[pid.removeprefix('bioguide:')]['name'],congress=c,chamber=ch,actual_alignment=s['comparison_actual_numerator']/s['comparison_denominator'] if valid else '',empirical_own_caucus_reference=s['comparison_reference_numerator']/s['comparison_denominator'] if valid else '',n_comparable=s['comparison_n'],source_party_codes=';'.join(sorted(s['parties'])),status='comparable' if valid else 'insufficient_or_no_dr_baseline'))
 write(a.out/'historical_actual_vs_party_reference.csv',comparison)
 write(a.out/'party_majority_disagreement.csv',ranking);write(a.out/'party_disagreement_by_congress.csv',period);write(a.out/'longitudinal_relative_alignment.csv',drifts)
 meta={'latest_common_congress':latest,'min_caucus_actual_ballots_after_self_exclusion':a.min_caucus_votes,'min_member_eligible_votes':a.min_member_votes,'disputed_definition':'opposing non-tied Democratic and Republican majorities after excluding focal ballot','party_baseline':'source party at event; only codes100/200; independents/other codes not silently assigned to a caucus','disagreement_ranking':'descending fraction of disagreement with own contemporaneous party majority on eligible disputed votes, separately by chamber','longitudinal_ranking':'absolute change, latest common Congress versus prior-only observed career in same current chamber; contemporaneous alignment is agenda/caucus-relative, not ideology','switch_note':'party-code changes flagged, not called disloyalty or assumed ideological movement; current party is never projected backwards','history_comparison':'For each person/Congress/chamber compare actual alignment to leave-one-out own-party mean on exactly the same eligible votes: sum(v*delta)/sum(abs(delta)) versus sum(own_party_mean*delta)/sum(abs(delta)); abs(delta)>=0.2, minimum sample required. Non-D/R periods unavailable.','source':'https://voteview.com/','source_hashes':{str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in [a.roster,a.terms,a.alignment]},'partitions':audit,'roster':len(roster),'disagreement_ranked':sum(x['status']=='ranked' for x in ranking),'longitudinal_ranked':sum(x['status']=='ranked_relative_change' for x in drifts)};(a.out/'method.json').write_text(json.dumps(meta,indent=2))
 import matplotlib;matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 plt.rcParams.update({'font.family':'serif','font.serif':['Garamond','DejaVu Serif'],'mathtext.fontset':'dejavuserif'})
 for data,metric,title,question,fn,xlabel in [(ranking,'disagreement_rate','Disagreement with contemporaneous party majorities',f'Who most often votes against their own party majority on disputed {latest}th-Congress roll calls?','party_disagreement.png',r'Disagreement share $k/n$ on eligible disputed votes'),(drifts,'absolute_change','Change in relative voting alignment',f'Whose {latest}th-Congress alignment differs most from their prior observed career in the same chamber?','longitudinal_drift.png',r'Absolute alignment change $|A_{\mathrm{latest}}-A_{\mathrm{prior}}|$ ($0$–$2$)')]:
  fig,axes=plt.subplots(1,2,figsize=(17,9));fig.suptitle(title,fontsize=20,y=.98);fig.text(.5,.93,question,ha='center',fontsize=11)
  for ax,ch in zip(axes,['House','Senate']):
   group=sorted([x for x in data if x['chamber']==ch and x[metric]!='' and x['rank']!=''],key=lambda x:(-x[metric],x['person_id']))[:12][::-1];ax.barh(range(len(group)),[x[metric] for x in group],color='#597b95');ax.set_yticks(range(len(group)),[x['name']+(' *' if x['party_code_change_observed'] else '') for x in group],fontsize=9);ax.set(title=ch+' | top 12 by defined measure',xlabel=xlabel);ax.grid(axis='x',alpha=.15)
   for i,x in enumerate(group):
    count=x.get('eligible_disputed_votes',x.get('latest_n_scored'));ax.annotate(r' $n='+str(count)+'$',(x[metric],i),xytext=(3,0),textcoords='offset points',va='center',fontsize=8)
   ax.margins(x=.23)
  fig.subplots_adjust(left=.15,right=.94,wspace=.65,top=.85,bottom=.19);fig.text(.5,.08,'* Multiple source party codes observed across career; not automatically ideological drift.\n$n$ = eligible latest votes. Minimum 30 per scored period by default. Rankings describe recorded votes, not motives or loyalty.',ha='center',fontsize=10);fig.savefig(a.out/fn,dpi=180);plt.close(fig)
 selected=[]
 for ch in ['House','Senate']:selected+=sorted([x for x in drifts if x['chamber']==ch and x['absolute_change']!='' and x['rank']!=''],key=lambda x:(-x['absolute_change'],x['person_id']))[:3]
 fig,axes=plt.subplots(2,3,figsize=(18,10),squeeze=False);fig.suptitle('Actual voting versus empirical party-side reference',fontsize=20,y=.98);fig.text(.5,.93,'How has each member aligned compared with their contemporaneous party peers over observed history?',ha='center',fontsize=12)
 for ax,person in zip(axes.flat,selected):
  rr=[x for x in comparison if x['person_id']==person['person_id'] and x['chamber']==person['chamber'] ];xx=[x['congress'] for x in rr]
  ax.plot(xx,[x['actual_alignment'] if x['actual_alignment']!='' else float('nan') for x in rr],marker='o',lw=1.8,label=r'Actual voting $A_t$');ax.plot(xx,[x['empirical_own_caucus_reference'] if x['empirical_own_caucus_reference']!='' else float('nan') for x in rr],marker='.',ls='--',lw=1.5,label=r'Empirical own-party peers $P_t$');ax.set(ylim=(-1.05,1.05),title=person['name']+' | '+person['chamber'],xlabel='Congress',ylabel=r'Alignment: Republican ($-1$) / Democratic ($+1$)');ax.axhline(0,color='.7',lw=.7);ax.grid(alpha=.15);ax.legend(fontsize=8)
 fig.subplots_adjust(top=.84,bottom=.18,hspace=.55,wspace=.28);fig.text(.5,.07,'Examples: three largest measured prior-career/latest differences per chamber, not a representative sample.\nBoth lines use the same eligible actual votes; own ballot excluded from reference. A reference is descriptive, not an obligation.\nNon-D/R or insufficient-sample periods are unavailable. Party switches can move the reference; this is not proof of ideological change.',ha='center',fontsize=10);fig.savefig(a.out/'actual_vs_party_history.png',dpi=180);plt.close(fig)
 print(json.dumps({k:meta[k] for k in ['roster','disagreement_ranked','longitudinal_ranked']}))
if __name__=='__main__':main()
