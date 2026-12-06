"""Rebuild from retained public-source snapshots; no vacancy counts used."""
from pathlib import Path
import pandas as pd, numpy as np, re, json, hashlib, os
import tempfile, argparse
os.environ.setdefault('MPLCONFIGDIR',str(Path(tempfile.gettempdir())/'state-representation-mpl'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
parser=argparse.ArgumentParser(); parser.add_argument('--directory',type=Path,default=Path(__file__).resolve().parent); args=parser.parse_args(); P=args.directory
pop=pd.read_csv(P/'population.csv',encoding='latin1');pop=pop[(pop.SUMLEV==40)&(~pop.STATE.isin([11,72]))].copy()
ap=pd.read_csv(P/'apportionment.csv');ap=ap[(ap.Year==2020)&(ap.Name.isin(pop.NAME))].set_index('Name')
lines=(P/'ncsl-2025.txt').read_text().splitlines(); seats={}
for name in pop.NAME:
 line=next(l for l in lines if re.match(r'^'+re.escape(name)+r'\s+\d',l))
 # First two numbers are authorized total and Senate size; House = total-Senate.
 nums=re.findall(r'\d+',line[len(name):]);total,sen=map(int,nums[:2]);seats[name]=(total,sen)
rows=[]
for _,r in pop.sort_values('NAME').iterrows():
 total,sen=seats[r.NAME];ne=r.NAME=='Nebraska'
 rows.append(dict(state=r.NAME,state_fips=f'{r.STATE:02d}',population=int(r.POPESTIMATE2025),population_date='2025-07-01',population_vintage=2025,state_seat_source_date='2025-08-29',state_structure='unicameral' if ne else 'bicameral',state_house_seats=np.nan if ne else total-sen,state_senate_or_unicameral_seats=sen,state_total_seats=total,federal_house_seats=int(ap.loc[r.NAME,'Number of Representatives']),federal_senate_seats=2,federal_apportionment_census=2020))
d=pd.DataFrame(rows)
cols=['state_house','state_senate_or_unicameral','federal_house','federal_senate']
for c in cols:d[c+'_residents_per_seat']=d.population/d[c+'_seats']
d['federal_senator_constituent_base']=d.population
assert len(d)==50 and d.state.nunique()==50 and d.state_total_seats.sum()==7386
assert d.federal_house_seats.sum()==435 and d.federal_senate_seats.sum()==100
assert d.state_house_seats.isna().sum()==1 and d.loc[d.state=='Nebraska','state_senate_or_unicameral_seats'].iloc[0]==49
assert d.population.min()>0
sources={'population.csv':'https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/state/totals/NST-EST2025-ALLDATA.csv','ncsl-2025.pdf':'https://documents.ncsl.org/wwwncsl/Elections/Legis_Control_2025_8.29.25.pdf','apportionment.csv':'https://www2.census.gov/programs-surveys/decennial/2020/data/apportionment/apportionment.csv'}
d['population_source_url']=sources['population.csv'];d['state_seats_source_url']=sources['ncsl-2025.pdf'];d['federal_house_source_url']=sources['apportionment.csv'];d['federal_senate_source_url']='https://www.senate.gov/about/origins-foundations/senate-and-constitution/constitution.htm'
d.to_csv(P/'state_representation.csv',index=False)
# Postal labels joined by fixed standard alphabetical state order.
abbr='AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split();d['abbr']=abbr
labels=['State House / Assembly','State Senate / Nebraska unicameral','U.S. House','U.S. Senate: entire state per senator']
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False})
fig,axs=plt.subplots(4,1,figsize=(18,14));fig.suptitle('Resident representation · all 50 states',fontsize=19,y=.987)
fig.text(.5,.962,'Where are the largest resident bases? Each panel runs greatest → smallest; Senate uses the full state.',ha='center',fontsize=10)
for ax,c,label in zip(axs,cols,labels):
 s=d.dropna(subset=[c+'_residents_per_seat']).sort_values(c+'_residents_per_seat',ascending=False);v=(s.population if c=='federal_senate' else s[c+'_residents_per_seat'])/1000
 ax.bar(s.abbr,v,color=['#e0a43a' if x=='NE' else '#277da8' for x in s.abbr]);ax.set_title(label+(' (49 states; Nebraska has no House)' if c=='state_house' else ''),loc='left',fontsize=12);ax.set_ylabel(r'$P$ per senator (thousand residents)' if c=='federal_senate' else r'$P/S$ (thousand residents)');ax.tick_params(axis='x',labelsize=8);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
