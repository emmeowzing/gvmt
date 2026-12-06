import argparse,json,csv,math
from collections import Counter
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
ap=argparse.ArgumentParser(description='Render exact aggregated flows from a whole-graph snapshot.')
ap.add_argument('--snapshot','--root',dest='snapshot',type=Path,default=Path('studies/whole-graph'))
ap.add_argument('--out',type=Path,help='Figure output directory; defaults to snapshot directory')
a=ap.parse_args();OUT=a.snapshot;FIGOUT=a.out or OUT;FIGOUT.mkdir(parents=True,exist_ok=True)
manifest=json.loads((OUT/"manifest.json").read_text())
nodes=range(manifest["nodes"])
counts=Counter()
with (OUT/"aggregate_flows.csv").open() as f:
 for r in csv.DictReader(f):counts[(r["source_type"],r["target_type"],r["relation"])]=int(r["edge_count"])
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
fig.savefig(FIGOUT/'whole-directed-graph.png',dpi=170,bbox_inches='tight');plt.close(fig)
print(json.dumps({k:manifest[k] for k in ['nodes','edges','node_types']},indent=2))
