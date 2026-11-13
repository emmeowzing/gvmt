"""Deterministic sponsorship affiliation balance, not ideological polarity."""
import argparse,csv,gzip,io,json,hashlib,re,datetime
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
VALID=re.compile(r'\d+-(?:HR|S|HRES|SRES|HJRES|SJRES|HCONRES|SCONRES)-\d+')
def compressed(path,fields):
 raw=path.open('wb');z=gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0);f=io.TextIOWrapper(z,encoding='utf-8',newline='');w=csv.DictWriter(f,fields);w.writeheader();return raw,f,w
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=Path('/tmp/gvmt-work/bills'));ap.add_argument('--output',type=Path,default=Path(__file__).parent);ap.add_argument('--start',type=int,default=108);ap.add_argument('--end',type=int,default=119);ap.add_argument('--as-of',default=None);a=ap.parse_args()
 if a.as_of:datetime.date.fromisoformat(a.as_of)
 a.output.mkdir(parents=True,exist_ok=True);summary=[];coverage=[]
 fields='congress,bill_id,introduced_date,as_of,cohort,democratic,republican,independent_or_other,unknown_party,total_people,major_party_people,sponsorship_balance,bipartisan_support,source_url'.split(',')
 ledgerfields='congress,bill_id,person_id,relation,sponsorship_date,withdrawn_date,is_original,recorded_party,included_as_of,exclusion_reason,source_url'.split(',')
 raw,f,ledger=compressed(a.output/'support-ledger.csv.gz',ledgerfields)
 for c in range(a.start,a.end+1):
  p=a.source if c==119 else a.source/str(c);bills={r['bill_id']:r for r in csv.DictReader((p/'bills.csv').open()) if VALID.fullmatch(r['bill_id'])};groups=defaultdict(lambda:defaultdict(set));issues=Counter();n=0
  for r in csv.DictReader((p/'relationships.csv').open()):
   if r['target_id'] not in bills:issues['invalid_or_missing_bill']+=1;continue
   b=r['target_id'];date=r['event_date'];withdrawn=r['withdrawn_date'];included=True;reason=''
   if a.as_of:
    try:datetime.date.fromisoformat(date)
    except ValueError:included=False;reason='unknown_or_invalid_sponsorship_date'
    if included and date>a.as_of:included=False;reason='sponsorship_after_as_of'
    if withdrawn:
     try:datetime.date.fromisoformat(withdrawn)
     except ValueError:included=False;reason='unknown_or_invalid_withdrawal_date'
     else:
      if withdrawn<=a.as_of:included=False;reason='withdrawn_by_as_of'
   elif withdrawn:included=False;reason='withdrawn_in_snapshot'
   try: datetime.date.fromisoformat(date); eligible_by_date=(not a.as_of or date<=a.as_of)
   except ValueError: eligible_by_date=not a.as_of
   party=r['party_at_event'] or 'Unknown';person=r['source_id'];original=r['relation']=='sponsored' or r['is_original'].lower()=='true'
   for cohort,eligible in [('ever_recorded',eligible_by_date),('active',included),('active_original',included and original)]:
    if eligible:groups[(b,cohort)][person].add(party)
   ledger.writerow(dict(congress=c,bill_id=b,person_id=person,relation=r['relation'],sponsorship_date=date,withdrawn_date=withdrawn,is_original=r['is_original'],recorded_party=party,included_as_of=included,exclusion_reason=reason,source_url=r['source_url']));n+=1
   if reason:issues[reason]+=1
  rows=[]
  for b,rec in sorted(bills.items()):
   if a.as_of and (not rec['introduced_date'] or rec['introduced_date']>a.as_of):continue
   for cohort in ['active','active_original','ever_recorded']:
    parties=Counter(next(iter(s)) if len(s)==1 else 'Unknown' for s in groups[(b,cohort)].values());d=parties['D'];r=parties['R'];total=sum(parties.values());major=d+r
    row=dict(congress=c,bill_id=b,introduced_date=rec['introduced_date'],as_of=a.as_of or 'source_snapshot',cohort=cohort,democratic=d,republican=r,independent_or_other=total-d-r-parties['Unknown'],unknown_party=parties['Unknown'],total_people=total,major_party_people=major,sponsorship_balance=(d-r)/major if major else '',bipartisan_support=2*min(d,r)/major if major else '',source_url=rec['source_url']);rows.append(row)
  with (a.output/f'congress-{c}.csv').open('w',newline='') as out:w=csv.DictWriter(out,fields);w.writeheader();w.writerows(rows)
  csvpath=a.output/f'congress-{c}.csv';csvpath.with_suffix('.csv.gz').write_bytes(gzip.compress(csvpath.read_bytes(),mtime=0))
  active=[r for r in rows if r['cohort']=='active'];scored=[r for r in active if r['major_party_people']];summary.append(dict(congress=c,measures=len(active),scored=len(scored),unscored=len(active)-len(scored),bipartisan_measures=sum(r['democratic']>0 and r['republican']>0 for r in active),single_major_party_person=sum(r['major_party_people']==1 for r in active),median_balance=float(np.median([r['sponsorship_balance'] for r in scored])) if scored else None));coverage.append(dict(congress=c,ledger_rows=n,exclusions=dict(issues),input_sha256={name:hashlib.sha256((p/name).read_bytes()).hexdigest() for name in ['bills.csv','relationships.csv']}))
 f.close();raw.close();(a.output/'coverage.json').write_text(json.dumps(coverage,indent=2));(a.output/'summary.json').write_text(json.dumps(summary,indent=2))
 fig,axs=plt.subplots(2,1,figsize=(13,8));cs=[r['congress'] for r in summary]
 for c in cs:
  rows=list(csv.DictReader((a.output/f'congress-{c}.csv').open()));xs=[float(r['sponsorship_balance']) for r in rows if r['cohort']=='active' and r['sponsorship_balance']!=''];hist,edges=np.histogram(xs,bins=np.linspace(-1,1,22));axs[0].scatter((edges[:-1]+edges[1:])/2,[c]*len(hist),s=hist/max(hist)*220,color='#3576a8',alpha=.85)
 axs[0].set_xlabel(r'Recorded sponsorship balance $B=(n_D-n_R)/(n_D+n_R)$');axs[0].set_ylabel(r'Congress $c$');axs[0].set_yticks(cs);axs[0].set_title('Active sponsor + cosponsor distribution; bubble area relative within each Congress',fontsize=10)
 axs[1].plot(cs,[r['bipartisan_measures']/r['measures'] if r['measures'] else 0 for r in summary],marker='o',label='At least one recorded D and R')
 axs[1].plot(cs,[r['single_major_party_person']/r['measures'] if r['measures'] else 0 for r in summary],marker='s',label='Only one recorded D/R person')
 axs[1].set_xlabel(r'Congress $c$');axs[1].set_ylabel(r'Fraction of measures $f$');axs[1].set_xticks(cs);axs[1].set_ylim(0,1);axs[1].legend();axs[1].grid(alpha=.2)
 fig.subplots_adjust(top=.86,bottom=.09,hspace=.35,left=.08,right=.98)
 fig.suptitle('Bill sponsorship affiliation, not ideological polarity',fontsize=16,y=.985);fig.text(.5,.95,'Which measures attract recorded support from both major parties?',ha='center',fontsize=10)
 fig.savefig(a.output/'sponsorship-balance.png',dpi=170);fig.savefig(a.output/'sponsorship-balance.svg');plt.close(fig)
if __name__=='__main__':main()
