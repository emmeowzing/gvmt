"""Download public official-roster snapshots with bounded retries; no credentials.
Preserves existing snapshots by hash if source changed. Raw FJC export contains
unused biographical fields: distribute derived professional-field CSVs, not raw files.
"""
import urllib.request,time,hashlib,shutil
from pathlib import Path
R=Path(__file__).resolve().parent
SOURCES={'house-current.xml':'https://clerk.house.gov/xml/lists/MemberData.xml','senate-current.xml':'https://www.senate.gov/general/contact_information/senators_cfm.xml','fjc-service.csv':'https://www.fjc.gov/sites/default/files/history/federal-judicial-service.csv','fjc-judges.csv':'https://www.fjc.gov/sites/default/files/history/judges.csv','fjc-directory.html':'https://www.fjc.gov/history/judges'}
for fn,url in SOURCES.items():
 for attempt in range(4):
  try:
   request=urllib.request.Request(url,headers={'User-Agent':'CivicGraphResearch/0.1'})
   with urllib.request.urlopen(request,timeout=30) as response: data=response.read()
   if not data: raise ValueError('empty source')
   p=R/fn
   if p.exists() and p.read_bytes()!=data:
    dest=R/'history';dest.mkdir(exist_ok=True); old=p.read_bytes();(dest/(hashlib.sha256(old).hexdigest()+'-'+fn)).write_bytes(old)
   p.write_bytes(data);print(fn,len(data));break
  except Exception:
   if attempt==3:raise
   time.sleep(2**attempt)
 time.sleep(.5)
