"""Organization-only FEC bulk extraction. Raw ZIP/text bytes never persisted."""
import urllib.request,zipfile,io,csv,hashlib,json,collections,datetime
from pathlib import Path
import argparse
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True);P=parser.parse_args().out;P.mkdir(parents=True,exist_ok=True);manifest=[]
def get(stem):
 url=f'https://www.fec.gov/files/bulk-downloads/2024/{stem}24.zip'
 b=urllib.request.urlopen(url,timeout=180).read();z=zipfile.ZipFile(io.BytesIO(b));n=next(n for n in z.namelist() if n.endswith('.txt'));raw=z.read(n)
 manifest.append(dict(url=url,compressed_sha256=hashlib.sha256(b).hexdigest(),payload_sha256=hashlib.sha256(raw).hexdigest(),compressed_bytes=len(b),payload_bytes=len(raw),retrieved_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),raw_persisted=False))
 return csv.reader(io.StringIO(raw.decode('utf8',errors='replace')),delimiter='|'),url
def save(n,rows):
 rows=list(rows)
 with (P/n).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 return rows
cm,u=get('cm');committees={}
for r in cm:
 assert len(r)==15
 committees[r[0]]=dict(committee_id=r[0],committee_name=r[1],designation=r[8],committee_type=r[9],party=r[10],organization_type=r[12],connected_organization_name=r[13],candidate_id=r[14],cycle=2024,source_url=u)
save('committees.csv',committees.values())
cn,u=get('cn');candidates={}
for r in cn:
 assert len(r)==15
 candidates[r[0]]=dict(candidate_id=r[0],candidate_name=r[1],party=r[2],election_year=r[3],state=r[4],office=r[5],district=r[6],principal_committee_id=r[9],cycle=2024,source_url=u)
save('candidates.csv',candidates.values())
cl,u=get('ccl');links=[]
for r in cl:
 assert len(r)==7
 links.append(dict(candidate_id=r[0],candidate_election_year=r[1],fec_cycle=r[2],committee_id=r[3],committee_type=r[4],designation=r[5],linkage_id=r[6],valid_from='',valid_to='',validity_note='cycle-level FEC linkage; exact historical interval unverified',source_url=u))
save('candidate_committee_links.csv',links)
rs,u=get('pas2');rows=[];counts=collections.Counter();seen=set()
for r in rs:
 counts['source_rows']+=1
 if len(r)!=22:counts['malformed']+=1;continue
 if r[5]!='24K':counts['excluded_non24K']+=1;continue
 if r[0] not in committees or r[15] not in committees:counts['unresolved_committee_endpoint']+=1;continue
 if r[6]=='IND':counts['individual_entity_flag']+=1;continue
 if r[21] in seen:counts['duplicate_subid']+=1;continue
 seen.add(r[21])
 try:date=datetime.datetime.strptime(r[13],'%m%d%Y').date().isoformat()
 except ValueError:date=''
 status='pending_report_chain_verification'
 if r[19]=='X':status='memo_nonadditive'
 elif not date or not ('2023-01-01'<=date<='2024-12-31'):status='invalid_or_outside_cycle_date'
 elif not r[17] or not r[18]:status='missing_transaction_or_filing_key'
 rows.append(dict(transaction_id=r[21],fec_sub_id=r[21],donor_committee_id=r[0],committee_id=r[15],candidate_id=r[16],organization_id=r[0],transaction_date=date,amount=r[14],currency='USD',transaction_type=r[5],entity_type=r[6],amendment_indicator=r[1],report_type=r[2],election_designation=r[3],fec_transaction_id=r[17],file_number=r[18],image_number=r[4],memo_code=r[19],amendment_key='|'.join([r[0],r[2],r[17]]),aggregation_status=status,cycle=2024,source_url=u))
keys=collections.Counter((r['donor_committee_id'],r['fec_transaction_id']) for r in rows if r['fec_transaction_id'])
for r in rows:
 if r['fec_transaction_id'] and keys[(r['donor_committee_id'],r['fec_transaction_id'])]>1:r['aggregation_status']='repeated_committee_transaction_id_needs_report_chain'
counts.update({'retained_organization_transactions':len(rows),'committee_master_rows':len(committees),'candidate_master_rows':len(candidates),'candidate_committee_links':len(links)})
save('organization_transactions.csv',rows)
counts['aggregation_status']=dict(collections.Counter(r['aggregation_status'] for r in rows));(P/'coverage.json').write_text(json.dumps(dict(counts),indent=2));(P/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(dict(counts),indent=2),flush=True)
