"""Exact joins and full-session Oregon roll-call/workflow study."""
import argparse,csv,gzip,io,json,hashlib,re
from pathlib import Path
from collections import Counter,defaultdict
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
STAGES=['Introduced/read','Committee','Floor passage','Executive','Law/filed','Other/unknown']
def stage(t):
 s=t.lower()
 if 'chapter' in s or 'filed with secretary' in s:return 'Law/filed'
 if 'governor' in s:return 'Executive'
 if 'passed' in s or 'adopted' in s:return 'Floor passage'
 if any(x in s for x in ['committee','referred','recommendation','work session','public hearing']):return 'Committee'
 if 'reading' in s or 'introduced' in s:return 'Introduced/read'
 return 'Other/unknown'
ROOT=Path(__file__).resolve().parent.parent
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--snapshot',type=Path,default=ROOT/'data'/'states'/'or'/'2025R1');ap.add_argument('--out',type=Path,default=ROOT/'studies'/'states'/'or'/'2025R1');a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 src=json.loads((a.snapshot/'sources.json').read_text());session=src['session']
 def read(n):
  assert hashlib.sha256((a.snapshot/(n+'.csv.gz')).read_bytes()).hexdigest()==src['tables'][n]['sha256'],n+' normalized hash mismatch'
  with gzip.open(a.snapshot/(n+'.csv.gz'),'rt') as f:return list(csv.DictReader(f))
 def write(n,cols,rows):
  p=a.out/n
  with p.open('wb') as raw:
   with gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0) as z:
    with io.TextIOWrapper(z,encoding='utf8',newline='') as f:w=csv.writer(f);w.writerow(cols);w.writerows(rows)
 votes=read('MeasureVotes');actions=read('MeasureHistoryActions');measures=read('Measures');members=read('Legislators');sponsors=read('MeasureSponsors');src=json.loads((a.snapshot/'sources.json').read_text())
 for n,rs in [('MeasureVotes',votes),('MeasureHistoryActions',actions),('Measures',measures),('Legislators',members),('MeasureSponsors',sponsors)]:assert len(rs)==src['tables'][n]['source_count']
 member={r['LegislatorCode']:r for r in members};act={r['MeasureHistoryId']:r for r in actions};assert len(act)==len(actions)
 mid=lambda r:'or:'+r['SessionKey']+':'+r['MeasurePrefix']+r['MeasureNumber']
 bill={mid(r):r for r in measures};assert len(bill)==len(measures)
 groups=defaultdict(list);unknown=Counter();edges=[];join_fail=[]
 def actor(code):return 'or:'+session+(':legislator:' if code in member else ':unresolved-legislator:')+code
 for r in actions:
  assert mid(r) in bill;edges.append((mid(r),'or:'+session+':action:'+r['MeasureHistoryId'],'has_recorded_action',r['ActionDate'],r['ActionText']))
 for r in votes:
  ar=act.get(r['MeasureHistoryId']);assert ar is not None and mid(ar)==mid(r),(r['MeasureVoteId'],'action join failure')
  groups[r['MeasureHistoryId']].append(r)
  if r['VoteName'] not in member:unknown[r['VoteName']]+=1
  pid=actor(r['VoteName']);edges.append((pid,'or:'+session+':action:'+r['MeasureHistoryId'],'recorded_vote:'+r['Vote'],r['ActionDate'],r['MeasureVoteId']))
 for r in sponsors:
  assert mid(r) in bill
  code=r['LegislatoreCode'] or r['CommitteeCode']
  if code:edges.append(((actor(code) if r['LegislatoreCode'] else 'or:'+session+':committee:'+code),mid(r),'sponsorship:'+r['SponsorType']+':'+r['SponsorLevel'],'',r['MeasureSponsorId']))
 write('directed_edges.csv.gz',['source_id','target_id','relation','event_date','source_record'],edges)
 roll=[]
 for aid,rs in groups.items():
  counts=Counter(r['Vote'] for r in rs);den=counts['Aye']+counts['Nay'];roll.append((aid,mid(rs[0]),rs[0]['Chamber'],rs[0]['ActionDate'],counts['Aye'],counts['Nay'],len(rs)-den,counts['Aye']/den if den else '',len(rs)))
 write('rollcalls.csv.gz',['action_id','measure_id','chamber','date','aye','nay','other','aye_share_cast','records'],roll)
 stages={s:set() for s in STAGES};trans=Counter();days=defaultdict(lambda:defaultdict(set))
 for r in actions:
  st=stage(r['ActionText']);stages[st].add(mid(r));days[mid(r)][r['ActionDate']].add(st)
 for ds in days.values():
  prev=None
  for dt,sts in sorted(ds.items()):
   if prev is not None and len(prev)==len(sts)==1:trans[next(iter(prev)),next(iter(sts))]+=1
   prev=sts
 with (a.out/'workflow_stage_counts.csv').open('w',newline='') as f:w=csv.writer(f);w.writerow(['stage','distinct_measures']);w.writerows([(s,len(stages[s])) for s in STAGES])
 plt.rcParams.update({'svg.hashsalt':'gvmt-oregon-v1','font.family':'serif','font.serif':['EB Garamond','DejaVu Serif'],'mathtext.fontset':'stix'})
 fig,axs=plt.subplots(1,3,figsize=(19,7),gridspec_kw={'width_ratios':[1.1,1,1.1]});fig.suptitle('Oregon legislative workflow · '+session,fontsize=22,y=.98);fig.text(.5,.925,r'Where do all measures advance, and how much recorded floor support accompanies each vote?',ha='center',fontsize=12)
 ax=axs[0]
 for c,col,label in [('H','#356b9b','House'),('S','#ad6b2a','Senate')]:
  pts=[r for r in roll if r[2]==c and r[7]!=''];ax.scatter([np.datetime64(r[3][:10]) for r in pts],[r[7] for r in pts],s=8,alpha=.3,label=f'{label} ({len(pts):,} calls)',c=col,rasterized=True)
 ax.set_title('Every recorded roll call',fontsize=12);ax.set_ylabel(r'$n_{aye}/(n_{aye}+n_{nay})$');ax.set_ylim(-.04,1.04);ax.set_xticks(ax.get_xticks()[::max(1,len(ax.get_xticks())//5)]);ax.tick_params(axis='x',rotation=40);ax.legend(fontsize=9)
 axs[1].barh(STAGES,[len(stages[s]) for s in STAGES],color='#658ca2');axs[1].invert_yaxis();axs[1].set_title('Measures by primary action category',fontsize=12);axs[1].set_xlabel('Distinct measures; stages overlap')
 for i,s in enumerate(STAGES):axs[1].text(len(stages[s])+15,i,str(len(stages[s])),va='center',fontsize=9)
 mat=np.array([[trans[x,y] for y in STAGES] for x in STAGES]);axs[2].imshow(np.log1p(mat),cmap='Blues');axs[2].set_xticks(range(len(STAGES)),STAGES,rotation=50,ha='right');axs[2].set_yticks(range(len(STAGES)),STAGES);axs[2].set_title('Unambiguous adjacent-time stage flow',fontsize=12);axs[2].set_xlabel('To stage');axs[2].set_ylabel('From stage')
 for i in range(len(STAGES)):
  for j in range(len(STAGES)):
   if mat[i,j]:axs[2].text(j,i,str(mat[i,j]),ha='center',va='center',fontsize=8,color='white' if mat[i,j]>mat.max()/8 else 'black')
 fig.text(.5,.025,'Full official session tables, not a sample. Other votes are not treated as Nay; no political-ideology score inferred.\nWorkflow stages are conservative text categories; unknowns retained. Projected stage loops are not chronological event cycles.\nJudiciary and executive rosters are separate coverage layers: no equivalent roll-call or party-affiliation comparison is supported.',ha='center',fontsize=10)
 fig.subplots_adjust(left=.055,right=.98,top=.83,bottom=.28,wspace=.65);fig.savefig(a.out/'oregon-workflow.png',dpi=180,bbox_inches='tight');fig.savefig(a.out/'oregon-workflow.svg',bbox_inches='tight',metadata={'Date':None});plt.close(fig)
 validation={'session':src['session'],'measures':len(measures),'workflow_actions':len(actions),'individual_votes':len(votes),'roll_calls':len(groups),'legislator_rows':len(members),'sponsorship_rows':len(sponsors),'directed_edges':len(edges),'normalized_source_hashes_verified':True,'all_vote_action_measure_joins_valid':True,'unknown_vote_names':dict(unknown),'exact_vote_name_join_rows':len(votes)-sum(unknown.values()),'vote_options':dict(Counter(r['Vote'] for r in votes)),'scope':'All source-count-verified '+session+' rows, not all Oregon history. No name-fuzzy matching. Unknown vote-name IDs remain source-scoped.'}
 (a.out/'validation.json').write_text(json.dumps(validation,indent=2)+'\n');print(json.dumps(validation,indent=2))
if __name__=='__main__':main()
