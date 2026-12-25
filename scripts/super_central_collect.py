"""Single central collector for official supermarket price files (collection only).

Runs on a computer in Israel. For every branch in the central registry it uses
the SAME listing code that each city pipeline already uses, picks the same files
the city pipeline would apply (latest PriceFull, newer Price deltas, latest
PromoFull), downloads each file once, and writes a bundle:

  bundle/manifest.json   per-branch status and file list, per-chain status
  bundle/files/<name>    the official files as published (no changes)

It does not parse prices, merge, publish or touch any site. Processing happens
later in GitHub with the existing city pipelines (super_central_offline.py).

Isolation: each retailer directory is fetched once per run and a failure is
recorded for that retailer only; every other retailer continues.
"""
from pathlib import Path
from datetime import datetime,timedelta
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
import hashlib,importlib.util,json,os,re,sys,threading,zipfile

# In the Windows EXE the reviewed scripts are shipped as files under _MEIPASS/scripts.
ROOT=Path(getattr(sys,'_MEIPASS','') or Path(__file__).resolve().parents[1])
SCRIPTS=ROOT/'scripts'
if str(SCRIPTS) not in sys.path:sys.path.insert(0,str(SCRIPTS))
VERSION='1.0.0'
CITY_MODULES={'YAVNE':'refresh_yavne_super_prices','KGAT':'refresh_kgat_super_prices','RISHON':'refresh_rishon_super_prices',
 'HOLON':'refresh_holon_super_prices','BATYAM':'refresh_batyam_super_prices','TLV':'refresh_tlv_super_prices'}
MAX_FILE=30_000_000
from super_central_registry import SOURCE_HOSTS,validate as validate_registry

def download_host_allowed(chain,host):
 if host in SOURCE_HOSTS:return True
 if host=='hazihinamprod01.blob.core.windows.net':return chain=='חצי חינם'
 # Shufersal links point to its public blob storage; the existing collector
 # accepts any https link from the official Shufersal page.
 return chain=='שופרסל' and (host.endswith('.blob.core.windows.net') or host.endswith('.shufersal.co.il'))

