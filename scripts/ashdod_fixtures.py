"""Verified local home games for the existing twice-daily Ashdod intake."""
import hashlib
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

SOURCES = {
    "ms": ("כדורגל", "מ.ס. אשדוד", "ההתאחדות לכדורגל בישראל", "https://www.football.org.il/team-details/team-games/?season_id=28&team_id=1198"),
    "ironi": ("כדורגל", "מ.כ. מכבי ע. אשדוד", "ההתאחדות לכדורגל בישראל", "https://www.football.org.il/team-details/team-games/?season_id=28&team_id=6922"),
    "basket": ("כדורסל", "מכבי רוטשטיין אשדוד", "מנהלת ליגת העל בכדורסל", "https://basket.co.il/results.asp?lang=he"),
    "men": ("כדורעף גברים", "מכבי אשדוד", "איגוד הכדורעף בישראל", "https://iva.org.il/team/?TeamId=4ePjdk&cYear=2027"),
    "women": ("כדורעף נשים", "מכבי אשדוד", "איגוד הכדורעף בישראל", "https://www.iva.org.il/team/?TeamId=90Qjdk&cYear=2027"),
}


def parse(key, html, now):
    branch, team, name, url = SOURCES[key]
    soup = BeautifulSoup(html, 'html.parser')
    for el in soup.select('.sr-only,.mobileOnly,script,style'):
        el.decompose()
    seen = False
    for row in soup.select('.table_row' if key in ('ms','ironi') else 'tr'):
        cells = [' '.join(el.get_text(' ', strip=True).split()) for el in row.select('td,.table_col')]
        if key in ('ms','ironi') and len(cells) == 5 and ' - ' in cells[1]:
            date, teams, venue, time, result = cells
            home, away = teams.split(' - ', 1)
        elif key == 'basket' and len(cells) == 9:
            date, time, venue, _, _, home, away, result, _ = cells
        elif key in ('men','women') and len(cells) == 6 and branch.split()[-1] in cells[1]:
            stamp, _, home, away, venue, result = cells
            date, time = stamp[:10], stamp[-5:]
        else:
            continue
        if team not in (home, away) or not re.fullmatch(r'\d{2}/\d{2}/\d{4}', date):
            continue
        seen = True
        if home != team or not away or 'אשדוד' not in venue or result or time == '00:00':
            continue
        if not re.fullmatch(r'\d\d:\d\d', time) or re.search('נדחה|בוטל|לא סופי', row.get_text()):
            continue
        start = datetime.strptime(date+' '+time, '%d/%m/%Y %H:%M').replace(tzinfo=now.tzinfo)
        if start <= now:
            continue
        day = start.date().isoformat()
        uid = 'ash_fixture_'+key+'_'+hashlib.sha256((day+'|'+away).encode()).hexdigest()[:16]
        stamp = now.isoformat(timespec='seconds')
        image = 'assets/defaults/sport.svg'
        yield dict(event_id=uid, city='אשדוד', source='ashdod_fixtures', source_url=url,
                   sources=[dict(name=name, url=url, source_type='official', observed_at=stamp)],
                   last_verified_at=stamp, observed_at=stamp, title=f'{home} - {away}',
                   category='sport', sport_branch=branch, home_team=home, away_team=away,
                   is_home_game=True, representative_team=True, status='active', audiences=['כללי'],
                   start_date=day, start_time=time, venue=venue, ticket_status='unknown',
                   image_url=image, image_origin_url=image, image_verified=True, image_publishable=True,
                   image_represents_event=False, image_credit='תמונת המחשה', image_rights_status='owned_system_asset',
                   description=f'{branch} | {home} מארחת את {away}. המשחק יתקיים ב{venue} בשעה {time}. מומלץ לבדוק באתר {name} אם חל שינוי במועד המשחק לפני היציאה.')
    if not seen:
        raise ValueError('No matching team schedule')


def refresh(events, now=None):
    now = now or datetime.now(ZoneInfo('Asia/Jerusalem'))
    existing = {e['event_id']:e for e in events if e.get('source') == 'ashdod_fixtures'}
    report = {}
    for key, (_, _, _, url) in SOURCES.items():
        try:
            response = requests.get(url, timeout=20)
            response.raise_for_status()
            rows = list(parse(key, response.content, now))
        except (requests.RequestException, ValueError) as error:
            report[key] = {'status':'failed', 'error':str(error)[:150]}
            print(f'::warning::Ashdod sport {key}: {error}')
            continue
        report[key] = {'status':'ok', 'fixtures':len(rows)}
        for item in rows:
            uid = item['event_id']
            old = existing.get(uid)
            if old:
                for field in ('start_time','venue','last_verified_at','sources','observed_at'):
                    old[field] = item[field]
                if not old.get('description_manual_override'):
                    old['description'] = item['description']
            else:
                events.append(item)
                existing[uid] = item
    return report
