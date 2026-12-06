"""Public FJC professional-service graph; no judge-party or ideology inference."""
import csv,json,hashlib,re,math
from pathlib import Path
from collections import Counter,defaultdict
SOURCE='https://www.fjc.gov/sites/default/files/history/federal-judicial-service.csv'
ASOF='2026-10-23'
def slug(s):return re.sub('[^a-z0-9]+','-',s.lower()).strip('-')
def write(p,rows):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=Path('data/raw/fjc-service.csv'));p.add_argument('--out',type=Path,default=Path('studies/judicial-appointments'));a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
 rows=[{k:v.strip() for k,v in r.items()} for r in csv.DictReader(a.source.open())];nodes={};edges=[];appointments=[];counts=Counter();first={};parties=defaultdict(set)
 def node(id,type,name,party=''):
  if id not in nodes:nodes[id]=dict(id=id,type=type,name=name,source_party=party,source_url=SOURCE,source_as_of=ASOF)
 def edge(src,dst,relation,date,r,aid):edges.append(dict(source_id=src,target_id=dst,relation=relation,date=date,appointment_id=aid,judge_id='fjc:'+r['nid'],seat_id='fjc-seat:'+r['Seat ID'],court_id='court:'+slug(r['Court Name']),source_url=SOURCE,source_as_of=ASOF))
 node('institution:us-senate','institution','United States Senate')
 for r in rows:
  aid='fjc-service:'+r['nid']+':'+r['Sequence'];jid='fjc:'+r['nid'];sid='fjc-seat:'+r['Seat ID'];cid='court:'+slug(r['Court Name']);pres=r['Appointing President'];real=not pres.startswith('None') and bool(pres)
  state='terminated' if r['Termination Date'] else 'senior_ongoing_at_snapshot' if r['Senior Status Date'] else 'active_ongoing_at_snapshot'
  node(jid,'judge',r['Judge Name']);node(sid,'seat',r['Seat ID']);node(cid,'court',r['Court Name']);node(aid,'service_record',r['Appointment Title']+' | '+r['Judge Name'])
  edge(jid,aid,'holds_recorded_service',r['Commission Date'],r,aid);edge(aid,sid,'service_for_recorded_seat',r['Commission Date'],r,aid);edge(aid,cid,'service_at_court',r['Commission Date'],r,aid)
  if real:
   pid='president:'+slug(pres);node(pid,'president',pres,r['Party of Appointing President']);parties[pres].add(r['Party of Appointing President']);first[pres]=min(first.get(pres,'9999'),r['Commission Date'] or r['Nomination Date'] or '9999')
   edge(pid,aid,'recorded_appointing_president',r['Commission Date'],r,aid)
   if r['Nomination Date']:edge(pid,aid,'nominated',r['Nomination Date'],r,aid)
   counts[(pres,r['Court Type'] if r['Court Type']!='Other' else r['Court Name'])]+=1
  if r['Confirmation Date']:edge('institution:us-senate',aid,'confirmed',r['Confirmation Date'],r,aid)
  if r['Reappointing President']:
   rp=r['Reappointing President'];pid='president:'+slug(rp);node(pid,'president',rp,r['Party of Reappointing President']);edge(pid,aid,'recorded_reappointing_president','',r,aid)
  appointments.append(dict(appointment_id=aid,judge_id=jid,name=r['Judge Name'],court_id=cid,court_name=r['Court Name'],court_type=r['Court Type'],seat_id=sid,appointment_title=r['Appointment Title'],appointing_president=pres,president_party=r['Party of Appointing President'],reappointing_president=r['Reappointing President'],reappointing_president_party=r['Party of Reappointing President'],nomination_date=r['Nomination Date'],confirmation_date=r['Confirmation Date'],commission_date=r['Commission Date'],recess_appointment_date=r['Recess Appointment Date'],senior_status_date=r['Senior Status Date'],termination_date=r['Termination Date'],status_at_source_snapshot=state,source_url=SOURCE,source_as_of=ASOF))
 write(a.out/'appointments.csv',appointments);write(a.out/'nodes.csv',list(nodes.values()));write(a.out/'edges.csv',edges)
 aggregate=[dict(president=p,court_group=c,recorded_service_count=n,president_party=';'.join(sorted(parties[p]))) for (p,c),n in sorted(counts.items())];write(a.out/'president_court_aggregate.csv',aggregate)
 import matplotlib;matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 from matplotlib.patches import FancyArrowPatch
 plt.rcParams.update({'font.family':'serif','font.serif':['Garamond','DejaVu Serif'],'mathtext.fontset':'dejavuserif'})
 presidents=sorted(first,key=lambda p:(first[p],p));courts=sorted({c for p,c in counts});fig,ax=plt.subplots(figsize=(20,18));fig.suptitle('Recorded federal judicial appointments: presidents linked to courts',fontsize=22,y=.98);fig.text(.5,.947,'Which presidents are linked to which courts through the complete observed FJC service history?',ha='center',fontsize=13)
 py={p:1-i/(len(presidents)-1) for i,p in enumerate(presidents)};cy={c:1-i/(len(courts)-1) for i,c in enumerate(courts)}
 for (p,c),n in counts.items():
  ax.add_patch(FancyArrowPatch((.26,py[p]),(.75,cy[c]),arrowstyle='-|>',mutation_scale=6,linewidth=.3+math.sqrt(n)/8,color='#777777',alpha=.19,connectionstyle='arc3,rad=0.05',zorder=1))
 for p,y in py.items():
  party=';'.join(sorted(parties[p]));color='#4c72b0' if party=='Democratic' else '#c44e52' if party=='Republican' else '#777777';ax.scatter(.26,y,s=28,color=color,zorder=3);ax.text(.25,y,p+' ['+(party or 'party not recorded')+']',ha='right',va='center',fontsize=8)
 for c,y in cy.items():ax.scatter(.75,y,s=60,color='#555555',zorder=3);ax.text(.76,y,c+'\n'+str(sum(n for (p,g),n in counts.items() if g==c))+' service records',va='center',fontsize=9)
 ax.set_xlim(-.08,1.28);ax.set_ylim(-.035,1.035);ax.axis('off');fig.subplots_adjust(top=.90,bottom=.10,left=.04,right=.98)
 fig.text(.5,.035,'Every observed president–court-group link included; edge width scales with $\\sqrt{n}$. Counts are service records, not unique judges.\nPresident party is appointment provenance, NOT judge ideology. Presidents nominate; Senate confirmations are separately recorded in edges.csv.\nAssignments/reassignments without a president are retained in the data, not fabricated as appointments. FJC snapshot: '+ASOF+'.',ha='center',fontsize=11);fig.savefig(a.out/'judicial_appointment_graph.png',dpi=160);plt.close(fig)
 meta=dict(source=SOURCE,source_as_of=ASOF,source_sha256=hashlib.sha256(a.source.read_bytes()).hexdigest(),service_records=len(rows),judges=len({r['nid'] for r in rows}),source_seat_identifiers=len({r['Seat ID'] for r in rows}),courts=len({r['Court Name'] for r in rows}),presidents=len(presidents),presidential_service_records=sum(counts.values()),nonpresidential_assignment_records=sum(r['Appointing President'].startswith('None') for r in rows),confirmation_edges=sum(e['relation']=='confirmed' for e in edges),nomination_edges=sum(e['relation']=='nominated' for e in edges),status_counts=dict(Counter(r['status_at_source_snapshot'] for r in appointments)))
 (a.out/'coverage.json').write_text(json.dumps(meta,indent=2));print(json.dumps(meta,indent=2))
if __name__=='__main__':main()
