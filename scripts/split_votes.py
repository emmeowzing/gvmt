"""Split normalized votes into deterministic per-Congress gzip for Git-size safety."""
import csv,gzip,io,json,hashlib
from pathlib import Path
p=Path(__file__).parent/'data';target=p/'votes-by-congress';target.mkdir(exist_ok=True)
handles={};writers={};counts={}
with gzip.open(p/'votes.csv.gz','rt',newline='') as f:
 r=csv.reader(f);header=next(r)
 for row in r:
  congress=row[3]
  if congress not in writers:
   binary=gzip.GzipFile(filename=str(target/f'congress-{int(congress):03}.csv.gz'),mode='wb',compresslevel=3,mtime=0)
   stream=io.TextIOWrapper(binary,encoding='utf-8',newline='');handles[congress]=stream
   w=csv.writer(stream);w.writerow(header);writers[congress]=w;counts[congress]=0
  writers[congress].writerow(row);counts[congress]+=1
for f in handles.values():f.close()
files=[{'path':str(f.relative_to(p)), 'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'rows':counts[str(int(f.stem.split('-')[1].split('.')[0]))]} for f in sorted(target.glob('*.gz'))]
(p/'partition_manifest.json').write_text(json.dumps(files,indent=2)+'\n');print(len(files),sum(x['rows'] for x in files),max(x['bytes'] for x in files))
