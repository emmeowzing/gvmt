import urllib.request,json,hashlib,csv
from pathlib import Path
import argparse
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True);P=parser.parse_args().out;P.mkdir(parents=True,exist_ok=True)
u='https://api.open.fec.gov/v1/schedules/schedule_b/?api_key=DEMO_KEY&committee_id=C00550392&two_year_transaction_period=2024&per_page=100'
b=urllib.request.urlopen(u,timeout=60).read();d=json.loads(b);assert d['pagination']['count']==1 and d['pagination']['pages']==1 and len(d['results'])==1
r=d['results'][0]; assert str(r['sub_id'])=='4020120231721955219' and r['file_number']==1686205 and r['disbursement_amount']==2500 and r['recipient_committee_id']=='C00420935' and not r['memoed_subtotal'] and r['disbursement_date']=='2023-01-26' and r['transaction_id']=='SB23.4253'
filings=json.loads((P/'ardent_filing_inventory.json').read_text());f=next(x for x in filings if x['file_number']==1686205);assert f['most_recent'] and not f['is_amended'] and f['amendment_chain']==[1686205] and f['coverage_start_date']<='2023-01-26'<=f['coverage_end_date']
keys=['sub_id','transaction_id','file_number','recipient_committee_id','recipient_name','disbursement_date','disbursement_amount','line_number','memoed_subtotal','back_reference_transaction_id','amendment_indicator','pdf_url'];(P/'verified_event_evidence.json').write_text(json.dumps(dict(source_url=u,raw_sha256=hashlib.sha256(b).hexdigest(),pagination=d['pagination'],transaction={k:r.get(k) for k in keys},filing=f,notes='ScheduleB derived amendment_indicator=A differs from filing-level termination T. Report-chain metadata and exact file_number used, not row flag.'),indent=2))
with (P/'organization_transactions.csv').open() as ff: row=next(x for x in csv.DictReader(ff) if x['fec_sub_id']==str(r['sub_id']))
row.update(aggregation_status='verified_report_chain',report_received_date=f['receipt_date'][:10],latest_report_number='1686205',amendment_chain='1686205',verification_source_url=u,verification_notes='Exact ScheduleB match; complete120-report filing inventory; PAC disbursement not connected corporate treasury payment')
with (P/'verified_organization_transactions.csv').open('w',newline='') as ff:
 w=csv.DictWriter(ff,fieldnames=list(row));w.writeheader();w.writerow(row)
print('Verified single event; no broad pending row changed.')
