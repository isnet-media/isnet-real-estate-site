"""TLV adapter for the established ISNET official-feed collector."""
from pathlib import Path
import argparse,json,math,re,shutil,tempfile
from concurrent.futures import ThreadPoolExecutor
import requests
from super_city_runtime import ROOT,load
SITE=ROOT/'SUPER.TLV'; REGISTRY=ROOT/'scripts/super-tlv/branch-registry.json'
def reviewed():
 branches=json.loads(REGISTRY.read_text(encoding='utf-8'))['branches']
 ids=[b['id'] for b in branches]
 if len(ids)!=len(set(ids)) or not branches:raise ValueError('Invalid TLV registry')
 if any(b.get('city') not in ('תל אביב','תל אביב-יפו') or not b.get('identity_source') or not b.get('source_url') for b in branches):raise ValueError('Unverified TLV branch')
 return branches
def collector():return load('refresh_super_prices','TLV')
def validate(data):
 cat=json.loads((data/'catalog.json').read_text(encoding='utf-8'))
 registered={b['id'] for b in reviewed()}
 state=data/'branch-state.json'
 if state.exists() and {b['id'] for b in json.loads(state.read_text(encoding='utf-8'))['branches']}!=registered:raise ValueError('Branch state differs from the reviewed registry')
 # The public catalog lists only branches with verified current prices; all others stay in branch-state.json.
 expected={b['id'] for b in cat['branches']}
 if cat.get('city') not in ('תל אביב','תל אביב-יפו') or not expected or not expected<=registered:raise ValueError('Cross-city or unregistered branches')
 if any(b.get('city') not in ('תל אביב','תל אביב-יפו') for b in cat['branches']):raise ValueError('Wrong branch locality')
 if len(cat['rows'])!=cat['product_count']:raise ValueError('Catalog count mismatch')
 seen=set();offers=0
 for f in (data/'offers').glob('*.json'):
  for pid,p in json.loads(f.read_text(encoding='utf-8')).items():
   if pid in seen or str(pid)[-2:]!=f.stem:raise ValueError('Duplicate or misplaced product')
   seen.add(pid)
   for o in p['offers']:
    price=o.get('price')
    if o.get('branch_id') not in expected or o.get('source_type')!='official_file' or not isinstance(price,(int,float)) or not math.isfinite(price) or not 0<price<=100000:raise ValueError('Invalid TLV offer')
    offers+=1
 if seen!={r[0] for r in cat['rows']} or offers!=cat['offer_count']:raise ValueError('Offer count mismatch')
 return cat
def bootstrap():
 data=SITE/'data'
 if (data/'catalog.json').exists():return validate(data)
 # Only bootstrap the known existing public snapshot; subsequent runs use committed data.
 with tempfile.TemporaryDirectory(prefix='tlv-bootstrap-') as td:
  stage=Path(td);(stage/'offers').mkdir()
  def get(path):
   if not re.fullmatch(r'(?:catalog|prices|refresh-status|source-status|city-basket|smart-shopping|deals)\.json|offers/[0-9]{2}\.json',path):raise ValueError('Unexpected bootstrap path')
   r=requests.get('https://tlvnet.com/super/data/'+path,timeout=(15,45));r.raise_for_status()
   if not r.url.startswith('https://tlvnet.com/super/data/'):raise ValueError('Unexpected bootstrap redirect')
   obj=r.json();(stage/path).write_text(json.dumps(obj,ensure_ascii=False)+'\n',encoding='utf-8');return obj
  cat=get('catalog.json')
  if cat.get('city') not in ('תל אביב','תל אביב-יפו') or {b['id'] for b in cat.get('branches',[])}!={b['id'] for b in reviewed()}:raise ValueError('Untrusted bootstrap identity')
  paths=['prices.json','refresh-status.json','source-status.json','city-basket.json','smart-shopping.json','deals.json']+['offers/'+s+'.json' for s in sorted({str(r[0])[-2:] for r in cat['rows']})]
  with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(get,paths))
  validate(stage)
  data.mkdir(parents=True,exist_ok=True);shutil.copytree(stage,data,dirs_exist_ok=True)
 return validate(data)
