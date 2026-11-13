import urllib.request,json,hashlib,datetime,csv
from pathlib import Path
import argparse
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True);P=parser.parse_args().out;P.mkdir(parents=True,exist_ok=True)
url='https://api.open.fec.gov/v1/committee/C00550392/filings/?api_key=DEMO_KEY&per_page=100&page='
rows=[];man=[];page=1;total_pages=None
while total_pages is None or page<=total_pages:
 b=urllib.request.urlopen(url+str(page),timeout=60).read();d=json.loads(b);man.append({'url':url+str(page),'sha256':hashlib.sha256(b).hexdigest(),'raw_saved':False,'pagination':d['pagination']})
 pagination=d['pagination']
 if total_pages is None:total_pages=int(pagination['pages'])
 if int(pagination['pages'])!=total_pages:raise ValueError('Filing inventory changed during read')
 for r in d['results']:
  keys=['file_number','form_type','report_type','report_year','receipt_date','coverage_start_date','coverage_end_date','amendment_indicator','amendment_chain','amendment_version','is_amended','most_recent','previous_file_number','beginning_image_number','pdf_url','fec_url']
  rows.append({k:r.get(k) for k in keys})
 page+=1
if len(rows)!=int(man[0]['pagination']['count']):raise ValueError('Filing inventory incomplete')
(P/'ardent_filing_inventory.json').write_text(json.dumps(rows,indent=2));(P/'ardent_api_manifest.json').write_text(json.dumps(man,indent=2));print(json.dumps([r for r in rows if r['report_year'] and r['report_year']>=2023],indent=2))
