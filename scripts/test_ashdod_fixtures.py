from datetime import datetime
from unittest.mock import patch, Mock
from zoneinfo import ZoneInfo
from ashdod_fixtures import parse, refresh, requests

now = datetime(2027, 1, 1, 12, tzinfo=ZoneInfo('Asia/Jerusalem'))
def schedule(day='04/01/2027', home='מ.ס. אשדוד', away='אורחים', venue='אצטדיון אשדוד', time='19:00'):
    cells = [day, home+' - '+away, venue, time, '']
    return '<div class="table_row">'+''.join(f'<div class="table_col">{c}</div>' for c in cells)+'</div>'

assert len(list(parse('ms', schedule(), now))) == 1
for html in (schedule(day='31/12/2026'), schedule(time='00:00'), schedule(venue='תל אביב'),
             schedule(home='מארחים', away='מ.ס. אשדוד'), schedule(time='נדחה')):
    assert not list(parse('ms', html, now))
rows = []
with patch('ashdod_fixtures.requests.get') as get:
    def serve(url, **kw):
        if '1198' in url:
            return Mock(content=schedule(time=hour))
        raise requests.Timeout()
    get.side_effect = serve
    for hour in ['19:00','20:00']:
        refresh(rows, now)
    assert len(rows)==1 and rows[0]['start_time']=='20:00'
    get.side_effect = requests.Timeout()
    refresh(rows, now)
    assert len(rows)==1
