#!/usr/bin/env python3
"""Bounded official judiciary evidence; no claim of complete rulings coverage."""
import argparse,csv,datetime as dt,hashlib,html,json,pathlib,re,urllib.request,subprocess
P=argparse.ArgumentParser();P.add_argument('--directory',type=pathlib.Path,default=pathlib.Path(__file__).parent);P.add_argument('--fetch',action='store_true');a=P.parse_args(); root=a.directory; src=root/'sources';src.mkdir(parents=True,exist_ok=True)
manifest=[]
def fetch(name,url):
 p=src/name
 if a.fetch or not p.exists():
  p.write_bytes(urllib.request.urlopen(url,timeout=90).read())
 b=p.read_bytes();manifest.append(dict(path=str(p.relative_to(root)),url=url,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b),retrieved_or_verified_utc=dt.datetime.now(dt.timezone.utc).isoformat()));return b
base='https://www.fjc.gov/sites/default/files/history/'
b=fetch('federal-judicial-service.csv',base+'federal-judicial-service.csv')
fetch('fjc-export.html','https://www.fjc.gov/node/7436')
fetch('fjc-scope.html','https://www.fjc.gov/history/judges/biographical-directory-article-iii-federal-judges-about-directory')
fetch('govinfo-coverage.html','https://www.govinfo.gov/help/uscourts')
fetch('ca6-date-search.html','https://www.opn.ca6.uscourts.gov/opinions/opiniondate.php')
rows=list(csv.DictReader(b.decode('utf-8-sig').splitlines())); out=[];unknown=[]
def date(s):
 if not s:return ''
 for fmt in ['%Y-%m-%d','%m/%d/%Y']:
  try:return dt.datetime.strptime(s,fmt).date().isoformat()
  except ValueError:pass
 raise ValueError(s)
for r in rows:
 dates={k:date(r[k]) for k in ['Commission Date','Recess Appointment Date','Senior Status Date','Termination Date','Confirmation Date']}
 starts=[dates[k] for k in ['Commission Date','Recess Appointment Date'] if dates[k]]
 if not starts:unknown.append(r);continue
 start=min(starts);end=dates['Termination Date']
 if end and end<'2000-01-01':continue
 out.append(dict(fjc_nid=r['nid'],service_sequence=r['Sequence'],judge_name=r['Judge Name'],court_type=r['Court Type'],court_name=r['Court Name'],seat_id=r['Seat ID'],appointment_title=r['Appointment Title'],commission_date=dates['Commission Date'],recess_appointment_date=dates['Recess Appointment Date'],confirmation_date=dates['Confirmation Date'],senior_status_date=dates['Senior Status Date'],termination_date=end,termination_reason=r['Termination'],earliest_recorded_appointment_date=start,interval_basis='appointment_or_recess_to_recorded_termination_not_oath_date',end_status='recorded' if end else 'not_recorded_in_export',source_url=base+'federal-judicial-service.csv',biography_url='https://www.fjc.gov/node/'+r['nid']))
def write(name,data):
 with (root/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
write('article_iii_service_overlapping_2000.csv',out)
u='https://www.ca1.uscourts.gov/opn/aci?page=705';s=fetch('ca1-2000-index.html',u).decode(); opinions=[]
for tr in re.findall(r'<tr[^>]*>(.*?)</tr>',s,re.S):
 tds=re.findall(r'<td[^>]*>(.*?)</td>',tr,re.S)
 if len(tds)!=4:continue
 clean=lambda x:html.unescape(re.sub('<[^>]+>',' ',x)).strip()
 urls=re.findall(r'href="([^"]+\.pdf)"',tds[1]); dates=re.findall(r'\d{4}/\d{2}/\d{2}',tds[0])
 if not urls or not dates:continue
 opinions.append(dict(court='U.S. Court of Appeals for the First Circuit',decision_date=dates[0].replace('/','-'),opinion_id=clean(tds[1]),docket_number=clean(tds[2]),title_and_origin=clean(tds[3]),opinion_url=html.unescape(urls[0]),index_url=u,coverage='one_verified_archive_page_not_census',positions_coded='false'))
write('ca1_2000_archive_sample.csv',opinions)
# Preserve separate docket entries; download each of first three distinct opinions once.
urls=list(dict.fromkeys(x['opinion_url'] for x in opinions))[:3]
for i,url in enumerate(urls):
 name=f'ca1-2000-opinion-{i+1}.pdf';fetch(name,url);subprocess.run(['pdftotext','-layout',str(src/name),str(src/name.replace('.pdf','.txt'))],check=True)
qa=dict(service_source_rows=len(rows),service_rows_overlapping_target=len(out),unique_judges=len(set(r['fjc_nid'] for r in out)),starts_before_2000=sum(r['earliest_recorded_appointment_date']<'2000-01-01' for r in out),unknown_start_rows=len(unknown),archive_docket_rows=len(opinions),archive_distinct_pdf_links=len(set(r['opinion_url'] for r in opinions)),pdfs_retrieved=len(urls),target_start='2000-01-01',all_federal_rulings_coverage='not_established',non_article_iii_personnel_coverage='not_established')
assert len({(r['fjc_nid'],r['service_sequence']) for r in out})==len(out)
assert all(not r['termination_date'] or r['termination_date']>='2000-01-01' for r in out)
assert all(r['decision_date'].startswith('2000-') for r in opinions)
(root/'qa.json').write_text(json.dumps(qa,indent=2));(root/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(qa,indent=2))
