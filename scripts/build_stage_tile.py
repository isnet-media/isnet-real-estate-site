#!/usr/bin/env python3
"""Small feed of upcoming stage shows for the "הופעות במה" tile on the city news home pages.

Input is the already merged and deduplicated public event list; nothing is collected here.
"""
import html,json,re
from datetime import timedelta,datetime
from pathlib import Path

CITIES={'ashdod':'אשדוד','rishon-lezion':'ראשון לציון','holon':'חולון'}
LABELS={'theatre':'הצגה','standup':'סטנדאפ','music':'מוזיקה'}
LIMIT=40
DAYS=45
# Reviewed pictures only: f = CSS object-position, wide = approve a picture wider than the tile.
REVIEWED={
 'Pic10965.jpg':{'wide':1},
 'b84314a9cc65e381bb3d3ea2b565ec49.jpeg':{'f':'50% 20%'},
 'thmb6ab2784c0a0b7901734555.jpg':{'f':'50% 15%'},
 '2cde0c72-f06b-4cf5-2f53-6d7b55327800':{'f':'50% 12%'},
}

def clean_title(value):
    s=html.unescape(str(value or '')).strip()
    s=re.split(r'[\u0400-\u04ff]',s)[0] if re.search(r'[\u0590-\u05ff]',s) else s
    s=re.sub(r'\s*[-–—|]?\s*עונת המנויים.*$','',s)
    s=re.sub(r'\s+',' ',s).strip(' -–—|,:')
    if s.count('"')%2 and s.startswith('"'):s=s[1:]
    if len(s)>46:
        head=re.split(r'\s+[-–—|]\s+|\s*\|\s*',s)[0].strip()
        if len(head)>=4:s=head
    return s

def clean_venue(value,city):
    s=re.sub(r'\s+',' ',html.unescape(str(value or ''))).strip()
    s=re.sub(r'\s*·\s*',', ',s)
    s=re.sub(r'\s*[-–—]?\s*(?:לא מסומן|מעודכן).*$','',s)
    return re.sub(r'(?:[\s,–—-]+'+re.escape(city)+r')+\s*$','',s).strip(' ,-–—') or city

def image(event):
    url=str(event.get('image_url') or '')
    if event.get('source_image_kind') in ('illustration','source_placeholder') or event.get('image_represents_event') is False:return ''
    if event.get('image_verified') is not True or event.get('image_publishable') is not True:return ''
    if re.search(r'/defaults/|illustration|\.svg(?:$|\?)',url):return ''
    if url.startswith('/'):return 'https://isnet.co.il'+url
    return url if url.startswith('https://') else ''

def rows(events,day,city='אשדוד'):
    last=(datetime.fromisoformat(day)+timedelta(days=DAYS)).date().isoformat()
    out,slots,shows=[],set(),set()
    for e in sorted(events,key=lambda e:(str(e.get('start_date') or ''),str(e.get('start_time') or ''),str(e.get('event_id') or ''))):
        date,time=str(e.get('start_date') or ''),str(e.get('start_time') or '')[:5]
        if e.get('category') not in LABELS or not day<=date<=last or not re.fullmatch(r'\d\d:\d\d',time):continue
        if e.get('duplicate_of') or e.get('is_active') is False:continue
        if e.get('status') in ('cancelled','canceled','hidden','draft','deleted','archived','trashed') or e.get('publication_status') in ('hidden','draft','unpublished','archived'):continue
        title,pic=clean_title(e.get('title')),image(e)
        if not pic or not 2<=len(title)<=60:continue
        venue=clean_venue(e.get('venue'),city)
        slot=(date,time,re.sub(r'[^א-ת]','',venue)[:9])
        show=re.sub(r'[^\w]','',title)[:9]
        if slot in slots or show in shows:continue
        slots.add(slot);shows.add(show)
        row={'id':e['event_id'],'d':date,'t':time,'k':LABELS[e['category']],'n':title,'v':venue,'i':pic}
        row.update(next((v for k,v in REVIEWED.items() if k in pic),{}))
        out.append(row)
    return out[:LIMIT]

def from_holon(event):
    """Holon keeps its own event schema; only official promotional pictures count as photos."""
    out={**event,'event_id':event.get('event_id') or event.get('id')}
    pic=str(event.get('image') or '')
    if 'image_url' not in out and event.get('image_role')=='official_promotional' and pic.startswith('assets/events/'):
        out.update(image_url='/events-preview/holon/'+pic,image_verified=True,image_publishable=True)
    return out

def write(root,city,events,day):
    if city=='holon':events=[from_holon(e) for e in events]
    data=rows(events,day,CITIES[city])
    target=Path(root)/'events-preview'/city/'data/stage-tile.json'
    target.write_text(json.dumps({'day':day,'events':data},ensure_ascii=False,separators=(',',':')))
    return len(data)
