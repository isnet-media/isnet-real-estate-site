"""TLV recovery restores hidden registry branches before fetching and republishes only priced ones."""
import tempfile,types
from pathlib import Path
from unittest.mock import patch
import recover_super_sources as recovery
calls=[]
with tempfile.TemporaryDirectory() as tmp:
 c=types.SimpleNamespace(D=Path(tmp),TZ=None,write=lambda path,value:calls.append(('write',value.get('published_branch_count'))))
 tlv=types.SimpleNamespace(collector=lambda:c,restore_all_branches=lambda d:calls.append('restore'),publish_view=lambda d:calls.append('publish') or 72)
 def city(*_):calls.append('recover');return {'updated_count':19}
 class Clock:
  @staticmethod
  def now(tz=None):
   from datetime import datetime;return datetime(2026,12,15,11,0)
 real=recovery.importlib.import_module
 with patch.object(recovery.importlib,'import_module',side_effect=lambda n:tlv if n=='refresh_tlv_super_prices' else real(n)),patch.object(recovery,'recover_city',side_effect=city),patch.object(recovery,'datetime',Clock),patch.object(recovery,'WORKSPACE_LOCK',Path(tmp)/'lock'):
  result=recovery.recover('TLV',Path(tmp)/'raw')
 assert calls[:3]==['restore','recover','publish'],calls
 assert result['published_branch_count']==72 and ('write',72) in calls
 calls.clear()
 def boom(*_):calls.append('recover');raise RuntimeError('network')
 with patch.object(recovery.importlib,'import_module',side_effect=lambda n:tlv if n=='refresh_tlv_super_prices' else real(n)),patch.object(recovery,'recover_city',side_effect=boom),patch.object(recovery,'datetime',Clock),patch.object(recovery,'WORKSPACE_LOCK',Path(tmp)/'lock'):
  try:recovery.recover('TLV',Path(tmp)/'raw');raise AssertionError('should fail')
  except RuntimeError:pass
 assert calls==['restore','recover','publish'],calls
print('Passed: TLV recovery restores hidden branches first and republishes only priced branches, also after failure')
