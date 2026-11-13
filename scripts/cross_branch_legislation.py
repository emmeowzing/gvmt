"""Observed legislative work by original sponsor party, not ideological scoring."""
import argparse,csv,hashlib,json,re
from pathlib import Path
from collections import defaultdict,Counter
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

def write(path,rows,fields):
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=Path('/tmp/gvmt-work/bills'));ap.add_argument('--output',type=Path,default=Path(__file__).parent);ap.add_argument('--congresses',default='108-119');a=ap.parse_args();a.output.mkdir(exist_ok=True,parents=True)
 cs=list(range(*[int(x)+i for i,x in enumerate(a.congresses.split('-'))])) if '-' in a.congresses else [int(x) for x in a.congresses.split(',')]
 allrows=[];evidence=[];coverage=[];metrics=['introduced','passed_house','passed_senate','signed','vetoed','became_law']
 for c in cs:
  p=a.source if c==119 else a.source/str(c);bills={r['bill_id']:r for r in csv.DictReader((p/'bills.csv').open()) if re.fullmatch(r'\d+-(?:HR|S|HRES|SRES|HJRES|SJRES|HCONRES|SCONRES)-\d+',r['bill_id'])};parties=defaultdict(set)
  for r in csv.DictReader((p/'relationships.csv').open()):
   if r['relation']=='sponsored': parties[r['target_id']].add(r['party_at_event'] or 'Unknown')
  party={b:next(iter(parties[b])) if len(parties[b])==1 else 'Unknown' for b in bills};sets=defaultdict(set);counts=Counter();dates=defaultdict(list);bad=0
  def add(b,metric,date,action,code,text,url):
   nonlocal bad
   if b not in bills:bad+=1;return
   try:year=int(date[:4]);session=year-(1789+2*(c-1))+1
   except (ValueError,TypeError):session=0
   if session not in (1,2): session=0
   for s in (0,session) if session else (0,):
    key=(s,party[b],metric);sets[key].add(b);counts[key]+=1
    if date:dates[key].append(date)
   evidence.append(dict(congress=c,session=session or 'Unknown',bill_id=b,original_sponsor_party=party[b],metric=metric,event_date=date,action_id=action,action_code=code,evidence_text=text,source_url=url))
  for b,r in bills.items():add(b,'introduced',r['introduced_date'],'','','Recorded introducedDate',r['source_url'])
  for r in csv.DictReader((p/'actions.csv').open()):
   t=r['text'];code=r['action_code'];found=[]
   if code=='8000' and t.startswith('Passed/agreed to in House:'):found.append('passed_house')
   if code=='17000' and t.startswith('Passed/agreed to in Senate:'):found.append('passed_senate')
   if re.match(r'^Signed by President(?:\.|$)',t):found.append('signed')
   if re.match(r'^(?:Pocket vetoed|Vetoed) by President(?:\.|$)',t,re.I):found.append('vetoed')
   if re.match(r'Became (?:Public|Private) Law',t):found.append('became_law')
   for m in found:add(r['bill_id'],m,r['event_date'],r['action_id'],code,t,r['source_url'])
  rows=[]
  for s in (0,1,2):
   for partyname in sorted(set(party.values())):
    for m in metrics:
     k=(s,partyname,m);rows.append(dict(congress=c,session='all' if s==0 else s,original_sponsor_party=partyname,metric=m,unique_measures=len(sets[k]),evidence_rows=counts[k],first_event=min(dates[k],default=''),last_event=max(dates[k],default='')))
  write(a.output/f'congress-{c}.csv',rows,list(rows[0]));allrows+=rows
  coverage.append(dict(congress=c,valid_measures=len(bills),unknown_sponsor_party=sum(v=='Unknown' for v in party.values()),excluded_event_rows=bad,input_sha256={n:hashlib.sha256((p/n).read_bytes()).hexdigest() for n in ['bills.csv','relationships.csv','actions.csv']}))
 write(a.output/'comparison.csv',allrows,list(allrows[0]));write(a.output/'event-evidence.csv',evidence,list(evidence[0]));(a.output/'coverage.json').write_text(json.dumps(coverage,indent=2))
 fig,axs=plt.subplots(3,2,figsize=(15,12),constrained_layout=True);colors={'D':'#3576b8','R':'#c34f50','I':'#8a62a5','Unknown':'#777777'}
 for ax,m in zip(axs.flat,metrics):
  for pn in sorted({r['original_sponsor_party'] for r in allrows}):
   ys=[sum(r['unique_measures'] for r in allrows if r['congress']==c and r['session']=='all' and r['original_sponsor_party']==pn and r['metric']==m) for c in cs]
   ax.plot(cs,ys,marker='o',markersize=3,label=pn,color=colors.get(pn))
  ax.set_title(m.replace('_',' ').capitalize());ax.set_xlabel(r'Congress $c$');ax.set_ylabel(r'Unique measures $N$');ax.grid(alpha=.2);ax.set_xticks(cs);ax.tick_params(axis='x',rotation=45)
 axs[0,0].legend(title='Original sponsor party');fig.suptitle('Which sponsor-party cohorts reached each recorded milestone?\nCounts, not ideology or presidential party preference; archive snapshots, 108–119',fontsize=13)
 fig.savefig(a.output/'cross-branch-outcomes.png',dpi=180);fig.savefig(a.output/'cross-branch-outcomes.svg');plt.close(fig)
if __name__=='__main__':main()
