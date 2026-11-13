"""Descriptive official-outcome join; deliberately no fitted election forecast."""
import argparse,csv,json
from pathlib import Path
from collections import defaultdict
import os,tempfile
os.environ.setdefault('MPLCONFIGDIR',os.path.join(tempfile.gettempdir(),'civic-matplotlib-cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
p=argparse.ArgumentParser();p.add_argument('--sources',type=Path,required=True);p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent);a=p.parse_args()
def read(path):
    with open(path,newline='') as f:return list(csv.DictReader(f))
features=read(a.out/'features.csv');outcomes=read(a.sources/'elections.csv');groups=defaultdict(list)
for r in outcomes:
    if r['chamber'] in ['House','Senate'] and r['election_type'] in ['regular','regular_initial_results']:groups[int(r['election_date'][:4]),r['chamber']].append(r)
controls=read(a.sources/'controls.csv');presidencies={int(r['election_year']):r for r in read(a.sources/'presidency.csv')}
joined=[];gaps=[]
for f in features:
    year=int(f['election_year']);ch=f['chamber']
    if year<2012:continue
    rs=groups.get((year,ch),[])
    if not rs:gaps.append({'election_year':year,'chamber':ch,'reason':'No matched verified regular-election outcome'});continue
    denominators={int(r['regular_seats_contested']) for r in rs};dates={r['election_date'] for r in rs}
    if len(denominators)!=1 or len(dates)!=1:raise ValueError('Inconsistent election denominator/date')
    denom=denominators.pop();date=dates.pop()
    if f['cutoff']>=date:raise ValueError('Cutoff must precede election')
    known=sum(int(r['seats_won']) for r in rs)
    if known>denom:raise ValueError('Outcomes exceed regular seats')
    d=sum(int(r['seats_won']) for r in rs if r['party_code']=='100');r=sum(int(r['seats_won']) for r in rs if r['party_code']=='200')
    active=[r for r in controls if r['chamber']==ch and r['start_date']<=f['cutoff']<r['end_date']]
    if len(active)>1:raise ValueError('Overlapping control intervals')
    if not active:gaps.append({'election_year':year,'chamber':ch,'reason':'No verified control interval covering cutoff'})
    ctrl=active[0] if active else {};pres=presidencies.get(year,{})
    joined.append(dict(control_at_cutoff=ctrl.get('control_party','unknown'),control_source=ctrl.get('source_url',''),presidential_winner_party=pres.get('winner_party','not_applicable_or_unverified'),presidential_source=pres.get('source_url',''),outcome_type=rs[0]['election_type'],congress=f['congress'],chamber=ch,election_year=year,cutoff=f['cutoff'],election_date=date,presidential_cycle=rs[0]['presidential_cycle'],senate_class=rs[0].get('senate_class',''),democratic_wins=d,republican_wins=r,regular_seats=denom,unresolved_regular_seats=denom-known,democratic_regular_seat_share=d/denom,pc2_party_contrast=float(f['party_pc2_contrast_within_sd']),absolute_pc2_party_contrast=abs(float(f['party_pc2_contrast_within_sd'])),orientation=f['orientation'],source_urls=';'.join(sorted({r['source_url'] for r in rs}))))
if joined:
    with open(a.out/'outcome_join.csv','w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(joined[0]));w.writeheader();w.writerows(joined)
fig,axes=plt.subplots(1,2,figsize=(12,6));fig.suptitle('Pre-election geometry and subsequent regular-seat outcomes',fontsize=15,y=.98);fig.text(.5,.92,'Does any descriptive association survive the different chamber denominators and election cycles?',ha='center',fontsize=10);fig.subplots_adjust(left=.08,right=.97,top=.80,bottom=.25,wspace=.30)
for ax,ch in zip(axes,['House','Senate']):
    rr=[r for r in joined if r['chamber']==ch]
    for pres,marker,label in [('True','o','Presidential-cycle'),('False','s','Midterm')]:
        sub=[r for r in rr if str(r['presidential_cycle'])==pres];ax.scatter([r['absolute_pc2_party_contrast'] for r in sub],[r['democratic_regular_seat_share'] for r in sub],marker=marker,s=50,label=label)
        for r in sub:ax.annotate(str(r['election_year'])+('*' if r['unresolved_regular_seats'] else ''),(r['absolute_pc2_party_contrast'],r['democratic_regular_seat_share']),xytext=(4,4),textcoords='offset points',fontsize=8)
    ax.set_title(ch+' | '+str(len(rr))+' matched elections',fontsize=11);ax.set_xlabel(r'Within-bin $|\overline{\mathrm{PC}}_{2,D}-\overline{\mathrm{PC}}_{2,R}|/s_2$');ax.set_ylabel(r'Democratic regular-seat wins / seats contested');ax.set_ylim(0,1);ax.grid(alpha=.2);ax.legend(fontsize=8)
fig.text(.5,.065,'Descriptive only: no fitted trend, causal inference, prediction claim, or signed cross-era political scale.\nHouse: initial results /435 (unresolved seats flagged). Senate: contested regular class only, no specials/control.\nAbsolute contrast avoids arbitrary sign reversals but changes the question. Missing outcomes are not zeros; * = one unresolved House seat (2018/2020).',ha='center',fontsize=8)
fig.savefig(a.out/'outcomes_descriptive.png',dpi=110);plt.close(fig)
with Image.open(a.out/'outcomes_descriptive.png') as im:im.load()
(a.out/'comparison_status.json').write_text(json.dumps({'matched_rows':len(joined),'gaps':gaps,'predictive_test':'not_executed','reason':'Too few independent cycles for credible historical prediction; control/cohort confounding and real-time vintage limitations remain. A four-cycle initial rolling window would leave two Senate tests (2012–2022), three House tests (2012–2024), fewer per presidential stratum.','signed_cross_cycle_inference':False},indent=2)+'\n')
print('Matched',len(joined),'gaps',len(gaps))
