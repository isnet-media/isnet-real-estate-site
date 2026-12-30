"""Collect dated Tel Aviv Cinematheque sessions, including after the last show."""
import datetime as dt
import json
import re
import urllib.parse
import urllib.request
from bs4 import BeautifulSoup


def fetch_day(day):
    data = urllib.parse.urlencode(dict(action='upcomingSliderMarkup', lang='he', newDate=day))
    with urllib.request.urlopen('https://www.cinema.co.il/wp-admin/admin-ajax.php',
                                data.encode(), timeout=12) as response:
        return json.load(response)


def collect(soup, now, fetch=fetch_day, protected_days=()):
    wrap = soup.select_one('#upcomingDateWrap')
    date = re.search(r'\d{2}\.\d{2}\.\d{2,4}', wrap.select_one('.date-time').get_text())[0]
    first = dt.datetime.strptime(date, '%d.%m.%y' if len(date)==8 else '%d.%m.%Y').date()
    films = {}
    for offset in range(7):
        target = now.date() + dt.timedelta(days=offset)
        day = target.isoformat()
        try:
            if target == first:
                page = wrap.parent
            else:
                response = fetch(day)
                if response['newDate'] != day:
                    raise ValueError('wrong date')
                page = BeautifulSoup(response['sliderMarkup'], 'html.parser')
            boxes = page.select('.box[event_id]')
            if not boxes:
                print(f'::warning::No Cinematheque cards for {day}')
        except (KeyError, ValueError, TypeError, OSError) as exc:
            if day in protected_days:
                raise RuntimeError(f'Keeping previous cinema feed after {day} failed') from exc
            print(f'::warning::Cinematheque {day}: {exc}')
            continue
        for box in boxes:
            title = box.select_one('h4')
            link = box.select_one('a.details[href]')
            img = box.select_one('img[data-src]')
            if not title or not link:
                continue
            for a in box.select('a.cal_link[href]'):
                tm = a.select_one('.time')
                t = tm.get_text(strip=True) if tm else ''
                if not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', t):
                    continue
                if dt.datetime.fromisoformat(day+'T'+t).replace(tzinfo=now.tzinfo) <= now:
                    continue
                key = 'cintlv-' + box['event_id']
                film = films.setdefault(key, {
                    'id': key, 'title': title.get_text(' ',strip=True), 'synopsis': None,
                    'poster_url': None, 'poster_candidate_url': img['data-src'] if img else None,
                    'poster_rights_status': 'reuse_permission_not_verified',
                    'source_url': link['href'], 'verified_at': now.isoformat(),
                    'venues': [{'id':'cinematheque-tlv','name':'סינמטק תל אביב',
                                'address':'הארבעה 5, תל אביב','locality':'תל אביב-יפו',
                                'nearby_city':False,'article_url':link['href'],
                                'schedule':{},'sessions':[]}]})
                venue = film['venues'][0]
                times = venue['schedule'].setdefault(day, [])
                if t not in times:
                    times.append(t)
                session = {'date':day, 'time':t, 'booking_url':a['href']}
                if session not in venue['sessions']:
                    venue['sessions'].append(session)
    return list(films.values())
