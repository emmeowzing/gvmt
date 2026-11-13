from pathlib import Path
from PIL import Image
import hashlib,json,argparse
parser=argparse.ArgumentParser(description='Decode study PNGs, verify hashes, and optionally check source data.')
parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent,help='Study directory; default script directory')
parser.add_argument('--data',type=Path,help='Optional data root for checking input partition hashes')
parser.add_argument('--congress',type=int,nargs='+',help='Selected Congresses; default all 1–119')
args=parser.parse_args();root=args.out;selected=args.congress or list(range(1,120))
if any(c<1 or c>119 for c in selected):parser.error('Congress must be in 1–119')
reports=[]
for c in selected:
    p=root/f'congress-{c:03}.png';m=root/f'congress-{c:03}.json';d=json.loads(m.read_text())
    with Image.open(p) as im:
        im.load();assert im.size==(1320,880);d['image_dimensions']=list(im.size)
    assert hashlib.sha256(p.read_bytes()).hexdigest()==d['png_sha256']
    assert d['png_bytes']==p.stat().st_size
    if args.data:
        source=args.data/'votes/votes-by-congress'/f'congress-{c:03}.csv.gz'
        if not source.exists():source=args.data/'votes/data/votes-by-congress'/f'congress-{c:03}.csv.gz'
        assert hashlib.sha256(source.read_bytes()).hexdigest()==d['input_sha256']
    reports.append(d)
(root/('index-selected.json' if args.congress else 'index.json')).write_text(json.dumps({'count':len(reports),'all_pngs_fully_decoded':True,'studies':reports},indent=2)+'\n')
lines=['# Congress studies','', 'Independent chamber/Congress clusters; colors are not stable political labels. See [methods](README.md).', '', '| Congress | Study | Data coverage |','|---|---|---|']
for d in reports:
    c=d['congress'];ch=d['chambers'];lines.append(f"| {c} | [PNG](congress-{c:03}.png) | House {ch['House']['members']} members / {ch['House']['rollcalls']} votes; Senate {ch['Senate']['members']} / {ch['Senate']['rollcalls']} |")
(root/('INDEX-selected.md' if args.congress else 'INDEX.md')).write_text('\n'.join(lines)+'\n')
print('Verified',len(reports),'plots; total bytes',sum(r['png_bytes'] for r in reports))
