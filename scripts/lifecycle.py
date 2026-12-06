"""Sourced bill-action lifecycle study. Dates order events, not political inference."""
import argparse,csv,gzip,json,re,hashlib
from collections import Counter,defaultdict
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
STAGES=['Introduced','Committee/referral','Floor/calendar','House passage','Senate passage','Chamber return','Presented','Signed','Veto','Override passed','Override failed','Law','Other/unknown']
def stage(r):
 t=r['text'].lower();c=r['action_code'];typ=r['type']
 # Code values aren't globally one-to-one; E30000 is both signature and veto.
 if 'became public law' in t or 'became private law' in t or typ=='BecameLaw':return 'Law'
 if ('over veto' in t or 'objections of the president' in t) and ('failed' in t):return 'Override failed'
 if 'over veto' in t and ('passed' in t or 'passage' in t):return 'Override passed'
 if 'vetoed by president' in t or c=='31000':return 'Veto'
 if 'signed by president' in t:return 'Signed'
 if 'presented to president' in t or c=='28000':return 'Presented'
 if 'returned to' in t or re.search(r'(house|senate) (agreed|disagreed) to.*amendment',t) or 'insist' in t and 'amendment' in t:return 'Chamber return'
 if c=='8000' or re.match(r'passed (the )?house\b',t):return 'House passage'
 if c=='17000' or re.match(r'passed (the )?senate\b',t):return 'Senate passage'
 if t.startswith(('introduced in','submitted in')) or c in ['1000','10000','Intro-H','1025','10025']:return 'Introduced'
 if typ in ['Committee','Discharge'] or 'referred to' in t:return 'Committee/referral'
 if typ in ['Floor','Calendars'] or 'veto message' in t:return 'Floor/calendar'
 return 'Other/unknown'
def read(path):
 with (gzip.open(path,'rt',encoding='utf-8',newline='') if path.suffix=='.gz' else path.open(encoding='utf-8',newline='')) as f:return list(csv.DictReader(f))
