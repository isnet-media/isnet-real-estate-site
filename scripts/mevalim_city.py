"""Public scheduled Ashdod occurrences on the new Mevalim city page."""
import json
from datetime import datetime
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

def scheduled(page):
    slots = {}
    for script in page.select('script[type="application/ld+json"]'):
        try:
            items = json.loads(script.get_text())
        except ValueError:
            continue
        for item in items if isinstance(items, list) else [items]:
            if not isinstance(item, dict) or item.get('eventStatus') != 'https://schema.org/EventScheduled':
                continue
            place = item.get('location') or {}
            if (place.get('address') or {}).get('addressLocality') != 'אשדוד' or not place.get('name'):
                continue
            offer = item.get('offers') or {}
            url = offer.get('url','')
            if not url.startswith('https://tickets.mevalim.co.il/event/') or not item.get('name'):
                continue
            dt = datetime.fromisoformat(item['startDate'])
            if not dt.tzinfo or dt <= datetime.now(ZoneInfo('Asia/Jerusalem')):
                continue
            dt = dt.astimezone(ZoneInfo('Asia/Jerusalem'))
            path = urlparse(item.get('url','')).path.strip('/').split('/')[0]
            label = {'kids-shows':'הצגות ילדים','stand-up':'סטנדאפ','theater':'תיאטרון','shows':'הופעות חיות','lectures':'הרצאות'}.get(path,'')
            slots[url,dt] = dict(title=item['name'],start_date=dt.date().isoformat(),start_time=dt.strftime('%H:%M'),
                                 venue=place['name'],url=url,label=label)
    return list(slots.values())
