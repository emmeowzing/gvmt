import argparse,csv,gzip,io,tarfile
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('directory');ap.add_argument('congress');a=ap.parse_args();p=Path(a.directory)
for f in p.glob('*.csv'):
 with (p/(f.name+'.gz')).open('wb') as raw:
  with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as z:z.write(f.read_bytes())
files=sorted(p.glob('*.csv.gz'))+[p/'coverage.json',p/'collect_billstatus.py']
with (p/f'derived-{a.congress}.tar.gz').open('wb') as raw:
 with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as g:
  with tarfile.open(fileobj=g,mode='w') as t:
   for f in files:
    info=tarfile.TarInfo(f.name);info.size=f.stat().st_size;info.mtime=0;t.addfile(info,io.BytesIO(f.read_bytes()))
