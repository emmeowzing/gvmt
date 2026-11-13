"""Exact source-specific parsers; no name or method inference across states."""
from pathlib import Path
import csv,re,html,hashlib,datetime,urllib.parse
from inventory import Links
P=Path(__file__).parent
rows=[]
def add(st,name,role,court,url,path,service='',date=''):
 name=' '.join(html.unescape(name).split());rows.append(dict(person_id='state-judge:'+st.lower()+':'+hashlib.sha256((name+'|'+court).encode()).hexdigest()[:16],state=st,name=name,role=role,court=court,court_tier='highest',service_event=service,service_date=date,selection_method='not_yet_verified',source_url=url,source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),retrieved_at=datetime.datetime.fromtimestamp(path.stat().st_mtime,datetime.timezone.utc).isoformat(),source_as_of='not_explicit',status='listed_on_current_official_page',vacancy_status='not_independently_verified'))
p=P/'MA-roster.html';s=p.read_text();heads=[html.unescape(re.sub('<[^>]+>','',x)).strip() for x in re.findall(r'<h[1234][^>]*>(.*?)</h[1234]>',s,re.S)]
for i,h in enumerate(heads):
 if h.startswith(('Chief Justice ','Justice ')):
  chief=h.startswith('Chief Justice ');name=h.removeprefix('Chief Justice ').removeprefix('Justice ');oath=heads[i+1].removeprefix('Administered Oath ') if i+1<len(heads) and heads[i+1].startswith('Administered Oath ') else '';add('MA',name,'Chief Justice' if chief else 'Justice','Supreme Judicial Court','https://www.mass.gov/info-details/supreme-judicial-court-justices',p,'oath_administered' if oath else '',oath)
p=P/'cache/OH.html';parser=Links();parser.feed(p.read_text(errors='replace'));seen=set()
for name,url in parser.links:
 if re.search(r'/justices-overview/[^/]+/',url) and name and url not in seen:
  seen.add(url);add('OH',name,'Justice (chief designation not parsed)','Supreme Court of Ohio',urllib.parse.urljoin('https://www.supremecourt.ohio.gov/',url),p)
p=P/'IL-roster.html';s=p.read_text();heads=[html.unescape(re.sub('<[^>]+>','',x)).strip() for x in re.findall(r'<h[23][^>]*>(.*?)</h[23]>',s,re.S)]
chief=next(h.removesuffix(', Chief Justice') for h in heads if h.endswith(', Chief Justice'))
for i,h in enumerate(heads):
 if h.startswith('Supreme Court Justice'):
  name=heads[i-1];add('IL',name,'Chief Justice' if name==chief else h,'Illinois Supreme Court','https://www.illinoiscourts.gov/courts/supreme-court/meet-the-justices/',p)
assert len(rows)==21 and len({r['person_id'] for r in rows})==21
with (P/'judges_initial.csv').open('w',newline='') as f:w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
inv=list(csv.DictReader((P/'state_inventory.csv').open()))
for r in inv:
 if r['state'] in ['MA','OH','IL']:r['supreme_roster_status']='7_officially_listed_names_parsed;source_freshness_not_explicit'
with (P/'state_inventory.csv').open('w',newline='') as f:w=csv.DictWriter(f,list(inv[0]));w.writeheader();w.writerows(inv)
print('21 names, 3 independently parsed official highest-court listings')
