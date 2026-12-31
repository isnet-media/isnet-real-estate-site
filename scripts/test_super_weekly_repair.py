"""Offline checks for the maintenance window between weekly collections."""
import json
import tempfile
from pathlib import Path
from datetime import datetime
from unittest.mock import patch
import recover_super_sources as recovery
import refresh_super_prices as c

with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp)
 data=root/'data'
 data.mkdir()
 daily=root/'.supermarket-runs/ASHDOD.json'
 daily.parent.mkdir()
 def ledger(day,status='completed'):
  c.write(daily,dict(city='ASHDOD',status=status,started_at=day+'T08:40:00+02:00',
                     finished_at=day+'T09:00:00+02:00'))
 now=datetime.fromisoformat('2026-12-31T10:00:00+02:00')
 old={'checked_at':'2026-12-29T08:41:00+02:00','branches':[
  {'branch_id':'ok','status':'updated'}, {'branch_id':'failed','status':'retained_previous'}]}
 c.write(data/'refresh-status.json',old)
 c.write(data/'catalog.json',dict(branches=[dict(id='ok',file_date='2026-12-29'),
                                            dict(id='failed',file_date='2026-11-10')]))
 with patch.object(c,'D',data),patch.object(c,'ROOT',root),patch.object(c,'run') as run:
  for date,status in [('2026-12-22','completed'),('2026-12-29','started'),('2026-12-29','failed')]:
   ledger(date,status)
   try:recovery.recover_locked(c,'ASHDOD',root,now,True)
   except RuntimeError:pass
   else:raise AssertionError('Incomplete or outdated claim accepted')
  run.assert_not_called()
  ledger('2026-12-29')
  run.return_value=dict(old,updated_count=2,checked_at=now.isoformat())
  recovery.recover_locked(c,'ASHDOD',root,now,True)
  assert json.loads((data/'recovery-attempt.json').read_text())['branch_ids']==['failed']
  try:recovery.recover_locked(c,'ASHDOD',root,now,True)
  except RuntimeError:pass
  else:raise AssertionError('Duplicate attempt accepted')
  assert run.call_count==1
print('Weekly repair only selects missed sources after a verified collection')
