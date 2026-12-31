"""TLV snapshot isolation and safe bootstrap regressions; no source requests."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import copy,json
import refresh_tlv_super_prices as t
branches=t.reviewed()
N=len(branches)
assert N>=89 and len({b['id'] for b in branches})==N
assert all(b['city']=='תל אביב' for b in branches)
assert t.collector().D==t.SITE/'data'
with TemporaryDirectory() as td:
 d=Path(td)/'data';(d/'offers').mkdir(parents=True)
 product={'id':'123400','offers':[{'branch_id':b['id'],'source_type':'official_file','price':5} for b in branches]}
 cat={'city':'תל אביב-יפו','branches':branches,'product_count':1,'offer_count':N,'rows':[['123400']]}
 def write(c,p):
  (d/'catalog.json').write_text(json.dumps(c),encoding='utf-8')
  (d/'offers/00.json').write_text(json.dumps({'123400':p}),encoding='utf-8')
 write(cat,product);assert t.validate(d)['offer_count']==N
 for kind in ['other_city','unregistered','negative_price','count']:
  c=copy.deepcopy(cat);p=copy.deepcopy(product)
  if kind=='other_city':c['city']='אשדוד'
  if kind=='unregistered':p['offers'][0]['branch_id']='other'
  if kind=='negative_price':p['offers'][0]['price']=-1
  if kind=='count':c['offer_count']=N+1
  write(c,p)
  try:t.validate(d)
  except ValueError:pass
  else:raise AssertionError(kind)
 write(cat,product)
 # Existing verified data is never replaced by re-downloading the original snapshot.
 with patch.object(t,'SITE',d.parent),patch.object(t.requests,'get',side_effect=AssertionError('Unexpected network')):
  assert t.bootstrap()['offer_count']==N
print('PASS: reviewed TLV identities, isolated shared adapter, city/offer/count guards')

# A full source outage must not be recorded as a successful publication.
for stalled in ({}, {'updated_count': 0, 'branch_count': 19}):
 try:t.require_fresh_collection(stalled)
 except SystemExit:pass
 else:raise AssertionError("No updated stores cannot pass the collector CLI")
assert t.require_fresh_collection({'updated_count':1,'branch_count':19}) is None

# Stale offers (last official file older than 14 days) are withheld; fresh ones stay.
from datetime import date
with TemporaryDirectory() as td:
 d=Path(td);(d/'offers').mkdir()
 cat={'branches':[{'id':'old','file_date':'2026-11-09'},{'id':'new','file_date':'2026-12-14'},{'id':'none'}]}
 (d/'catalog.json').write_text(json.dumps(cat),encoding='utf-8')
 (d/'offers/00.json').write_text(json.dumps({'1':{'offers':[{'branch_id':'old','price':1},{'branch_id':'new','price':2}]}}),encoding='utf-8')
 assert t.withhold_stale(d,date(2026,12,14))==['old']
 assert [o['branch_id'] for o in json.loads((d/'offers/00.json').read_text())['1']['offers']]==['new']
print('PASS: stale branch prices are withheld, never shown as current')

# Public view lists only priced branches; the next collection restores every reviewed branch.
with TemporaryDirectory() as td:
 d=Path(td);(d/'offers').mkdir()
 reg=t.reviewed();a,b=reg[0],reg[1]
 (d/'catalog.json').write_text(json.dumps({'city':'תל אביב-יפו','branches':[dict(x,city='תל אביב-יפו') for x in reg]}),encoding='utf-8')
 (d/'prices.json').write_text(json.dumps({}),encoding='utf-8')
 (d/'offers/00.json').write_text(json.dumps({'1':{'offers':[{'branch_id':a['id']}]}}),encoding='utf-8')
 assert t.publish_view(d)==1
 assert [x['id'] for x in json.loads((d/'catalog.json').read_text())['branches']]==[a['id']]
 assert json.loads((d/'prices.json').read_text())['branch_count']==1
 t.restore_all_branches(d)
 assert [x['id'] for x in json.loads((d/'catalog.json').read_text())['branches']]==[x['id'] for x in reg]
print('PASS: public view hides unpriced branches; collection restores all reviewed branches')

# A failed source exceeding the public age limit must not leave its
# cheaper price as the product minimum or an orphan product in search.
with TemporaryDirectory() as td:
 d=Path(td);(d/'offers').mkdir()
 rows=[[k,'product',1,'unit',False,'',1,1,['old'],'package'] for k in ('a00','b00')]
 old={'branch_id':'old','price':1,'eligible_for_basket':True}
 fresh={'branch_id':'fresh','price':5,'eligible_for_basket':True}
 (d/'offers/00.json').write_text(json.dumps({'a00':{'offers':[old,fresh]},'b00':{'offers':[old]}}))
 (d/'prices.json').write_text('{}')
 (d/'catalog.json').write_text(json.dumps({'branches':[{'id':'old','file_date':'2026-12-15'},
             {'id':'fresh','file_date':'2026-12-29'}],'rows':rows}))
 assert t.prune_after_repair(d,date(2026,12,31))==['old']
 cat=json.loads((d/'catalog.json').read_text())
 assert cat['product_count']==cat['offer_count']==1 and cat['rows'][0][6:9]==[5,1,['fresh']]
 assert list(json.loads((d/'offers/00.json').read_text()))==['a00']
print('PASS: stale recovery prices excluded from search and minimum prices')
