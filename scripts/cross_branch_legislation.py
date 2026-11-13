"""Observed legislative work by original sponsor party, not ideological scoring."""
import argparse,csv,gzip,hashlib,json,re
from pathlib import Path
from collections import defaultdict,Counter
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

def write(path,rows,fields):
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
def input_path(root,name):
 p=root/f'{name}.csv.gz'
 return p if p.is_file() else root/f'{name}.csv'
def read(path):
 opener=gzip.open if path.suffix=='.gz' else open
 with opener(path,'rt',encoding='utf-8',newline='') as f:
  yield from csv.DictReader(f)
def hash_file(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--congresses',default='108-119');ap.add_argument('--snapshot-date',help='Source snapshot date shown on the figure');ap.add_argument('--summary-only',action='store_true',help='Omit the large row-level event export');a=ap.parse_args();a.output.mkdir(exist_ok=True,parents=True)
 cs=list(range(*[int(x)+i for i,x in enumerate(a.congresses.split('-'))])) if '-' in a.congresses else [int(x) for x in a.congresses.split(',')]
 allrows=[];evidence=[];coverage=[];metrics=['introduced','passed_house','passed_senate','signed','vetoed','became_law']
 for c in cs:
  p=a.source/str(c)
  if c==119 and not input_path(p,'bills').is_file():p=a.source
  inputs={name:input_path(p,name) for name in ('bills','relationships','actions')}
  bills={r['bill_id']:r for r in read(inputs['bills']) if re.fullmatch(r'\d+-(?:HR|S|HRES|SRES|HJRES|SJRES|HCONRES|SCONRES)-\d+',r['bill_id'])};parties=defaultdict(set)
  for r in read(inputs['relationships']):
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
   if not a.summary_only:evidence.append(dict(congress=c,session=session or 'Unknown',bill_id=b,original_sponsor_party=party[b],metric=metric,event_date=date,action_id=action,action_code=code,evidence_text=text,source_url=url))
  for b,r in bills.items():add(b,'introduced',r['introduced_date'],'','','Recorded introducedDate',r['source_url'])
  for r in read(inputs['actions']):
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
  if not a.summary_only:write(a.output/f'congress-{c}.csv',rows,list(rows[0]))
  allrows+=rows
  coverage.append(dict(congress=c,valid_measures=len(bills),unknown_sponsor_party=sum(v=='Unknown' for v in party.values()),excluded_event_rows=bad,input_sha256={path.name:hash_file(path) for path in inputs.values()}))
 write(a.output/'comparison.csv',allrows,list(allrows[0]))
 if evidence:write(a.output/'event-evidence.csv',evidence,list(evidence[0]))
 (a.output/'coverage.json').write_text(json.dumps(coverage,indent=2)+'\n')
 matplotlib.rcParams['svg.hashsalt']='gvmt-cross-branch-v1'
 fig,axs=plt.subplots(3,2,figsize=(15,12),constrained_layout=True);colors={'D':'#3576b8','R':'#c34f50','I':'#8a62a5','Unknown':'#777777'}
 for ax,m in zip(axs.flat,metrics):
  for pn in sorted({r['original_sponsor_party'] for r in allrows}):
   ys=[sum(r['unique_measures'] for r in allrows if r['congress']==c and r['session']=='all' and r['original_sponsor_party']==pn and r['metric']==m) for c in cs]
   ax.plot(cs,ys,marker='o',markersize=3,label=pn,color=colors.get(pn))
  ax.set_title(m.replace('_',' ').capitalize());ax.set_xlabel(r'Congress $c$');ax.set_ylabel(r'Unique measures $N$');ax.grid(alpha=.2);ax.set_xticks(cs);ax.tick_params(axis='x',rotation=45)
 axs[0,0].legend(title='Original sponsor party');fig.suptitle('Legislative milestones by sponsor party',fontsize=18,y=.99)
 fig.text(.5,.958,'Which sponsor-party cohorts reached each recorded milestone?',ha='center',fontsize=11)
 note='Recorded actions only. Sponsor affiliation is not an ideology score.'
 if a.snapshot_date:note+=f' Snapshot: {a.snapshot_date}; the latest Congress may be incomplete.'
 fig.text(.5,.012,note,ha='center',fontsize=9)
 fig.get_layout_engine().set(rect=(0,.026,1,.91))
 if not a.summary_only:fig.savefig(a.output/'cross-branch-outcomes.png',dpi=180)
 fig.savefig(a.output/'cross-branch-outcomes.svg',metadata={'Date':None});plt.close(fig)
if __name__=='__main__':main()
