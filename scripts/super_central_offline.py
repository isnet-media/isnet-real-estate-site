"""Run an existing city pipeline on a collector bundle instead of the network.

Only two functions of the existing collector are replaced: the retailer listing
and the file download. Every check, merge, rollback guard, promotion build and
retained-previous rule of the city pipeline runs unchanged.

  python scripts/super_central_offline.py --bundle DIR --city HOLON --raw-dir TMP

A bundle older than MAX_AGE_HOURS is refused, so old files are never processed
as a fresh collection. A branch that failed at the collector keeps its last
verified snapshot, exactly as a failed network request does today.
"""
from pathlib import Path
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
import argparse,gzip,hashlib,importlib,json,re,sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
TZ=ZoneInfo('Asia/Jerusalem');MAX_AGE_HOURS=30
MODULES={'ASHDOD':'refresh_super_prices','YAVNE':'refresh_yavne_super_prices','KGAT':'refresh_kgat_super_prices','RISHON':'refresh_rishon_super_prices',
 'HOLON':'refresh_holon_super_prices','BATYAM':'refresh_batyam_super_prices','TLV':'refresh_tlv_super_prices'}

class Bundle:
 def __init__(self,folder,now=None):
  self.dir=Path(folder);self.m=json.loads((self.dir/'manifest.json').read_text(encoding='utf-8'))
  if self.m.get('schema')!=1:raise SystemExit('Unknown bundle schema')
  age=(now or datetime.now(TZ))-datetime.fromisoformat(self.m['collected_at'])
  if age>timedelta(hours=MAX_AGE_HOURS) or age<timedelta(minutes=-10):raise SystemExit(f'Bundle collected at {self.m["collected_at"]} is not current; refusing to process it as new data')
  for name,digest in self.m['files'].items():
   if not re.fullmatch(r'[A-Za-z0-9._-]{8,120}',name):raise SystemExit('Unexpected file name in bundle')
   if hashlib.sha256((self.dir/'files'/name).read_bytes()).hexdigest()!=digest:raise SystemExit('Bundle file hash mismatch: '+name)
  self.branches={r['id']:r for r in self.m['branches']}
 def listing(self,b):
  r=self.branches.get(b['id'])
  if r is None:raise ValueError('Branch not in collection bundle')
  if r['status']=='failed':
   detail=' '.join(str(x) for x in (r.get('error'),r.get('http_status') and f"HTTP {r['http_status']}",r.get('host')) if x)
   raise ValueError('Source unavailable at collector: '+detail)
  return None,[{'name':e['name'],'url':'bundle:'+e['name']} for e in r.get('entries',[])]
 def xmlbytes(self,s,e):
  name=e['name']
  if name not in self.m['files']:raise ValueError('File not collected: '+name)
  raw=(self.dir/'files'/name).read_bytes()
  if len(raw)>30_000_000:raise ValueError('Oversized source')
  xml=gzip.decompress(raw) if raw[:2]==b'\x1f\x8b' else raw
  if len(xml)>120_000_000 or b'<!DOCTYPE' in xml.upper():raise ValueError('Unsafe or oversized XML')
  return xml

def attach(c,bundle):
 c.listing=bundle.listing;c.xmlbytes=bundle.xmlbytes;return c

def run(city,bundle,raw_dir):
 m=importlib.import_module(MODULES[city])
 if city=='ASHDOD':
  import import_super_shufersal;import_super_shufersal.build()
  attach(m,bundle);return m.run(raw_dir)
 original=m.collector
 m.collector=lambda:attach(original(),bundle)
 report=m.run(raw_dir)
 if city=='TLV':m.require_fresh_collection(report)
 return report

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--city',choices=sorted(MODULES),required=True);p.add_argument('--raw-dir',type=Path,required=True)
 a=p.parse_args();r=run(a.city,Bundle(a.bundle),a.raw_dir)
 print(a.city,'updated',r['updated_count'],'of',r['branch_count'])
