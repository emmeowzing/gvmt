"""Full collected directed multigraph, with count-exact aggregate visualization."""
import argparse,csv,gzip,io,json,hashlib,re,math
from pathlib import Path
from collections import Counter
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--root','--snapshot',dest='root',type=Path,default=Path('data'),help='Normalized input snapshot directory (default: ./data)')
ap.add_argument('--out',type=Path,default=Path('studies/whole-graph'),help='Output directory (default: ./studies/whole-graph)')
a=ap.parse_args();ROOT=a.root;OUT=a.out;OUT.mkdir(parents=True,exist_ok=True)
inputs=[];nodes={};counts=Counter();parts=[];aliases={}
def read(p):
 if not p.exists() and p.with_suffix(p.suffix+'.gz').exists():p=p.with_suffix(p.suffix+'.gz')
 inputs.append({'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
 with (gzip.open(p,'rt',encoding='utf8',newline='') if p.suffix=='.gz' else p.open(encoding='utf8',newline='')) as f:yield from csv.DictReader(f)
def canon(x):return aliases.get(x,x)
def node(i,t,label='',source=''):
 i=canon(i)
 if i not in nodes or nodes[i][0]=='Unresolved endpoint' or (nodes[i][1]==i and label):nodes[i]=(t,label or i,source)
 return i
def writer(p,fields):
 raw=p.open('wb');z=gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0);txt=io.TextIOWrapper(z,encoding='utf8',newline='');w=csv.writer(txt);w.writerow(fields);return raw,txt,w
class Edges:
 def __init__(self,name):
  self.p=OUT/f'edges-{name}.csv.gz';self.raw,self.txt,self.w=writer(self.p,['edge_id','source_id','target_id','relation','event_date','end_date','source_url','source_row','attributes_json']);self.n=0
 def add(self,s,t,rel,date='',end='',url='',row='',attributes=None):
  s=canon(s);t=canon(t)
  if s not in nodes:node(s,'Unresolved endpoint')
  if t not in nodes:node(t,'Unresolved endpoint')
  self.n+=1;self.w.writerow([f'{self.p.stem}:{self.n}',s,t,rel,date,end,url,row,json.dumps(attributes or {},sort_keys=True,separators=(',',':'))]);counts[(nodes[s][0],nodes[t][0],rel)]+=1
 def close(self):
  self.txt.close();self.raw.close();parts.append({'file':self.p.name,'edges':self.n,'bytes':self.p.stat().st_size,'sha256':hashlib.sha256(self.p.read_bytes()).hexdigest()})
for r in read(ROOT/'federal/people_current_default.csv'):
 if r.get('lis_id'):aliases['senate-lis:'+r['lis_id']]=r['person_id']
# Specific authoritative-ID namespaces remain distinct; never merge names.
for p in [ROOT/'federal/judiciary_people_history.csv',ROOT/'federal/people_current_default.csv',ROOT/'federal/executive_scotus_current.csv',ROOT/'federal/people.csv',ROOT/'federal/roster-people-official.csv',ROOT/'federal/roster-people-executive.csv']:
 for r in read(p):node(r['person_id'],'Federal/other public person',r.get('name',''),r.get('source_url',''))
for r in read(ROOT/'states/state_people.csv'):node(r['person_id'],'State public person',r['name'],r['source_url'])
for r in read(ROOT/'states/state_organizations.csv'):node(r['organization_id'],'State committee',r['name'],r['source_url'])
for r in read(ROOT/'federal/federal_service_history.csv'):node(r['person_id'],'Federal/other public person')
for c in range(108,120):
 d=ROOT/'bills'/str(c)
 for r in read(d/'people.csv'):node(r['person_id'],'Federal/other public person',r['name'],r['source_url'])
 for r in read(d/'bills.csv'):
  assert re.fullmatch(r'\d+-(HR|S|HRES|SRES|HJRES|SJRES|HCONRES|SCONRES)-\d+',r['bill_id'])
  node(r['bill_id'],'Federal measure',r['title'],r['source_url'])
 e=Edges(str(c))
 for i,r in enumerate(read(d/'relationships.csv'),2):e.add(r['source_id'],r['target_id'],r['relation'],r['event_date'],r['withdrawn_date'],r['source_url'],str(i),attributes=r)
 for i,r in enumerate(read(d/'actions.csv'),2):
  aid='action:'+r['action_id'];node(aid,'Bill action',r['text'],r['source_url']);e.add(r['bill_id'],aid,'has_recorded_action',r['event_date'],url=r['source_url'],row=str(i),attributes={'action_code':r['action_code'],'action_type':r['type']})
 for i,r in enumerate(read(d/'related_bills.csv'),2):
  # Keep all recorded bill-to-bill relationships, including endpoint stubs if outside scope.
  s=r.get('bill_id',r.get('source_id'));t=r.get('related_bill_id',r.get('target_id'))
  if s and t:
   node(t,'Federal measure');e.add(s,t,'related_measure:'+r['relation'],url=r.get('source_url',''),row=str(i),attributes={'identified_by':r['identified_by']})
 e.close()
e=Edges('state-committees')
for i,r in enumerate(read(ROOT/'states/state_relationships.csv'),2):e.add(r['source_id'],r['target_id'],r['relation'],r['observed_at'],url=r['source_url'],row=str(i))
e.close();e=Edges('documented-actors-and-staff')
for name in ['relationships.csv','roster-relationships-office.csv']:
 for i,r in enumerate(read(ROOT/'federal'/name),2):
  if r['relation'] in ['sponsored','cosponsored']:continue
  e.add(r['source_id'],r['target_id'],r['relation'],r['event_date'],url=r['source_url'],row=name+':'+str(i))
e.close();e=Edges('documented-service')
for i,r in enumerate(read(ROOT/'federal/federal_service_history.csv'),2):
 org='organization:'+r['organization'];node(org,'Public organization',r['organization']);e.add(r['person_id'],org,'served_in',r['start'],r['end'],r['source_url'],str(i))
for i,r in enumerate(read(ROOT/'states/state_roles.csv'),2):
 org=r['jurisdiction']+':'+r['role_type'];node(org,'State chamber/office',org);e.add(r['person_id'],org,'recorded_state_role',r['start_date'],r['end_date'],r['source_url'],str(i))
# Roster-only public roles remain sourced snapshot relations, not assertions of endorsement.
seen=set()
for name in ['people_current_default.csv','executive_scotus_current.csv']:
 for i,r in enumerate(read(ROOT/'federal'/name),2):
  org='organization:'+r['organization'];node(org,'Public organization',r['organization']);key=(canon(r['person_id']),org)
  if key not in seen:e.add(key[0],org,'roster_role',r.get('as_of',''),url=r['source_url'],row=name+':'+str(i));seen.add(key)
for i,r in enumerate(read(ROOT/'federal/roster-people-executive.csv'),2):
 org='organization:'+r['organization']+':'+r['jurisdiction'];node(org,'Public organization',r['organization']+' '+r['jurisdiction']);e.add(r['person_id'],org,'executive_roster_role',r['as_of'],url=r['source_url'],row=str(i))
e.close()
raw,txt,w=writer(OUT/'nodes.csv.gz',['node_id','node_type','label','source_url'])
for i,(t,label,url) in nodes.items():w.writerow([i,t,label,url])
txt.close();raw.close()
with (OUT/'aggregate_flows.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['source_type','target_type','relation','edge_count']);w.writerows([(*k,n) for k,n in sorted(counts.items())])
assert sum(counts.values())==sum(p['edges'] for p in parts)
manifest={'nodes':len(nodes),'edges':sum(counts.values()),'node_types':dict(Counter(v[0] for v in nodes.values())),'partitions':parts,'input_files':inputs,'node_file_sha256':hashlib.sha256((OUT/'nodes.csv.gz').read_bytes()).hexdigest(),'sampled':False,'scope':'All collected 108–119 bill sponsorship, actions and related measures; all50-state committee membership and role records; sourced federal judicial service, staff and executive/current rosters. Not all government relationships. Vote similarity is not a directed relationship. Historical records are not all simultaneous. Unresolved endpoints retained as stubs. No name-based identity merges.','aggregation':'Every emitted multiedge counted exactly once by endpoint type and relation; no subsampling. Plot aggregates relation types for arrows; CSV preserves relation-specific counts.','action_semantics':'Bill→recorded action does not assign an actor; only separately documented actors have person→bill edges.'}
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
plt.rcParams.update({'font.family':'serif','font.serif':['EB Garamond','DejaVu Serif'],'mathtext.fontset':'stix'})
# Type-level directed flow, including every edge. Exact labels, logarithmic widths.
types=list(manifest['node_types']);N=len(types);pos={t:(math.cos(2*math.pi*i/N),math.sin(2*math.pi*i/N)) for i,t in enumerate(types)};agg=Counter()
for (s,t,r),n in counts.items():agg[s,t]+=n
fig,ax=plt.subplots(figsize=(16,13));ax.set_xlim(-1.65,1.65);ax.set_ylim(-1.5,1.5);ax.axis('off');fig.suptitle('Whole collected directed graph',fontsize=23,y=.97);fig.text(.5,.925,r'How do all $|E|$ documented connections flow between node types?',ha='center',fontsize=12)
for (s,t),n in sorted(agg.items()):
 x,y=pos[s],pos[t]
 if s==t:
  end=(x[0]+.04,x[1]+.04);rad=2.4
 else:end=y;rad=.16
 arrow=FancyArrowPatch(x,end,arrowstyle='-|>',mutation_scale=17,linewidth=.6+math.log10(n+1)*.55,color='#506d8a',alpha=.65,connectionstyle=f'arc3,rad={rad}',shrinkA=26,shrinkB=26);ax.add_patch(arrow)
 mx=(x[0]+end[0])/2;my=(x[1]+end[1])/2
 if s==t:mx+=.18;my+=.14
 else:mx+=.12*(end[1]-x[1]);my-=.12*(end[0]-x[0])
 ax.text(mx,my,f'{n:,}',fontsize=8,ha='center',bbox=dict(facecolor='white',alpha=.85,edgecolor='none',pad=1))
for t,(x,y) in pos.items():
 ax.scatter([x],[y],s=950,c='#dce8f1',edgecolors='#345068',zorder=4);ax.text(x*1.18 if abs(x)>.9 else x*1.24,y*1.24,t.replace('Federal/other public person','Federal/public person').replace('State chamber/office','State chamber / office')+'\n'+f'{manifest["node_types"][t]:,} nodes',ha=('left' if x>.9 else 'right' if x<-.9 else 'center'),va='center',fontsize=10)
fig.text(.5,.07,f'{len(nodes):,} nodes · {sum(counts.values()):,} directed multiedges · no sampling\nArrows aggregate endpoint types; labels are exact edge counts. Widths use log₁₀(1 + count).\nFull typed edges, dates and source references remain in compressed partitions. Records span historical periods, not one simultaneous network.',ha='center',fontsize=11)
fig.savefig(OUT/'whole-directed-graph.png',dpi=170,bbox_inches='tight');plt.close(fig)
print(json.dumps({k:manifest[k] for k in ['nodes','edges','node_types']},indent=2))
