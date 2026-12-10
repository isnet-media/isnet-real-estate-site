from datetime import datetime
from zoneinfo import ZoneInfo
from collect_tlvnet_additional_cinema import collect_jaffa
html='''<article class="jaffa-movie-card" data-movie-id="1"><h2 class="jaffa-movie-card__title">Film</h2><a class="jaffa-movie-card__screening" href="https://www.jaffacinema.com/calendar/19-12-2026-2130-old/">26/12, שבת 21:30</a><a class="jaffa-movie-card__screening" href="https://www.jaffacinema.com/calendar/9428/">10/12, היום 19:00</a></article>'''
pages={'https://www.jaffacinema.com/calendar/19-12-2026-2130-old/':'26/12/2026 21:30 | Film','https://www.jaffacinema.com/calendar/9428/':'10/12/2026 19:00 | Film'}
r=collect_jaffa(html,datetime(2026,12,10,17,tzinfo=ZoneInfo('Asia/Jerusalem')),pages)
assert r['movies'][0]['venues'][0]['schedule']=={'2026-12-26':['21:30'],'2026-12-10':['19:00']}
pages['https://www.jaffacinema.com/calendar/9428/']='09/12/2026 19:00 | Film'
r=collect_jaffa(html,datetime(2026,12,10,17,tzinfo=ZoneInfo('Asia/Jerusalem')),pages)
assert r['movies'][0]['venues'][0]['schedule']=={'2026-12-26':['21:30']}
print('Numeric URLs, rescheduled slugs, expired dates and conflicting labels checked')
