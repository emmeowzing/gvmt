"""Capture upstream snapshots explicitly; verify hashes before offline study rendering."""
import argparse,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
def run(script,*args):
 subprocess.run([sys.executable,str(ROOT/'scripts'/script),*map(str,args)],check=True,cwd=ROOT)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def files(root):
 return sorted(p for p in root.rglob('*') if p.is_file() and p.name!='snapshot.json')
def index(root):
 if not root.is_dir():raise SystemExit(f'Missing snapshot directory: {root}')
 return {p.relative_to(root).as_posix():sha(p) for p in files(root)}
def copy(src,dest):
 dest.mkdir(parents=True,exist_ok=True)
 shutil.copy2(src,dest/src.name)
def capture(out,work,date,start,end):
 if out.exists() and any(out.iterdir()):raise SystemExit('Snapshot output must be new or empty')
 work.mkdir(parents=True,exist_ok=True)
 run('collect_voteview.py','--directory',work/'votes','--as-of',date,'--refresh')
 v=work/'votes'
 shutil.copy2(ROOT/'scripts/split_votes.py',v/'split_votes.py')
 subprocess.run([sys.executable,str(v/'split_votes.py')],check=True)
 for p in files(v/'data'):
  if p.name!='votes.csv.gz':copy(p,out/'votes'/p.relative_to(v/'data').parent)
 b=work/'bills';b.mkdir(exist_ok=True)
 for n in ('collect_billstatus.py','collect_history.py','package_derived.py'):
  shutil.copy2(ROOT/'scripts'/n,b/n)
 subprocess.run([sys.executable,str(b/'collect_history.py'),'--start',str(start),'--end',str(end)],check=True)
 for c in range(start,end+1):
  src=b/str(c)
  m=json.loads((src/'coverage.json').read_text())
  if len(m['archives'])!=8 or any(x.get('error') for x in m['archives']) or m['parse_errors']:
   raise SystemExit(f'Incomplete or invalid Bill Status snapshot for Congress {c}')
  for p in src.glob('*.csv.gz'):copy(p,out/'bills'/str(c))
  copy(src/'coverage.json',out/'bills'/str(c))
 run('collect_states.py','--source',work/'state-upstream','--output',out/'states','--fetch')
 # Preserve the separately dated federal roster until a refreshed version is reviewed.
 for p in files(ROOT/'data'/'federal'):copy(p,out/'federal')
 for p in files(ROOT/'docs'/'provenance'):
  if p.name in ('federal-roster.json','state-manifest.json'):copy(p,out/'source-manifests')
 (out/'snapshot.json').write_text(json.dumps({'schema':1,'as_of':date,'congresses':[start,end],'files':index(out)},indent=2,sort_keys=True)+'\n')
def verify(root):
 manifest=json.loads((root/'snapshot.json').read_text())
 if manifest.get('schema')!=1 or not manifest.get('files') or index(root)!=manifest['files']:
  raise SystemExit('Snapshot checksum/coverage mismatch')
 return manifest
def render(snapshot,out,work,congress,session):
 m=verify(snapshot)
 import gzip
 def expand(src,dest):
  dest.mkdir(parents=True,exist_ok=True)
  for p in src.iterdir():
   if p.suffix=='.gz':
    with gzip.open(p,'rb') as a,(dest/p.stem).open('wb') as b:shutil.copyfileobj(a,b)
   elif p.is_file():copy(p,dest)
 work.mkdir(parents=True,exist_ok=True)
 for n in ['member_terms.csv','rollcalls.csv','votes-119.csv.gz']:
  p=snapshot/'votes'/n
  if p.exists():copy(p,work/'votes'/'data')
 shutil.copytree(snapshot/'votes'/'votes-by-congress',work/'votes'/'data'/'votes-by-congress',dirs_exist_ok=True)
 expand(snapshot/'states',work/'states'/'data')
 selected=congress or m['congresses'][1]
 expand(snapshot/'bills'/str(selected),work/'bills'/str(selected))
 args=['--base',work,'--pilot',snapshot/'federal','--out',out/'federal','--congress',selected]
 if congress is None or selected==119:args+=['--current-roster',snapshot/'federal'/'congress_current.csv']
 if session:args+=['--session',session]
 run('build_studies.py',*args)
 pattern_args=['--data',snapshot,'--out',out/'congresses']
 if congress:pattern_args+=['--congress',congress]
 run('build_congress_patterns.py',*pattern_args)
 run('verify_congress_patterns.py',*pattern_args)
 rendered=out/'congresses'/f'congress-{selected:03}.png'
 if rendered.exists():shutil.copy2(rendered,out/'federal'/'rollcall_patterns.png')
 run('render_states.py','--data',snapshot/'states','--out',out/'states')
 # The curated, source-pinned ruling pilot is a small versioned dataset in the checkout.
 run('plot_court_rulings.py','--data',ROOT/'data'/'court-rulings','--out',out/'court-rulings')
 action_files=sorted((snapshot/'bills').glob('*/actions.csv.gz'))
 if not action_files:raise SystemExit('Missing lifecycle action tables')
 start,end=m['congresses']
 run('cross_branch_legislation.py','--source',snapshot/'bills','--output',out/'cross-branch',
     '--congresses',f'{start}-{end}','--snapshot-date',m['as_of'],'--summary-only')
 run('lifecycle.py','--actions',*action_files,'--end-date',m['as_of'],'--output',work/'lifecycle')
 run('build_whole_graph.py','--snapshot',snapshot,'--out',work/'whole-graph')
 run('verify_whole_graph.py','--snapshot',work/'whole-graph')
 for n in ('whole-directed-graph.png','aggregate_flows.csv'):copy(work/'whole-graph'/n,out/'whole-graph')
 for n in ['bill-lifecycle.png','annual_stage_counts.csv','code_mapping_observed.csv']:copy(work/'lifecycle'/n,out/'legislative-lifecycle')
 run('career_alignment.py','--votes',snapshot/'votes'/'votes-by-congress','--terms',snapshot/'votes'/'member_terms.csv',
     '--roster',snapshot/'federal'/'congress_current.csv','--out',out/'federal')
 run('party_drift.py','--votes',snapshot/'votes'/'votes-by-congress','--terms',snapshot/'votes'/'member_terms.csv',
     '--roster',snapshot/'federal'/'congress_current.csv','--alignment',out/'federal'/'alignment_by_congress_chamber.csv',
     '--out',out/'party-drift')
def main():
 p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='mode',required=True)
 for n in ('capture','verify','render'):
  q=sub.add_parser(n);q.add_argument('--snapshot',type=Path,default=ROOT/'data'/'snapshot')
  if n!='verify':q.add_argument('--work',type=Path,required=True)
  if n=='capture':
   q.add_argument('--as-of',required=True);q.add_argument('--start',type=int,default=108);q.add_argument('--end',type=int,default=119)
  if n=='render':
   q.add_argument('--out',type=Path,default=ROOT/'studies');q.add_argument('--congress',type=int);q.add_argument('--session',type=int,choices=[1,2])
 a=p.parse_args()
 if a.mode=='capture':capture(a.snapshot,a.work,a.as_of,a.start,a.end)
 elif a.mode=='verify':print(json.dumps(verify(a.snapshot),indent=2))
 else:render(a.snapshot,a.out,a.work,a.congress,a.session)
if __name__=='__main__':main()
