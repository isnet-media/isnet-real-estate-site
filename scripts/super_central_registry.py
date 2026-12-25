"""Central branch registry for the single supermarket collector.

Built only from the reviewed per-city registries that the city pipelines already
use, so the collector never invents a branch:
  ASHDOD, YAVNE, KGAT, RISHON, HOLON, BATYAM -> SUPER.<CITY>/data/catalog.json
  TLV -> scripts/super-tlv/branch-registry.json (all reviewed branches)
A new city is added by giving it a reviewed catalog and listing it in CITIES.

  python scripts/super_central_registry.py --write   regenerate the registry
  python scripts/super_central_registry.py --check   fail if it is out of date
"""
from pathlib import Path
from urllib.parse import urlparse
import argparse,json,re,sys

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'scripts/super-central/registry.json'
# Collection order matters only for the first trial: Ashdod first.
CITIES=['ASHDOD','YAVNE','KGAT','RISHON','HOLON','BATYAM','TLV']
FIELDS=('id','chain','chain_id','store_id','source_url','name','city')
# Hosts the collector may contact for listings. Download hosts are checked
# separately in super_central_collect.DOWNLOAD_HOSTS.
SOURCE_HOSTS={'url.publishedprices.co.il','prices.carrefour.co.il','laibcatalog.co.il','prices.shufersal.co.il',
 'supersapir.binaprojects.com','zolvebegadol.binaprojects.com','shuk-hayir.binaprojects.com','superbareket.binaprojects.com','shop.hazi-hinam.co.il'}

def city_branches(city):
 if city=='TLV':return json.loads((ROOT/'scripts/super-tlv/branch-registry.json').read_text(encoding='utf-8'))['branches']
 return json.loads((ROOT/f'SUPER.{city}/data/catalog.json').read_text(encoding='utf-8'))['branches']

def build():
 branches=[];seen=set()
 for city in CITIES:
  for b in city_branches(city):
   row={k:b.get(k) for k in FIELDS};row['city_key']=city
   if b.get('subchain_id'):row['subchain_id']=b['subchain_id']
   branches.append(row)
 validate({'branches':branches})
 return {'schema':1,'cities':CITIES,'branch_count':len(branches),'branches':branches}

def validate(reg):
 seen=set()
 for b in reg['branches']:
  if b['id'] in seen:raise ValueError('Duplicate branch '+b['id'])
  seen.add(b['id'])
  if not re.fullmatch(r'\d{13}',b['chain_id'] or '') or not re.fullmatch(r'\d{1,4}',b['store_id'] or ''):raise ValueError('Bad identity '+b['id'])
  if urlparse(b['source_url']).scheme!='https' or urlparse(b['source_url']).hostname not in SOURCE_HOSTS:raise ValueError('Unreviewed source host for '+b['id'])
  if b.get('city_key') not in CITIES:raise ValueError('Unknown city for '+b['id'])
 return reg

def text(reg):return json.dumps(reg,ensure_ascii=False,indent=1)+'\n'

if __name__=='__main__':
 p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args()
 reg=build()
 if a.write:OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(text(reg),encoding='utf-8');print('registry',reg['branch_count'],'branches')
 elif not OUT.exists() or OUT.read_text(encoding='utf-8')!=text(reg):sys.exit('Central registry differs from the city registries; run --write')
 else:print('registry current',reg['branch_count'])