def _load(path,name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

class Sources:
 """One collector module per city, all sharing one retailer-directory cache."""
 def __init__(self):
  self.base=_load(SCRIPTS/'refresh_super_prices.py','central_base')
  self.by_city={'ASHDOD':self.base}
  for city,name in CITY_MODULES.items():
   mod=_load(SCRIPTS/f'{name}.py','central_'+name)
   self.by_city[city]=mod.collector()
  for c in self.by_city.values():
   for attr in ('_listing_cache','_listing_failures','_listing_locks','_listing_guard'):setattr(c,attr,getattr(self.base,attr))
 def module(self,city):return self.by_city[city]

def select(c,entries,b,now):
 """Same choice of files as refresh_super_prices.refresh_branch."""
 fulls=c.matching(entries,b,'PriceFull')
 if not fulls:return None,'No full price file in official listing',[]
 full=fulls[-1];stamp=c.filetime(full['name']);date=datetime.strptime(stamp[:8],'%Y%m%d').date()
 if date>now.date() or date<now.date()-timedelta(days=2):return None,'Publication outside freshness window',[full]
 deltas=[x for x in c.matching(entries,b,'Price') if c.filetime(x['name'])>stamp]
 promos=c.matching(entries,b,'PromoFull')[-1:]
 return [full]+deltas+promos,None,[]

def evidence(ex):
 import requests
 out={'error':str(ex) if isinstance(ex,ValueError) else type(ex).__name__}
 if isinstance(ex,requests.exceptions.RequestException):
  if ex.response is not None:out['http_status']=ex.response.status_code
  if ex.request is not None:out['host']=urlparse(ex.request.url).hostname
 return out

def check_identity(raw,b):
 import gzip
 head=gzip.GzipFile(fileobj=__import__('io').BytesIO(raw)).read(65536) if raw[:2]==b'\x1f\x8b' else raw[:65536]
 text=head.decode('utf-8','ignore');ids={}
 for key in ('ChainId','StoreId'):
  m=re.search(rf'<{key}>\s*(\d+)\s*</{key}>',text,re.I)
  if m:ids[key]=m[1]
 if 'ChainId' in ids and ids['ChainId']!=b['chain_id']:raise ValueError('Branch identity mismatch')
 if 'StoreId' in ids and int(ids['StoreId'])!=int(b['store_id']):raise ValueError('Branch identity mismatch')

def collect(registry,out,cache,cities=None,now=None,log=print,workers=4):
 """Collect into out/ (manifest + files). cache: folder of files already downloaded today."""
 validate_registry(registry)
 now=now or datetime.now(__import__('zoneinfo').ZoneInfo('Asia/Jerusalem'))
 out=Path(out);files=out/'files';files.mkdir(parents=True,exist_ok=True);cache=Path(cache);cache.mkdir(parents=True,exist_ok=True)
 src=Sources();lock=threading.Lock();downloads={}
 branches=[b for b in registry['branches'] if not cities or b['city_key'] in cities]
 def fetch(c,s,e,b):
  name=e['name']
  if not re.fullmatch(r'[A-Za-z0-9._-]{8,120}',name):raise ValueError('Unexpected file name')
  host=urlparse(e['url']).hostname
  if urlparse(e['url']).scheme!='https' or not download_host_allowed(b['chain'],host):raise ValueError('Unreviewed download host')
  with lock:
   first=name not in downloads
   ev=downloads.setdefault(name,threading.Event())
  if not first:
   ev.wait(600)
   if not (files/name).exists():raise ValueError('Shared download failed')
  else:
   try:
    target=files/name;cached=cache/name
    if cached.exists() and cached.stat().st_size>0:raw=cached.read_bytes()
    else:
     raw=c.request(s,e['url']).content
     if len(raw)>MAX_FILE:raise ValueError('Oversized source')
     if b'<!DOCTYPE' in raw[:4096].upper():raise ValueError('Unsafe XML')
     tmp=cached.with_suffix('.part');tmp.write_bytes(raw);os.replace(tmp,cached)
    target.write_bytes(raw)
   finally:ev.set()
  raw=(files/name).read_bytes();check_identity(raw,b)
  return {'name':name,'file':'files/'+name,'sha256':hashlib.sha256(raw).hexdigest(),'size':len(raw)}
 def one(b):
  c=src.module(b['city_key']);rec={'id':b['id'],'city_key':b['city_key'],'chain':b['chain']}
  try:
   s,entries=c.listing(b)
   chosen,problem,listed=select(c,entries,b,now)
   if problem:
    rec.update(status='no_current_file',error=problem,entries=[{'name':e['name']} for e in listed])
   else:
    rec['entries']=[fetch(c,s,e,b) for e in chosen];rec['status']='collected'
  except Exception as ex:rec.update(status='failed',**evidence(ex))
  log(f"{b['city_key']} {b['id']} {rec['status']} {rec.get('error','')}".strip())
  return rec
 with ThreadPoolExecutor(max_workers=workers) as pool:records=list(pool.map(one,branches))
 chains={}
 for r in records:
  ch=chains.setdefault(r['chain'],{'branches':0,'collected':0,'errors':{}})
  ch['branches']+=1;ch['collected']+=r['status']=='collected'
  if r['status']!='collected':
   key=r.get('error','')+(f" HTTP {r['http_status']}" if r.get('http_status') else '')+(f" {r['host']}" if r.get('host') else '')
   ch['errors'][key]=ch['errors'].get(key,0)+1
 for ch in chains.values():ch['status']='ok' if ch['collected']==ch['branches'] else 'partial' if ch['collected'] else 'failed'
 cities_summary={}
 for r in records:
  cs=cities_summary.setdefault(r['city_key'],{'branches':0,'collected':0});cs['branches']+=1;cs['collected']+=r['status']=='collected'
 used={e['name'] for r in records for e in r.get('entries',[]) if e.get('file')}
 for f in files.iterdir():
  if f.name not in used:f.unlink()
 manifest={'schema':1,'collector_version':VERSION,'collected_at':now.isoformat(),'finished_at':datetime.now(now.tzinfo).isoformat(),
  'registry_branch_count':len(branches),'cities':cities_summary,'chains':chains,'branches':records,
  'files':{n:hashlib.sha256((files/n).read_bytes()).hexdigest() for n in sorted(used)}}
 (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
 return manifest

PUBLIC_NAME=re.compile(r'(?:PriceFull|Price|PromoFull)\d{13}[A-Za-z0-9._-]*')
def privacy_check(out):
 """The intake repository is public. Only official price files (public by law)
 and branch statuses may leave the PC: no URLs, query strings, cookies, tokens,
 user names or local paths."""
 text=(Path(out)/'manifest.json').read_text(encoding='utf-8')
 local=[v for v in (os.environ.get('USERNAME'),os.environ.get('COMPUTERNAME')) if v and len(v)>=4]
 for bad in ['http://','https://','?','token','cookie','csrf','password','github_pat','\\Users','/home/']+local:
  if bad.lower() in text.lower():raise ValueError('Manifest contains data that must not be published: '+('local name' if bad in local else bad))
 for f in (Path(out)/'files').iterdir():
  if not PUBLIC_NAME.fullmatch(f.name):raise ValueError('Unexpected file in bundle: '+f.name)

def pack(out,zip_path):
 out=Path(out);zip_path=Path(zip_path);privacy_check(out)
 with zipfile.ZipFile(zip_path,'w',compression=zipfile.ZIP_STORED) as z:
  z.write(out/'manifest.json','manifest.json')
  for f in sorted((out/'files').iterdir()):z.write(f,'files/'+f.name)
 return hashlib.sha256(zip_path.read_bytes()).hexdigest()

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--registry',type=Path,default=ROOT/'scripts/super-central/registry.json');p.add_argument('--out',type=Path,required=True)
 p.add_argument('--cache',type=Path,required=True);p.add_argument('--city',action='append');a=p.parse_args()
 m=collect(json.loads(a.registry.read_text(encoding='utf-8')),a.out,a.cache,a.city)
 print(json.dumps(m['cities'],ensure_ascii=False))
