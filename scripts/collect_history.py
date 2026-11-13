"""Resumable per-Congress official BILLSTATUS acquisition (default verified 108-119)."""
import argparse,concurrent.futures,json,shutil,subprocess,sys
from pathlib import Path
P=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--start',type=int,default=108);ap.add_argument('--end',type=int,default=117);ap.add_argument('--workers',type=int,default=2);a=ap.parse_args()
def collect(c):
 dest=P/str(c);dest.mkdir(exist_ok=True);shutil.copy2(P/'collect_billstatus.py',dest/'collect_billstatus.py')
 rc=subprocess.run([sys.executable,str(dest/'collect_billstatus.py'),'--congresses',str(c)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 (dest/'run.log').write_text(rc.stdout)
 if rc.returncode==0:subprocess.run([sys.executable,str(P/'package_derived.py'),str(dest),str(c)],check=True)
 print(c,rc.returncode,rc.stdout.strip(),flush=True)
 return c,rc.returncode
with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as ex: list(ex.map(collect,range(a.start,a.end+1)))
