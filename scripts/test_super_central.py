"""Offline tests for the central collector and bundle processing. No network."""
from pathlib import Path
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
import gzip,json,sys,tempfile,zipfile
import requests
sys.path.insert(0,str(Path(__file__).resolve().parent))
import super_central_collect as cc,super_central_offline as off,super_central_registry as reg

TZ=ZoneInfo('Asia/Jerusalem');NOW=datetime(2026,12,29,8,0,tzinfo=TZ)
def xml(chain,store,items):
 rows=''.join(f'<Item><ItemCode>{c}</ItemCode><ItemType>1</ItemType><ItemName>p{c}</ItemName><ItemPrice>{p}</ItemPrice></Item>' for c,p in items)
 return gzip.compress(f'<root><ChainId>{chain}</ChainId><StoreId>{store}</StoreId><Items>{rows}</Items></root>'.encode())
B1={'id':'7290055700007-085','chain':'קרפור','chain_id':'7290055700007','store_id':'085','source_url':'https://prices.carrefour.co.il/','name':'a','city':'x','city_key':'TLV'}
B2={'id':'7290058140886-001','chain':'רמי לוי','chain_id':'7290058140886','store_id':'001','source_url':'https://url.publishedprices.co.il/login','name':'b','city':'x','city_key':'TLV'}
B3=dict(B2,id='7290058140886-002',store_id='002',city_key='YAVNE')

# 1. The registry is current and every source host is reviewed.
real=reg.build();assert real['branch_count']==len({b['id'] for b in real['branches']})>=150
try:reg.validate({'branches':[dict(B1,source_url='https://evil.example/')]});raise AssertionError('host accepted')
except ValueError:pass

# 2. Collection with one blocked retailer: others continue, files are downloaded once.
calls={'list':[], 'get':[]}
files={'PriceFull7290058140886-001-202612290300.gz':xml('7290058140886','1',[('7290000000001',5.5)]),
 'PriceFull7290058140886-002-202612290300.gz':xml('7290058140886','2',[('7290000000001',5.9)]),
 'PromoFull7290058140886-001-202612290300.gz':gzip.compress(b'<root><ChainId>7290058140886</ChainId><StoreId>1</StoreId></root>'),
 'PriceFull7290058140886-001-202612200300.gz':b'old'}
def fake_listing(b):
 calls['list'].append(b['chain'])
 if b['chain']=='קרפור':
  r=requests.Response();r.status_code=403;r.request=requests.Request('GET','https://prices.carrefour.co.il/').prepare()
  raise requests.exceptions.HTTPError(response=r,request=r.request)
 return requests.Session(),[{'name':n,'url':'https://url.publishedprices.co.il/file/d/'+n} for n in files]
def fake_request(s,url,**kw):
 calls['get'].append(url);r=requests.Response();r._content=files[url.rsplit('/',1)[1]];r.status_code=200;return r
orig=cc.Sources.__init__
def patched(self):
 orig(self)
 for c in self.by_city.values():c.listing=fake_listing;c.request=fake_request
cc.Sources.__init__=patched
with tempfile.TemporaryDirectory() as td:
 td=Path(td);m=cc.collect({'branches':[B1,B2,B3]},td/'out',td/'cache',now=NOW,log=lambda *_:None)
 st={r['id']:r for r in m['branches']}
 assert st[B1['id']]['status']=='failed' and st[B1['id']]['http_status']==403 and st[B1['id']]['host']=='prices.carrefour.co.il'
 assert st[B2['id']]['status']=='collected' and [e['name'] for e in st[B2['id']]['entries']]==['PriceFull7290058140886-001-202612290300.gz','PromoFull7290058140886-001-202612290300.gz']
 assert st[B3['id']]['status']=='collected' and m['chains']['קרפור']['status']=='failed' and m['chains']['רמי לוי']['status']=='ok'
 assert len(calls['get'])==len(set(calls['get']))==3,'each file is downloaded once'
 assert sorted(m['files'])==sorted(e['name'] for r in (st[B2['id']],st[B3['id']]) for e in r['entries'])
 # A second run the same day reuses the local cache instead of downloading again.
 calls['get'].clear();cc.collect({'branches':[B2,B3]},td/'out2',td/'cache',now=NOW,log=lambda *_:None);assert calls['get']==[]
 # Identity mismatch is refused at collection.
 files['PriceFull7290058140886-002-202612290300.gz']=xml('7290058140886','9',[('1',1)])
 m2=cc.collect({'branches':[B3]},td/'out3',td/'cache3',now=NOW,log=lambda *_:None);assert m2['branches'][0]['error']=='Branch identity mismatch'
 # 3. Bundle round trip and offline replacements.
 m0=(td/'out'/'manifest.json').read_text(encoding='utf-8');(td/'out'/'manifest.json').write_text(m0.replace('"chain"','"url":"https://x/?sig=1","chain"',1),encoding='utf-8')
 try:cc.pack(td/'out',td/'bad.zip');raise AssertionError('url published')
 except ValueError:pass
 (td/'out'/'manifest.json').write_text(m0,encoding='utf-8')
 z=td/'b.zip';cc.pack(td/'out',z);bd=td/'bundle';zipfile.ZipFile(z).extractall(bd)
 b=off.Bundle(bd,now=NOW+timedelta(hours=2))
 _,entries=b.listing(B2);assert [e['name'] for e in entries][0].startswith('PriceFull')
 assert b'<ChainId>7290058140886' in b.xmlbytes(None,entries[0])
 try:b.listing(B1);raise AssertionError('failed source served')
 except ValueError as ex:assert 'HTTP 403' in str(ex)
 try:off.Bundle(bd,now=NOW+timedelta(hours=31));raise AssertionError('stale bundle accepted')
 except SystemExit:pass
 (bd/'files'/entries[0]['name']).write_bytes(b'tampered')
 try:off.Bundle(bd,now=NOW);raise AssertionError('tampered file accepted')
 except SystemExit:pass
