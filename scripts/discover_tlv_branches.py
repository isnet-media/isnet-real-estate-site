"""Read-only discovery of Tel Aviv-Yafo branches from official Stores files.
Reads only the chains whose official feeds already work in the shared collector.
Writes candidates for review; never changes the registry, prices or the site."""
from pathlib import Path
import gzip,hashlib,json,re,sys
import xml.etree.ElementTree as ET
from urllib.parse import urlparse,unquote
from bs4 import BeautifulSoup
sys.path.insert(0,str(Path(__file__).resolve().parent))
import refresh_super_prices as c

import os
CITY_RE=os.environ.get('CITY_RE',r'תל[\s\-־]*אביב|^ת"?א$|^ת״א$|יפו|^5000$')
TLV=re.compile(CITY_RE)
CHAINS={'שופרסל':'7290027600007','רמי לוי':'7290058140886','יוחננוף':'7290803800003','אושר עד':'7290103152017',
        'טיב טעם':'7290873255550','קשת טעמים':'7290785400000','פרשמרקט':'7290876100000'}

def stores_entries(chain):
 s=c.session()
 if chain=='שופרסל':
  html=c.request(s,'https://prices.shufersal.co.il/FileObject/UpdateCategory',params={'catID':5,'storeId':0}).text
  return s,[{'name':unquote(urlparse(a['href']).path.split('/')[-1]),'url':a['href']} for a in BeautifulSoup(html,'html.parser').select('a[href]') if a['href'].startswith('https://')]
 r=c.request(s,c.PUBLIC+'/login');token=BeautifulSoup(r.text,'html.parser').find('meta',attrs={'name':'csrftoken'})['content']
 r=c.request(s,c.PUBLIC+'/login/user',method='POST',data={'username':c.ACCOUNTS[chain],'password':'','csrftoken':token})
 token=BeautifulSoup(r.text,'html.parser').find('meta',attrs={'name':'csrftoken'})['content']
 j=c.request(s,c.PUBLIC+'/file/json/dir',method='POST',data={'csrftoken':token,'sEcho':1,'iDisplayStart':0,'iDisplayLength':100000,'sSearch':'','cd':'/'},headers={'X-CSRFToken':token,'Referer':c.PUBLIC+'/file'}).json()
 return s,[{'name':x['name'],'url':c.PUBLIC+'/file/d/'+x['name']} for x in j.get('aaData',[])]

def field(n,*keys):
 for k in keys:
  v=c.field(n,k)
  if v:return v
 return ''

def discover(chain):
 s,entries=stores_entries(chain)
 def stamp(e):
  try:return c.filetime(e['name'])
  except ValueError:
   m=re.search(r'(\d{12,14})',e['name']);return m[1] if m else '0'
 stores=sorted([e for e in entries if re.match(r'^Stores',e['name'],re.I)],key=stamp)
 if not stores:return {'chain':chain,'error':'no Stores file','branches':[]}
 e=stores[-1];raw=c.request(s,e['url']).content
 xml=gzip.decompress(raw) if raw[:2]==b'\x1f\x8b' else raw
 if b'<!DOCTYPE' in xml.upper():raise ValueError('Unsafe XML')
 sha=hashlib.sha256(xml).hexdigest();root=ET.fromstring(xml);out=[]
 chain_id=field(root,'ChainId','ChainID') or CHAINS[chain]
 for n in root.iter():
  if n.tag.split('}')[-1].casefold()!='store':continue
  city=field(n,'City');sid=field(n,'StoreId','StoreID')
  if not sid or not TLV.search(city.strip()):continue
  out.append({'id':f'{chain_id}-{int(sid):03d}','chain':chain,'chain_id':chain_id,'store_id':f'{int(sid):03d}',
   'name':field(n,'StoreName'),'address':field(n,'Address'),'city_raw':city,'store_type':field(n,'StoreType'),
   'identity_source':e['name'],'identity_sha256':sha,'file_date':stamp(e)[:8]})
 return {'chain':chain,'stores_file':e['name'],'branches':out}

if __name__=='__main__':
 res=[]
 for ch in (sys.argv[2:] or CHAINS):
  try:res.append(discover(ch))
  except Exception as ex:res.append({'chain':ch,'error':f'{type(ex).__name__}: {ex}'[:300],'branches':[]})
 Path(sys.argv[1]).write_text(json.dumps(res,ensure_ascii=False,indent=1),encoding='utf-8')
 for r in res:print(r['chain'],r.get('stores_file') or r.get('error'),len(r['branches']))
