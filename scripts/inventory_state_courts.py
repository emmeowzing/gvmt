import csv,json,hashlib,urllib.request,urllib.parse,re,datetime,concurrent.futures
from pathlib import Path
from html.parser import HTMLParser
ROOT=Path(__file__).parent
class Links(HTMLParser):
 def __init__(self):super().__init__();self.links=[];self.href=None;self.text='';self.title='';self.intitle=False
 def handle_starttag(self,t,a):
  if t=='a':self.href=dict(a).get('href');self.text=''
  if t=='title':self.intitle=True
 def handle_data(self,d):
  if self.href:self.text+=d
  if self.intitle:self.title+=d
 def handle_endtag(self,t):
  if t=='a' and self.href:self.links.append((self.text.strip(),self.href));self.href=None
  if t=='title':self.intitle=False

def fetch(row):
 state,name,url=row;now=datetime.datetime.now(datetime.timezone.utc).isoformat();r=dict(state=state,state_name=name,seed_url=url,final_url='',checked_at=now,http_status='',page_title='',sha256='',status='unverified',supreme_roster_status='not_collected',appellate_roster_status='not_collected',trial_roster_status='not_collected',vacancy_status='unknown',selection_method_status='not_verified')
 try:
  response=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'PublicJudiciaryResearch/1.0'}),timeout=18);raw=response.read();r.update(final_url=response.url,http_status=response.status,sha256=hashlib.sha256(raw).hexdigest());parser=Links();parser.feed(raw.decode('utf-8',errors='replace'));r['page_title']=parser.title.strip();r['status']='homepage_retrieved_not_roster_verified';(ROOT/'cache').mkdir(exist_ok=True);(ROOT/'cache'/f'{state}.html').write_bytes(raw)
  links=[]
  for text,href in parser.links:
   if re.search(r'judge|justice|supreme|appeal|directory|selection',text+' '+href,re.I):links.append(dict(state=state,label=text,url=urllib.parse.urljoin(response.url,href),discovered_from=response.url,verification='discovered_link_not_yet_verified'))
  return r,links
 except Exception as e:r['status']='fetch_blocked';r['error']=str(e);return r,[]
def main():
 seeds=list(csv.reader((ROOT/'seeds.tsv').open(),delimiter='\t'));result=list(concurrent.futures.ThreadPoolExecutor(max_workers=8).map(fetch,seeds));rows=[r for r,l in result];fields=sorted({k for r in rows for k in r})
 with (ROOT/'state_inventory.csv').open('w',newline='') as f:w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
 links=[x for r,l in result for x in l]
 with (ROOT/'roster_discovery_links.csv').open('w',newline='') as f:w=csv.DictWriter(f,list(links[0]));w.writeheader();w.writerows(links)
 print(json.dumps({'states':len(rows),'retrieved':sum(r['status']=='homepage_retrieved_not_roster_verified' for r in rows),'blocked':sum(r['status']=='fetch_blocked' for r in rows),'links':len(links)}))
if __name__=='__main__':main()
