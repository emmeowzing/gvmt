"""Normalize a bounded official Washington 2000 pilot; never infer names or parties."""
import argparse,csv,json,hashlib,pathlib,xml.etree.ElementTree as E
from collections import Counter
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--directory",type=pathlib.Path,required=True)
P=parser.parse_args().directory
NS={'w':'http://WSLWebServices.leg.wa.gov/'}
BASE='https://wslwebservices.leg.wa.gov/legislationservice.asmx/'
def txt(e,k):return e.findtext('w:'+k,default='',namespaces=NS)
def write(n,rows):
 with (P/n).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
inv=[]
for e in E.parse(P/'wa2000_inventory.xml').getroot():
 inv.append({k:txt(e,k) for k in ['Biennium','BillId','BillNumber','SubstituteVersion','EngrossedVersion','OriginalAgency','Active']})
write('wa2000_bill_versions.csv',inv)
events=[];votes=[]
url=BASE+'GetRollCalls?biennium=1999-00&billNumber=2400'
for e in E.parse(P/'wa_rollcalls_2400.xml').getroot():
 date=txt(e,'VoteDate')[:10]
 if date<'2000-01-01':continue
 eid='WA:'+':'.join(txt(e,k) for k in ['Biennium','Agency','BillId','SequenceNumber'])+':'+date
 rows=e.findall('w:Votes/w:Vote',NS);counts=Counter(txt(v,'VOte') for v in rows)
 for choice,group in [('Yea','YeaVotes'),('Nay','NayVotes'),('Absent','AbsentVotes'),('Excused','ExcusedVotes')]:
  assert counts[choice]==int(e.findtext('w:'+group+'/w:Count',namespaces=NS)),(eid,choice,counts)
 events.append(dict(event_id=eid,state='WA',biennium=txt(e,'Biennium'),chamber=txt(e,'Agency'),bill_id=txt(e,'BillId'),motion=txt(e,'Motion'),vote_date=date,yea=counts['Yea'],nay=counts['Nay'],absent=counts['Absent'],excused=counts['Excused'],source_url=url))
 for v in rows:
  votes.append(dict(event_id=eid,person_source_id='wa-leg:'+txt(v,'MemberId'),display_name=txt(v,'Name'),choice=txt(v,'VOte'),vote_date=date,party='',source_url=url))
assert len({(v['event_id'],v['person_source_id']) for v in votes})==len(votes)
write('wa2000_rollcalls_sample.csv',events);write('wa2000_votes_sample.csv',votes)
sources={
 'wa2000_inventory.xml':BASE+'GetLegislationByYear?year=2000',
 'wa_rollcalls_1000.xml':BASE+'GetRollCalls?biennium=1999-00&billNumber=1000',
 'wa_rollcalls_2400.xml':url,
 'wa_sessions.pdf':'https://leg.wa.gov/media/zabdgzzy/history-of-session-dates_2026.pdf',
 'mn2000_results.xls':'https://www.sos.mn.gov/media/1545/2000_general_results.xls'}
manifest={'scope':'Bounded pilot, not statewide historical completion','date_floor':'2000-01-01','washington':{'legislature':56,'biennium':'1999-00','sessions':[{'kind':'regular','start':'2000-01-10','end':'2000-03-09'},{'kind':'first extra','start':'2000-03-10','end':'2000-04-07'},{'kind':'second extra','start':'2000-04-24','end':'2000-04-27'}],'inventory_versions':len(inv),'inventory_unique_bill_numbers':len({r['BillNumber'] for r in inv}),'sample_bill_number':2400,'sample_events':len(events),'sample_member_votes':len(votes),'sample_date_min':min(r['vote_date'] for r in votes),'sample_date_max':max(r['vote_date'] for r in votes),'tests':['Member-choice counts equal all four official group counts per rollcall','Unique event/member keys','Actual vote dates >= date floor'],'gaps':['Inventory lists bills active during2000, including1999 carryovers; it is not2000 introduction or vote coverage.','Only HB2400 rollcalls collected; all other bill voting histories uncollected.','HB1000 API returns empty array; not proof all historical votes absent.','Source member IDs retained; no cross-state/current roster identity inference, party inferred nowhere.','No sponsorship edges or complete historical roster collected.']},'minnesota':{'election_date':'2000-11-07','certification_date':'2000-11-21','status':'Official XLS downloaded and hash recorded, not yet normalized','landing_url':'https://www.sos.mn.gov/elections-voting/election-results/2000/2000-general-election-results/2000-precinct-results-spreadsheet/','coverage_warning':'Filed candidates for President/Senator; only major party candidates for US House/State Senate/State House. Non-total-voting statistics explicitly unverified.'},'sources':[dict(file=n,url=u,sha256=hashlib.sha256((P/n).read_bytes()).hexdigest(),bytes=(P/n).stat().st_size) for n,u in sources.items()]}
(P/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({'versions':len(inv),'rollcalls':len(events),'member_votes':len(votes),'tests':'passed'}))