fig.text(.05,.015,'Population: Census July 1, 2025 estimates. State seat sizes: NCSL Aug 29, 2025. Federal House: 2020 apportionment, effective 2023.\nState/U.S. House: statewide population ÷ seats, not actual district populations; multi-member districts may differ. U.S. Senate: FULL state per senator. Not voter counts; vacancies do not reduce seats.',fontsize=9)
fig.tight_layout(rect=[.02,.055,1,.947]);fig.savefig(P/'ranked_residents_per_seat.png',dpi=170);fig.savefig(P/'ranked_residents_per_seat.pdf');plt.close(fig)
# Common ordered state rows/columns; each cell = row state's ratio / column state's ratio.
order=d.sort_values('federal_senate_residents_per_seat',ascending=False);fig,axs=plt.subplots(2,2,figsize=(20,19));fig.suptitle('Cross-state representation ratios',fontsize=20,y=.99);fig.text(.5,.969,'How many times greater is the row state’s resident-base metric than the column state’s? Senate uses the full state.',ha='center',fontsize=10)
for ax,c,label in zip(axs.flat,cols,labels):
 v=(order.population if c=='federal_senate' else order[c+'_residents_per_seat']).to_numpy();mat=v[:,None]/v[None,:];pd.DataFrame(mat,index=order.state,columns=order.state).to_csv(P/(c+'_cross_state_ratio.csv'))
 im=ax.imshow(np.log2(mat),cmap='RdBu_r',vmin=-7,vmax=7);ax.set_title(label,fontsize=12);ax.set_xticks(range(50),order.abbr,rotation=90,fontsize=6);ax.set_yticks(range(50),order.abbr,fontsize=6)
fig.subplots_adjust(top=.94,bottom=.08,left=.06,right=.9,hspace=.18,wspace=.16);cax=fig.add_axes([.92,.15,.015,.7]);cb=fig.colorbar(im,cax=cax);cb.set_label(r'$\log_2(M_i/M_j)$; 0 = equal, +1 = twice, −1 = half')
fig.text(.06,.025,'Common ordering: descending state population. Nebraska House is not applicable (blank row/column).\nPopulation July 1, 2025; NCSL seat snapshot Aug 29, 2025; federal House 2020 apportionment. M = P/seats (House/state) or full P per U.S. senator. Not actual district sizes, voter counts, or political power.',fontsize=10)
fig.savefig(P/'cross_state_matrix.png',dpi=150);fig.savefig(P/'cross_state_matrix.pdf');plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(14,6));fig.suptitle('State legislature size and resident population',fontsize=17);fig.text(.5,.925,'Do larger populations have larger legislative chambers? Selected states labeled; full data in CSV.',ha='center',fontsize=9)
for ax,c,label in zip(axs,cols[:2],labels[:2]):
 s=d.dropna(subset=[c+'_seats']);ax.scatter(s.population/1e6,s[c+'_seats'],alpha=.75)
 for _,r in s[s.abbr.isin(['CA','TX','NY','FL','NH','MN','NE','WY'])].iterrows():ax.annotate(r.abbr,(r.population/1e6,r[c+'_seats']),fontsize=7,xytext=(3,2),textcoords='offset points')
 ax.set_title(label,fontsize=11);ax.set_xlabel(r'$P$ (million residents; July 1, 2025)');ax.set_ylabel(r'$S$ (authorized seats; Aug 29, 2025)');ax.grid(alpha=.2)
fig.tight_layout(rect=[0,.03,1,.89]);fig.savefig(P/'population_vs_seats.png',dpi=170);plt.close(fig)
manifest=[dict(file=n,url=u,sha256=hashlib.sha256((P/n).read_bytes()).hexdigest(),bytes=(P/n).stat().st_size) for n,u in sources.items()];(P/'manifest.json').write_text(json.dumps(manifest,indent=2))
qa={'states':50,'state_chambers':99,'authorized_state_seats':int(d.state_total_seats.sum()),'federal_house_seats':435,'federal_senate_seats':100,'population_date':'2025-07-01','seat_snapshot_date':'2025-08-29','retrieved_date':'2026-11-13','vacancies_used':False,'ranking':'descending P/seats for House/state; full P per U.S. senator','matrix':'row / column ratio, common descending population order','extremes':{c:{'maximum':d.loc[d[c+'_residents_per_seat'].idxmax(),'state'],'minimum':d.loc[d[c+'_residents_per_seat'].idxmin(),'state']} for c in cols}}
(P/'qa.json').write_text(json.dumps(qa,indent=2));print(json.dumps(qa,indent=2))