STALE_DAYS=14
def withhold_stale(data,today):
 # Publisher rule: old prices are never shown as current. Offers from a branch whose last
 # verified official file is older than STALE_DAYS are withheld before collection; a branch
 # that refreshes in this run returns with fresh prices only.
 from datetime import timedelta
 cutoff=(today-timedelta(days=STALE_DAYS)).isoformat()
 cat=json.loads((data/'catalog.json').read_text(encoding='utf-8'))
 stale={b['id'] for b in cat['branches'] if b.get('file_date') and b['file_date']<cutoff}
 if not stale:return []
 for f in (data/'offers').glob('*.json'):
  shard=json.loads(f.read_text(encoding='utf-8'))
  for p in shard.values():p['offers']=[o for o in p['offers'] if o.get('branch_id') not in stale]
  f.write_text(json.dumps(shard,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 return sorted(stale)
def prune_after_repair(data,today):
 # Focused recovery, unlike the full run, may retain old offers for a failed
 # source. Recompute affected minima and counts before selecting public stores.
 stale=withhold_stale(data,today)
 if not stale:return []
 catalog=json.loads((data/'catalog.json').read_text())
 rows={r[0]:r for r in catalog['rows']}
 for path in (data/'offers').glob('*.json'):
  shard=json.loads(path.read_text())
  for pid,product in list(shard.items()):
   offers=product['offers']
   if not offers:
    del shard[pid]
    del rows[pid]
    continue
   row=rows[pid]
   row[6]=min((o['price'] for o in offers if o.get('eligible_for_basket') and o['price']>0),default=None)
   row[7]=len(offers)
   row[8]=[o['branch_id'] for o in offers]
  path.write_text(json.dumps(shard,ensure_ascii=False,separators=(',',':'))+'\n')
 catalog['rows']=list(rows.values())
 prices=json.loads((data/'prices.json').read_text())
 for blob in (catalog,prices):
  blob.update(product_count=len(rows),offer_count=sum(r[7] for r in rows.values()),coverage_complete=False)
 for name,blob in [('catalog',catalog),('prices',prices)]:
  (data/(name+'.json')).write_text(json.dumps(blob,ensure_ascii=False,separators=(',',':'))+'\n')
 return stale

STATE_FILE='branch-state.json'
def restore_all_branches(data):
 # Collection always covers every reviewed branch, including ones not shown publicly.
 cat=json.loads((data/'catalog.json').read_text(encoding='utf-8'))
 state=data/STATE_FILE
 known={b['id']:b for b in (json.loads(state.read_text(encoding='utf-8'))['branches'] if state.exists() else [])}
 known.update({b['id']:b for b in cat['branches']})
 cat['branches']=[known.get(r['id']) or dict(r,city='תל אביב-יפו',product_count=0,files_applied=[]) for r in reviewed()]
 (data/'catalog.json').write_text(json.dumps(cat,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
def publish_view(data):
 # Keep the full branch state privately; publish only branches that have verified current offers.
 cat=json.loads((data/'catalog.json').read_text(encoding='utf-8'))
 (data/STATE_FILE).write_text(json.dumps({'branches':cat['branches']},ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 priced=set()
 for f in (data/'offers').glob('*.json'):
  for p in json.loads(f.read_text(encoding='utf-8')).values():priced.update(o['branch_id'] for o in p['offers'])
 public=[b for b in cat['branches'] if b['id'] in priced]
 cat['branches']=public;cat['registered_branch_count']=len(reviewed())
 (data/'catalog.json').write_text(json.dumps(cat,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 prices=json.loads((data/'prices.json').read_text(encoding='utf-8'))
 import collections
 prices.update(branches=public,branch_count=len(public),chains=dict(collections.Counter(b['chain'] for b in public)),registered_branch_count=len(reviewed()))
 (data/'prices.json').write_text(json.dumps(prices,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 return len(public)
def run(raw_dir):
 bootstrap();c=collector();deals=load('build_super_deals','TLV')
 restore_all_branches(c.D)
 from datetime import datetime
 withheld=withhold_stale(c.D,datetime.now(c.TZ).date())
 import build_super_deals
 original=build_super_deals.build;build_super_deals.build=lambda folder:deals.build(folder,minimum_chains=2)
 try:report=c.run(raw_dir)
 finally:build_super_deals.build=original
 # Registered branches and full city coverage are distinct. Legacy identifiers stay pending.
 status=json.loads((c.D/'source-status.json').read_text(encoding='utf-8'));status.pop('connection_notes',None);c.write(c.D/'source-status.json',status)
 fresh={r['branch_id'] for r in report['branches'] if r.get('status')=='updated'}
 report['withheld_stale_branches']=[i for i in withheld if i not in fresh]
 report['registered_branch_count']=len(reviewed());report['pending_branch_count']=len(status.get('pending',[]));report['coverage_note']=f'{len(reviewed())} reviewed physical branches from official Stores files; branches without a fresh official file keep their last verified date'
 for name in ('catalog.json','prices.json'):
  value=json.loads((c.D/name).read_text(encoding='utf-8'));value['coverage_complete']=False;c.write(c.D/name,value)
 deals=json.loads((c.D/'deals.json').read_text(encoding='utf-8'));deals['city']='תל אביב-יפו';c.write(c.D/'deals.json',deals)
 c.write(c.D/'refresh-status.json',report);report['published_branch_count']=publish_view(c.D);c.write(c.D/'refresh-status.json',report);validate(c.D);return report
def require_fresh_collection(report):
 if report.get('updated_count',0) <= 0:
  raise SystemExit('TLV price refresh reached no branches; retaining the last verified public snapshot')

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--raw-dir',type=Path);p.add_argument('--bootstrap-only',action='store_true');a=p.parse_args()
 if a.bootstrap_only:bootstrap()
 elif a.raw_dir:require_fresh_collection(run(a.raw_dir))
 else:p.error('--raw-dir is required for collection')
