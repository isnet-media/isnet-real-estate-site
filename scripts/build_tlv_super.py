"""Build TLV comparison data with the existing shared fixed-quantity builders."""
import json
from refresh_tlv_super_prices import SITE,validate
from super_city_runtime import load
def build():
 validate(SITE/'data')
 load('build_super_city_basket','TLV').build()
 load('build_super_smart_shopping','TLV').build()
 # Chains without current verified prices are named once in pending_chain_names; the ranked
 # basket lists only branches with current prices (pending_chains stays empty for the live page).
 path=SITE/'data/city-basket.json';basket=json.loads(path.read_text(encoding='utf-8'))
 for v in basket['variants'].values():
  v['pending_chain_names']=sorted(set(v.get('pending_chains') or []));v['pending_chains']=[]
 path.write_text(json.dumps(basket,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 validate(SITE/'data')
if __name__=='__main__':build()
