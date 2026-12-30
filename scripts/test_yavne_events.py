from bs4 import BeautifulSoup
from sync_yavne_events import community_rows,SOURCES
from sync_events_from_sources import smarticket_rows
s=BeautifulSoup('<a href="/show?id=20">22 אוקטובר קליף והצלליות פרטים נוספים קליף והצלליות מוזיקה היכל התרבות יבנה ביום חמישי, 22 באוקטובר 2026 בשעה 20:30</a>','html.parser')
a=smarticket_rows(s,next(s for s in SOURCES if s["name"]=="htyavne"));assert len(a)==1 and a[0]['start_date']=='2026-10-22' and a[0]['start_time']=='20:30';assert a[0]['purchase_url'].endswith('id=20')
s=BeautifulSoup('<a href="https://yavne-matnasim.smarticket.co.il/show?id=22">בוקר של תרבות יום שני, 26.10.2026 10:00 מרכז קהילתי נאות שזר לפרטים נוספים</a><a href="/login">כניסה</a>','html.parser')
a=community_rows(s,next(s for s in SOURCES if s["name"]=="yavne_community"));assert len(a)==1 and a[0]['title']=='בוקר של תרבות' and a[0]['start_date']=='2026-10-26';assert 'נאות שזר' in a[0]['venue']
print('Yavne source adapters: date, time, direct link and login rejection passed')

from sync_yavne_events import structured_rows
s=BeautifulSoup('<script type="application/ld+json">{"@type":"Event","name":"מופע ביבנה","startDate":"2026-10-22T17:30:00Z","location":{"name":"היכל התרבות יבנה"}}</script>','html.parser')
a=structured_rows(s,next(s for s in SOURCES if s['name']=='makore_yavne'));assert a[0]['start_time']=='20:30',a
print('Yavne UTC-to-Israel event time conversion passed')

from sync_yavne_events import build_cinema
from yavne_event_quality import refine

def cinema_event(event_id, booking, title, day, time, host='www.htyavne.co.il'):
 return dict(event_id=event_id, title=title, start_date=day, start_time=time,
             venue='סינמטק יבנה, הדוגית 6', ticket_url=f'https://{host}/event/{booking}',
             category='other', description='תיאור קיים')

events=[
 cinema_event('correct',3674,'האי הנעלם -בדיבוב עברית','2026-12-07','17:00'),
 cinema_event('wrong',3674,'האי הנעלם -בדיבוב עברית','2026-12-14','17:00'),
 cinema_event('other-seller',3674,'הרצאה אחרת','2026-12-14','17:00','yavne-matnasim.smarticket.co.il'),
 cinema_event('apples',3688,'תפוחים מן המדבר','2026-12-14','10:00'),
 cinema_event('spies',3678,'מרגלים מהאגדות','2026-12-21','17:00'),
 cinema_event('standup',3690,'נגה דאנג׳לי סטנד אפ','2026-12-26','21:30'),
]
kept, held = refine(events)
assert [e['event_id'] for e in held] == ['wrong']
assert 'other-seller' in {e['event_id'] for e in kept}
movies = build_cinema(kept, {'movies':[
 {'id':'forgotten-island-hebrew','synopsis':'תוכן שהועשר','poster_url':'verified.webp',
  'venues':[{'id':'cinematheque','schedule':{'2026-12-14':['17:00']},'sessions':[{'date':'2026-12-14'}]}]},
]})['movies']
by_id = {m['id']:m for m in movies}
assert set(by_id) == {'forgotten-island-hebrew','apples-from-the-desert','spinned'}
movie = by_id['forgotten-island-hebrew']
assert movie['synopsis']=='תוכן שהועשר' and movie['poster_url']=='verified.webp'
assert movie['aliases']==['htyavne-3674']
assert movie['venues'][0]['schedule']=={'2026-12-07':['17:00']}
assert movie['venues'][0]['sessions'][0]['dubbed_language']=='he'
assert 'dubbed_language' not in by_id['spinned']['venues'][0]['sessions'][0]
assert by_id['apples-from-the-desert']['venues'][0]['schedule'] == {'2026-12-14':['10:00']}
print('Yavne cinema: correct local showtimes, stable editorial IDs, no stale duplicate or false language claim')

jan, excluded = refine([cinema_event('jan7',3698,'בחורים טובים 3','2027-01-07','20:00')])
assert not excluded
assert build_cinema(jan,{})['movies'][0]['venues'][0]['schedule']=={'2027-01-07':['20:00']}

local=dict(event_id='local',title='סרט מילה שלי',category='other',venue='מרכז קהילתי נאות שז"ר',
           source_detail_text='בהקרנת סרט',ticket_url='https://yavne-matnasim.smarticket.co.il/event/3926',
           start_date='2027-02-10',start_time='10:30')
items,_=refine([local])
assert build_cinema(items,{})['movies'][0]['venues'][0]['name']==local['venue']
