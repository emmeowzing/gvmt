"""Inventory public Open States session listings without bypassing authentication."""
import argparse,csv,hashlib,json,re,urllib.request
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
URL='https://open.pluralpolicy.com/data/session-csv/'
class Index(HTMLParser):
 def __init__(self):
  super().__init__();self.heading=False;self.li=False;self.ht=[];self.lt=[];self.region='';self.href='';self.rows=[]
 def handle_starttag(self,tag,attrs):
  if tag=='h2':self.heading=True;self.ht=[]
  if tag=='li':self.li=True;self.lt=[];self.href=''
  if tag=='a' and self.li:self.href=dict(attrs).get('href','')
 def handle_data(self,s):
  if self.heading:self.ht.append(s)
  if self.li:self.lt.append(s)
 def handle_endtag(self,tag):
  if tag=='h2':self.heading=False;self.region=' '.join(''.join(self.ht).split())
  if tag=='li' and self.li:
   self.li=False;t=' '.join(''.join(self.lt).split());m=re.fullmatch(r'(.*?) \(updated (\d{4}-\d{2}-\d{2})\)',t)
   if m:self.rows.append(dict(jurisdiction=self.region,session_label=m[1],listed_updated=m[2],href=self.href,access='login_required' if '/accounts/login/' in self.href else 'direct_link',source_url=URL))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--fetch',action='store_true');ap.add_argument('--output',type=Path,default=Path(__file__).parent);a=ap.parse_args();a.output.mkdir(parents=True,exist_ok=True);p=a.output/'index.html'
 if a.fetch:
  with urllib.request.urlopen(URL,timeout=60) as r:p.write_bytes(r.read(2_000_000))
 parser=Index();parser.feed(p.read_text());rows=sorted(parser.rows,key=lambda r:(r['jurisdiction'],r['session_label']))
 with (a.output/'session_index.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=['jurisdiction','session_label','listed_updated','href','access','source_url']);w.writeheader();w.writerows(rows)
 by=Counter(r['jurisdiction'] for r in rows);nonstates={'District of Columbia','Puerto Rico','United States'}
 manifest=dict(source_url=URL,index_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),session_listings=len(rows),jurisdictions=len(by),states=len(set(by)-nonstates),sessions_by_jurisdiction=dict(sorted(by.items())),access_counts=dict(Counter(r['access'] for r in rows)),listed_update_range=[min(r['listed_updated'] for r in rows),max(r['listed_updated'] for r in rows)],download_attempts=0,downloaded_archives=0,archive_bytes=0,archive_sizes='unknown: index does not expose sizes or archive URLs when signed out',analytical_rows=0,blocker='All observed session links require account login. No authentication attempted; no archive URL guessed.',historical_scope='Public index inventory only. Session label years and update dates do not verify archive completeness.')
 (a.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest,indent=2))
if __name__=='__main__':main()