# 4. A stale official publication is recorded, not downloaded.
src=cc.Sources.__new__(cc.Sources);base=cc._load(cc.SCRIPTS/'refresh_super_prices.py','t')
chosen,problem,listed=cc.select(base,[{'name':'PriceFull7290058140886-001-202612200300.gz','url':'u'}],B2,NOW)
assert chosen is None and problem=='Publication outside freshness window' and listed

# 5. Intake: first upload creates README and release, keeps only the newest bundles.
import super_central_intake as si
class R:
 def __init__(self,code,body=None,content=b''):self.status_code=code;self._b=body;self.content=content;self.text=json.dumps(body)
 def json(self):return self._b
 def raise_for_status(self):pass
class GH:
 def __init__(self):self.headers={};self.rel=None;self.readme=False;self.blobs={};self.n=0;self.log=[]
 def get(self,url,**k):
  if url.endswith('/download/latest.json'):return R(200,json.loads(self.blobs['latest.json']))
  if '/download/' in url:return R(200,None,self.blobs[url.rsplit('/',1)[1]])
  return R(200,{})
 def request(self,method,url,**k):
  self.log.append((method,url.split('?')[0]))
  if url.endswith('/releases/tags/bundles'):return R(200,self.rel) if self.rel else R(404,{})
  if url.endswith('/contents/README.md'):
   if method=='PUT':self.readme=True;return R(201,{})
   return R(200,{}) if self.readme else R(404,{})
  if method=='POST' and url.endswith('/releases'):
   assert self.readme;self.rel={'upload_url':'https://uploads.example/assets{?name}','assets':[]};return R(201,self.rel)
  if method=='POST':
   self.n+=1;name=k['params']['name'];a={'id':self.n,'name':name,'size':len(k['data']),'browser_download_url':'https://dl/download/'+name}
   self.blobs[name]=k['data'];self.rel['assets'].append(a);return R(201,a)
  if method=='DELETE':
   i=int(url.rsplit('/',1)[1]);self.rel['assets']=[a for a in self.rel['assets'] if a['id']!=i];return R(204,{})
  raise AssertionError(url)
with tempfile.TemporaryDirectory() as td:
 td=Path(td);gh=GH();it=si.Intake('t',session=gh)
 man={'collected_at':NOW.isoformat(),'finished_at':NOW.isoformat(),'collector_version':'1','cities':{'ASHDOD':{'branches':1,'collected':1}},'chains':{'x':{'status':'ok','collected':1,'branches':1,'errors':{}}}}
 for day in range(1,10):
  z=td/f'bundle-202612{day:02d}-0735-all.zip';z.write_bytes(b'zip%d'%day);latest=it.publish(z,man)
 names=sorted(a['name'] for a in gh.rel['assets'])
 assert names.count('latest.json')==1 and len([n for n in names if n.startswith('bundle-')])==si.KEEP and 'bundle-20261209-0735-all.zip' in names and 'bundle-20261201-0735-all.zip' not in names
 got=si.Intake(session=gh).download(td/'dl.zip');assert got['bundle']=='bundle-20261209-0735-all.zip' and (td/'dl.zip').read_bytes()==b'zip9'
 gh.blobs['bundle-20261209-0735-all.zip']=b'changed'
 try:si.Intake(session=gh).download(td/'dl.zip');raise AssertionError('tampered bundle accepted')
 except RuntimeError:pass
print('central collector tests passed')