def write(path,cols,rows):
 with path.open('w',newline='',encoding='utf-8') as f:w=csv.writer(f);w.writerow(cols);w.writerows(rows)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--actions',type=Path,nargs='+',required=True);ap.add_argument('--congress',type=int,nargs='*');ap.add_argument('--measure-type',nargs='*',help='Examples HR S HJRES SJRES; default includes all measure types');ap.add_argument('--start-date');ap.add_argument('--end-date',default='2026-11-13');ap.add_argument('--output',type=Path,default=Path(__file__).parent/'output');a=ap.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 events={};excluded=Counter()
 for path in a.actions:
  for r in read(path):
   if not re.fullmatch(r'\d+-(?:HR|S|HRES|SRES|HJRES|SJRES|HCONRES|SCONRES)-\d+',r['bill_id']):excluded['invalid_measure_id']+=1;continue
   c=int(r['bill_id'].split('-')[0]);d=r['event_date']
   if a.congress and c not in a.congress:continue
   if a.measure_type and r['bill_id'].split('-')[1] not in a.measure_type:continue
   if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',d):excluded['unknown_date']+=1;continue
   if a.start_date and d<a.start_date or a.end_date and d>a.end_date:excluded['outside_date_filter']+=1;continue
   # Deduplicate repeated file ingestion by source event identity, not by presumed equivalence.
   events[(r['source_url'],r['action_id'])]=r
 bybill=defaultdict(list);annual=defaultdict(lambda:defaultdict(set));classified=[];codes=Counter()
 for r in events.values():
  c=int(r['bill_id'].split('-')[0]);y=int(r['event_date'][:4]);session=y-(1789+2*(c-1))+1;s=stage(r)
  bucket=f'{c} / {y} / S{session}' if session in [1,2] else f'{c} / {y} / unknown session'
  annual[bucket][s].add(r['bill_id']);bybill[r['bill_id']].append(r);codes[(r['action_code'],r['type'],s)]+=1
  classified.append([r['action_id'],r['bill_id'],r['event_date'],c,session if session in [1,2] else '',s,r['action_code'],r['type'],r['text'],r['source_url']])
 transitions=Counter();provenance=[];uncertain=0;dag_edges=0
 for bid,rs in bybill.items():
  days=defaultdict(list)
  for r in rs:days[r['event_date']].append(r)
  prev=None
  for day,dr in sorted(days.items()):
   stages={stage(r) for r in dr}
   if prev:
    pd,pr=prev;dag_edges+=len(pr)*len(dr)
    # Only uniquely classified adjacent dates provide unambiguous aggregate transitions.
    ps={stage(r) for r in pr}
    if len(stages)==len(ps)==1:
     x,y=next(iter(ps)),next(iter(stages));transitions[(x,y)]+=1
     provenance.append([bid,pd,day,x,y,'|'.join(sorted(r['action_id'] for r in pr)),'|'.join(sorted(r['action_id'] for r in dr)),dr[0]['source_url']])
    else:uncertain+=1
   prev=(day,dr)
  uncertain+=sum(len(dr)>1 and len({stage(r) for r in dr})>1 for dr in days.values())
 cols=['action_id','bill_id','event_date','congress','annual_session','stage','action_code','action_type','text','source_url']
 write(a.output/'classified_actions.csv',cols,sorted(classified))
 write(a.output/'transitions.csv',['bill_id','from_date','to_date','from_stage','to_stage','from_actions','to_actions','source_url'],provenance)
 write(a.output/'annual_stage_counts.csv',['congress_year_session','stage','distinct_bills'],[(b,s,len(annual[b][s])) for b in sorted(annual) for s in STAGES])
 write(a.output/'code_mapping_observed.csv',['code','type','stage','observations'],[(*k,v) for k,v in sorted(codes.items())])
 buckets=sorted(annual);counts=np.array([[len(annual[b][s]) for s in STAGES] for b in buckets]);matrix=np.array([[transitions[(x,y)] for y in STAGES] for x in STAGES])
 plt.rcParams.update({'font.family':'serif','font.serif':['EB Garamond','Garamond','DejaVu Serif'],'font.size':10})
 fig,(ax,bx)=plt.subplots(1,2,figsize=(19,max(9,len(buckets)*.42+3)),gridspec_kw={'width_ratios':[1.05,1.2]})
 fig.suptitle('Bill lifecycle across Congresses',fontsize=22,y=.99)
 fig.text(.5,.965,'Where do measures advance, return, or stop in the observed action record?',ha='center',va='top',fontsize=13)
 im=ax.imshow(np.log1p(counts),aspect='auto',cmap='Blues');ax.set(xticks=range(len(STAGES)),xticklabels=STAGES,yticks=range(len(buckets)),yticklabels=buckets,title='Distinct bills reaching each stage, by Congress / year / session');ax.tick_params(axis='x',rotation=65)
 for i in range(len(buckets)):
  for j in range(len(STAGES)):
   if counts[i,j]:ax.text(j,i,f'{counts[i,j]:,}',ha='center',va='center',fontsize=8,color='white' if np.log1p(counts[i,j])>im.norm.vmax*.6 else 'black')
 im2=bx.imshow(np.log1p(matrix),cmap='Oranges');bx.set(xticks=range(len(STAGES)),xticklabels=STAGES,yticks=range(len(STAGES)),yticklabels=STAGES,title='Unambiguous transitions between adjacent observed dates',xlabel='To stage',ylabel='From stage');bx.tick_params(axis='x',rotation=65)
 for i in range(len(STAGES)):
  for j in range(len(STAGES)):
   if matrix[i,j]:bx.text(j,i,str(matrix[i,j]),ha='center',va='center',fontsize=8,color='white' if np.log1p(matrix[i,j])>im2.norm.vmax*.65 else 'black')
 fig.text(.5,.025,'Colors use $\\log(1+n)$; cell labels show raw counts. Same-day ordering and multi-stage date boundaries are excluded from transitions.\nAction-event DAGs advance strictly in time; repeated stage labels can form projected loops without implying a causal cycle. No action ≠ rejection.',ha='center',fontsize=11)
 fig.subplots_adjust(left=.06,right=.98,top=.91,bottom=.14,wspace=.45);fig.savefig(a.output/'bill-lifecycle.png',dpi=180,bbox_inches='tight');plt.close(fig)
 reach={x:{y for y in STAGES if transitions[(x,y)]>0} for x in STAGES}
 for k in STAGES:
  for i in STAGES:
   if k in reach[i]:reach[i].update(reach[k])
 projected_cycle_stages=[x for x in STAGES if x in reach[x]]
 summary={'projected_cycle_stages':projected_cycle_stages,'chronological_dag_cycles':0,'inputs':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in a.actions],'congresses':sorted({int(r['bill_id'].split('-')[0]) for r in events.values()}),'date_filter':[a.start_date,a.end_date],'measure_types':a.measure_type or 'all supplied types including resolutions','actions':len(events),'bills':len(bybill),'annual_bins':buckets,'unambiguous_date_transitions':sum(transitions.values()),'ambiguous_date_boundaries_and_mixed_days':uncertain,'implicit_strict_date_dag_edges':dag_edges,'excluded':dict(excluded),'coverage':'Only supplied action files; not all decades unless all source decades supplied.','ordering':'No within-day causality inferred. Original action IDs preserve snapshot ordinal; numerical ordinal is not a stable historical ID.','return_semantics':'Explicit returned-to or inter-chamber amendment response text. Not every referral is a return.','veto_semantics':'Veto, override passed and override failed are separate from discussion of a veto message.','classification':'Codes plus narrowly matched action text; generic E30000 requires text. Other/unknown preserved.'}
 for f in sorted(a.output.glob('*.csv')):
  if f.stat().st_size<100000:continue
  with f.with_suffix('.csv.gz').open('wb') as stream:
   with gzip.GzipFile(fileobj=stream,mode='wb',filename='',mtime=0,compresslevel=9) as z:z.write(f.read_bytes())
 (a.output/'manifest.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
