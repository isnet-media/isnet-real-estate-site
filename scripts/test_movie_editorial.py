"""Validate publication output without changing source schedules or ratings."""
import json
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup
from build_movie_editorial import ROOT, CITIES, BASE, merged, editorial_html, upcoming_times, schedule_html
samples=['16:59','17:00','17:01','21:00']
assert upcoming_times('2026-11-19',samples,'2026-11-19 17:00')==['17:01','21:00']
assert samples==['16:59','17:00','17:01','21:00']
assert upcoming_times('2026-11-18',['23:59'],'2026-11-19 00:01')==[]
assert upcoming_times('2026-11-20',['00:02'],'2026-11-20 00:01')==['00:02']
assert upcoming_times('2026-11-21',['00:00'],'2026-11-20 00:01')==['00:00']
fixture={'venues':[{'name':'Test cinema','schedule':{'2026-11-19':samples},'sessions':[]}]}
visible=schedule_html(fixture,'2026-11-19','2026-11-19 17:00')
assert '16:59' not in visible and '>17:00<' not in visible and '17:01' in visible
registry=json.loads((ROOT/'events-preview/shared/data/movie-editorial.json').read_text())
index=json.loads((ROOT/'events-preview/shared/data/movie-page-index.json').read_text())
urls=set();total=0
for key,record in registry['movies'].items():
    assert len(record['original_text'].split())>=140,(key,'expanded viewing guide required')
    assert len(record['original_text'].split('\n\n'))>=3,(key,'story, context and viewer guidance')
    assert record.get('synopsis_sources'),key
    for field in ('critics','audience_rating'):
        source=record.get(field)
        if not source: continue
        assert source['url'].startswith('https://') and source['checked_at'],key
    rating=record.get('audience_rating')
    if rating:
        assert rating['scale'] in (10,100) and 0<float(rating['value'])<=rating['scale'],key
        assert rating['metric'] in ('weighted_user_average','positive_audience_percentage'),rating
for city in CITIES:
    feed=json.loads((ROOT/f'events-preview/{city}/data/cinema.json').read_text())
    groups={}
    for movie in feed['movies']:
        key=registry['aliases'].get(movie['id'],movie['id'])
        groups.setdefault(key,[]).append(movie)
        assert index[city][movie['id']].endswith('/'+key+'/')
    nav=BeautifulSoup((ROOT/f'events-preview/{city}/index.html').read_text(),'html.parser')
    for key,movies in groups.items():
        url=BASE+city+'/movies/'+key+'/'
        page=ROOT/urlparse(url).path.lstrip('/')/'index.html'
        soup=BeautifulSoup(page.read_text(),'html.parser')
        union=merged(movies)
        record=registry['movies'].get(key) or {'original_text':union.get('synopsis','')}
        # New cinema feed entries may lack an editorial record. Verify the exact
        # source-synopsis/fallback logic used by build_movie_editorial.py rather
        # than incorrectly requiring an empty synopsis for such entries.
        expected_synopsis=record.get('original_text') or union.get('synopsis') or 'פרטי הסרט יתעדכנו לאחר אימות המקור.'
        assert soup.find(id='page') and not soup.find(id='page').has_attr('hidden'),url
        assert soup.find(id='fullSynopsis').get_text()==expected_synopsis,url
        assert soup.find(id='movieEditorial') and soup.h1.get_text(),url
        assert soup.select_one('.movieHero #fullSynopsis') and len(soup.select('#fullSynopsis'))==1
        assert [x.get('id') for x in soup.select('.mainColumn > section')][:4]==['movieEditorial','trailerSection','movieTickets','showtimes']
        assert soup.find(id='synopsisToggle')['aria-controls']=='fullSynopsis'
        assert not soup.find(id='sourceLinks')
        assert soup.select_one('link[rel=canonical]')['href']==url,url
        assert soup.base['href']==f'/events-preview/{city}/'
        assert soup.select_one('a.primaryButton')['href']==url+'#showtimes'
        if city in ('kiryat-gat','yavne'):
            # Publisher removed cinema from the guide; direct film URLs stay live.
            assert not nav.select_one('nav.cinemaEditorialIndex[aria-label="דפי הסרטים"]'),url
            assert not nav.find('a',href=url),url
        else:
            assert nav.find('a',href=url),url
        ld=[json.loads(e.string) for e in soup.select('script[type="application/ld+json"]')]
        assert any(e['@type'] in ('Movie','CreativeWork') and e['description']==expected_synopsis for e in ld),url
        assert 'AggregateRating' not in json.dumps(ld) and not any('aggregateRating' in e for e in ld)
        if record.get('audience_rating'):
            r=record['audience_rating'];assert r['source'] in soup.find(id='movieEditorial').get_text();assert not soup.select('#movieEditorial a[href]')
            expected=str(r['value'])+('%' if r['scale']==100 else '/10')
            assert expected in soup.find(id='movieEditorial').get_text(),url
        else:
            assert not soup.select('.movieAudienceScore'),url
        union=merged(movies)
        from datetime import datetime
        from zoneinfo import ZoneInfo
        day=datetime.now(ZoneInfo('Asia/Jerusalem')).date().isoformat()
        as_of=soup.body['data-screenings-as-of']
        expected_tickets={v['article_url'] for v in union['venues'] if str(v.get('article_url','')).startswith('https://') and any(upcoming_times(d,t,as_of) for d,t in v.get('schedule',{}).items())}
        assert {a['href'] for a in soup.select('#ticketLinks a')}==expected_tickets,url
        for venue in union['venues']:
            for day,times in venue.get('schedule',{}).items():
                original=set(t for m in movies for v in m['venues'] if v['id']==venue['id'] for t in v.get('schedule',{}).get(day,[]))
                assert set(times)==original,(key,venue['id'],day)
        urls.add(url);total+=1
sitemap=ET.parse(ROOT/'events-preview/movie-sitemap.xml')
assert urls=={e.text for e in sitemap.findall('.//{*}loc')}
xss=editorial_html({'critics':{'summary':'<script>alert(1)</script>','source':'<img>','url':'javascript:alert(1)','checked_at':'today'}})
assert '<script>' not in xss and 'javascript:' not in xss
print(f'PASS: {total} crawlable articles; city links, canonical URLs, original copy, attributed ratings, structured data, schedule union and escaping')
