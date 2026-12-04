"""Film metadata is shared by identity; sessions always remain Holon-owned."""
import copy,json,re
from urllib.parse import urlsplit
from pathlib import Path
from enrich_holon_media import norm
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'events-preview/holon/data'
def public_source(url):
 parts=urlsplit(url or '')
 return parts.scheme=='https' and bool(parts.hostname)

def verified_trailer(movie):
 ident=movie.get('trailer_youtube_id') or ''
 claim=movie.get('trailer_verification') or {}
 source=movie.get('trailer_source_url')
 if not re.fullmatch(r'[A-Za-z0-9_-]{11}',ident) or not public_source(source):return False
 if claim.get('publisher_kind')=='cinema_portal':
  return claim.get('source_url')==source
 return claim.get('publisher_kind')=='official_publisher' and claim.get('youtube_id')==ident and public_source(claim.get('author_url'))

DUB_RE=re.compile(r'בדיבוב\s+(?:ל|ב)?(עברית|רוסית|אנגלית|ערבית|צרפתית|ספרדית|אמהרית|אוקראינית)')
def dub_language(text):
 match=DUB_RE.search(text or '')
 return match[1] if match else ''

def reviewed_copy(title,reviewed):
 # Film identity can be shared, but dubbed editions must never borrow another local version's copy.
 language=dub_language(title)
 return next((copy for key,copy in reviewed.items()
              if norm(key)==norm(title) and dub_language(key)==language
              and (not language or set(DUB_RE.findall(copy)) <= {language})),'')

def enrich_movies(movies,events):
 registry=json.loads((ROOT/'events-preview/shared/data/movie-editorial.json').read_text())['movies']
 shared={}
 for city in ['ashdod','rishon-lezion']:
  for m in json.loads((ROOT/f'events-preview/{city}/data/cinema.json').read_text())['movies']:shared.setdefault(norm(m['title']),m)
 reviewed=json.loads((D/'film-editorial.json').read_text()) if (D/'film-editorial.json').exists() else {}
 for m in movies:
  original_id=m['id'];m['editorial']={'title':m['title'],'original_text':reviewed_copy(m['title'],reviewed),'synopsis_sources':[]}
  exact_local_review=bool(m['editorial']['original_text'])
  match=shared.get(norm(m['title']))
  if match:
   for key in ['trailer_youtube_id','trailer_source_url','trailer_source_name','trailer_verification','runtime_minutes','age_rating','genres','director','cast','year','poster_candidates']:
    if match.get(key):m[key]=copy.deepcopy(match[key])
   record=next((v for v in registry.values() if norm(v['title'])==norm(m['title'])),None)
   if record and not exact_local_review and not dub_language(m['title']):m['editorial']=copy.deepcopy(record)
  event=next((e for e in events if e['category']=='cinema' and e['title']==m['title']),None)
  if event:
   if exact_local_review:
    m['editorial']['synopsis_sources']=[event.get('source_url') if dub_language(m['title']) else event.get('image_source_url') or event.get('source_url')]
   if event.get('trailer_youtube_id'):
    m['trailer_youtube_id']=event['trailer_youtube_id'];m['trailer_source_url']=event.get('trailer_source_url');m['trailer_verification']={'publisher_kind':'cinema_portal','source_url':event.get('trailer_source_url')}
  original=m['editorial'].get('original_text') or ''
  sources=[u for u in m['editorial'].get('synopsis_sources',[]) if isinstance(u,str) and public_source(u)]
  same_title=norm(m['editorial'].get('title') or '')==norm(m['title'])
  if same_title and original and sources and 'פרטי התוכנית' not in original:
   m['editorial_text']=original;m['synopsis']=original[:260];m['synopsis_status']='reviewed'
  else:
   m['editorial']={'title':m['title'],'original_text':'','synopsis_sources':[]}
   m['editorial_text']=None;m['synopsis']='';m['synopsis_status']='pending_review'
  language=dub_language(m['title'])
  trailer_title=m.get('trailer_verification',{}).get('title') or ''
  if not verified_trailer(m) or (language and language!='עברית' and dub_language(trailer_title)!=language):
   for key in ('trailer_youtube_id','trailer_source_url','trailer_source_name','trailer_verification'):m.pop(key,None)
  m['metadata_scope']='film_only; local venues and sessions preserved'
  assert m['id']==original_id

def apply_descriptions(events):
 reviewed=json.loads((D/'film-editorial.json').read_text())
 descriptions={}
 for city in ['ashdod','rishon-lezion']:
  for movie in json.loads((ROOT/f'events-preview/{city}/data/cinema.json').read_text())['movies']:
   descriptions.setdefault(norm(movie['title']),movie.get('synopsis',''))
 for e in events:
  if e['category']!='cinema':continue
  title=e['title']; language=dub_language(title)
  copy=reviewed_copy(title,reviewed)
  if not copy and not language:copy=descriptions.get(norm(title),'')
  if copy:e['description']=copy
  elif language and not set(DUB_RE.findall(e.get('description',''))) <= {language}:
   e['description']='פרטי הסרט וההקרנה באתר המארגן.'

def hold_shared_film_art(movies):
 """A source photo reused across titles is not verified title-specific art."""
 by_url={}
 for movie in movies:
  if movie.get('poster_url') and movie.get('poster_verification',{}).get('kind')=='official_promotional':
   by_url.setdefault(movie['poster_url'],[]).append(movie)
 for group in by_url.values():
  if len({movie['title'] for movie in group})<2:continue
  for movie in group:
   verification=movie['poster_verification']
   movie.update(poster_url=None,poster_credit=None,poster_alt=None,poster_candidates=[],
                poster_verification={'url':None,'kind':'pending_official_art',
                                     'source':verification.get('source'),'reason':'source_art_shared_across_titles'})
  print('FILM_ART_HELD', ' | '.join(sorted(movie['title'] for movie in group)))

def write_media_report(events,movies):
 p=D/'quality-report.json';report=json.loads(p.read_text()) if p.exists() else {}
 report['media_audit']={'checked_at':__import__('datetime').date.today().isoformat(),'occurrences':len(events),'official_image_occurrences':sum(e.get('image_role')=='official_promotional' for e in events),'unique_official_images':len({e['image']for e in events if e.get('image_role')=='official_promotional'}),'films':len(movies),'films_with_source_art':sum(m['poster_verification']['kind']=='official_promotional'for m in movies),'verified_trailers':sum(bool(m.get('trailer_youtube_id'))for m in movies),'pending_source_art':[{'id':e['id'],'title':e['title'],'source_url':e['source_url']}for e in events if e.get('image_role')!='official_promotional'],'fallback_policy':'Readable title card; no repeated generic event photograph'}
 report['film_metadata_pending']={
  'artwork':[m['title'] for m in movies if m['poster_verification']['kind']=='pending_official_art'],
  'reviewed_synopsis':[m['title'] for m in movies if m['synopsis_status']=='pending_review'],
  'verified_trailer':[m['title'] for m in movies if not m.get('trailer_youtube_id')],
 }
 report['event_photos']=report['media_audit']['official_image_occurrences']
 p.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
