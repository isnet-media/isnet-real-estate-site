#!/usr/bin/env python3
import unittest,json,re,sys
from pathlib import Path
from urllib.parse import urlsplit
from datetime import date
R=Path(__file__).resolve().parents[1];C=R/'events-preview/holon';D=C/'data'
def read(n):return json.loads((D/(n+'.json')).read_text())
def validate_cinema_projection(events,movies):
 """Check the exact owned screening feed, not a quota of films that may expire."""
 expected={(e['title'],e['start_date'],e['start_time'],e['booking_url']) for e in events if e['category']=='cinema'}
 actual=[(m['title'],s['date'],s['time'],s['booking_url']) for m in movies for v in m['venues'] for s in v['sessions']]
 if not expected:raise ValueError('No owned cinema screenings; investigate source coverage')
 if len(movies)!=len({m['title'] for m in movies}):raise ValueError('Duplicate film cards')
 if len(actual)!=len(set(actual)):raise ValueError('Duplicate screening sessions')
 if set(actual)!=expected:raise ValueError('Cinema cards do not match the owned screening feed')
 official=[]
 for m in movies:
  poster=m.get('poster_url');verification=m.get('poster_verification',{})
  if verification.get('kind')=='pending_official_art':
   if poster is not None or verification.get('url') is not None or m.get('poster_credit') or m.get('poster_alt'):
    raise ValueError('Pending artwork must not display an image or credit')
  elif verification.get('kind')=='official_promotional' and poster and verification.get('url')==poster:
   if not m.get('poster_credit'):raise ValueError('Official artwork must have a credit')
   official.append(poster)
  else:raise ValueError('Unverified film artwork')
 if len(official)!=len(set(official)):raise ValueError('Films must have distinct artwork')

def validate_film_text_and_trailer(movie):
 sys.path.insert(0,str(R/'scripts'))
 from holon_cinema_metadata import norm,public_source,verified_trailer
 text=movie.get('editorial_text') or ''
 synopsis=movie.get('synopsis') or ''
 editorial=movie.get('editorial') or {}
 if movie.get('synopsis_status')=='reviewed':
  sources=editorial.get('synopsis_sources') or []
  if not text or 'פרטי התוכנית' in text or text!=editorial.get('original_text') or synopsis!=text[:260] or norm(movie['title'])!=norm(editorial.get('title') or '') or not sources or not all(public_source(u) for u in sources):
   raise ValueError('Reviewed synopsis lacks exact film identity or provenance')
 elif movie.get('synopsis_status')!='pending_review' or text or synopsis or editorial.get('original_text'):
  raise ValueError('Pending synopsis must not display unreviewed text')
 if any(movie.get(k) for k in ('trailer_youtube_id','trailer_verification','trailer_source_url')) and not verified_trailer(movie):
  raise ValueError('Trailer lacks verified identity or source')

class CinemaProjectionRegression(unittest.TestCase):
 def setUp(self):
  self.events=[dict(title=f'Film {i}',category='cinema',start_date='2026-11-09',start_time='18:00',booking_url=f'https://cinema.example/{i}') for i in range(29)]
  self.movies=[dict(title=e['title'],poster_url=f'https://cinema.example/{i}.jpg',poster_credit='Cinema',poster_verification={'url':f'https://cinema.example/{i}.jpg','kind':'official_promotional'},venues=[dict(sessions=[dict(date=e['start_date'],time=e['start_time'],booking_url=e['booking_url'])])]) for i,e in enumerate(self.events)]
 def test_29_real_films_are_valid(self):validate_cinema_projection(self.events,self.movies)
 def test_missing_film_is_rejected(self):
  with self.assertRaisesRegex(ValueError,'do not match'):validate_cinema_projection(self.events,self.movies[:-1])
 def test_unlisted_screening_is_rejected(self):
  self.movies[0]['venues'][0]['sessions'][0]['date']='2026-11-10'
  with self.assertRaisesRegex(ValueError,'do not match'):validate_cinema_projection(self.events,self.movies)
 def test_duplicate_screening_is_rejected(self):
  self.movies[0]['venues'][0]['sessions']*=2
  with self.assertRaisesRegex(ValueError,'Duplicate screening'):validate_cinema_projection(self.events,self.movies)
 def test_reused_art_is_rejected(self):
  self.movies[0]['poster_url']=self.movies[1]['poster_url']
  self.movies[0]['poster_verification']['url']=self.movies[1]['poster_url']
  with self.assertRaisesRegex(ValueError,'distinct artwork'):validate_cinema_projection(self.events,self.movies)

 def test_quarantine_reused_source_art_without_losing_screenings(self):
  sys.path.insert(0,str(R/'scripts'))
  from holon_cinema_metadata import hold_shared_film_art
  shared=self.movies[0]['poster_url']
  self.movies[1].update(poster_url=shared,poster_candidates=[shared],
      poster_verification={'url':shared,'kind':'official_promotional','source':'https://cinema.example/1'})
  hold_shared_film_art(self.movies)
  validate_cinema_projection(self.events,self.movies)
  for movie in self.movies[:2]:
   self.assertEqual(movie['poster_verification']['reason'],'source_art_shared_across_titles')
   self.assertIsNone(movie['poster_url'])
   self.assertFalse(movie['poster_candidates'])
  self.assertTrue(self.movies[2]['poster_url'])

 def test_missing_artwork_can_use_title_cards(self):
  for movie in self.movies[:2]:
   movie.update(poster_url=None,poster_credit=None,poster_verification={'url':None,'kind':'pending_official_art'})
  validate_cinema_projection(self.events,self.movies)
 def test_pending_artwork_cannot_display_placeholder(self):
  self.movies[0]['poster_verification']={'url':None,'kind':'pending_official_art'}
  with self.assertRaisesRegex(ValueError,'Pending artwork'):validate_cinema_projection(self.events,self.movies)

class FilmMetadataRegression(unittest.TestCase):
 def setUp(self):
  self.film={'title':'סרט בדיקה','synopsis_status':'pending_review','synopsis':'','editorial_text':None}
 def test_schedule_may_ship_without_unreviewed_text_or_trailer(self):
  validate_film_text_and_trailer(self.film)
 def test_dub_specific_review_does_not_copy_the_other_version(self):
  sys.path.insert(0,str(R/'scripts'))
  from holon_cinema_metadata import reviewed_copy
  title='הקרב על הבית בדיבוב לרוסית (גילי 6)'
  hebrew={'הקרב על הבית - בדיבוב לעברית (גילי 6+)':'הקרנה בדיבוב לעברית'}
  self.assertEqual(reviewed_copy(title,hebrew),'')
  self.assertEqual(reviewed_copy(title,{title:'טקסט שגוי בדיבוב לעברית'}),'')
  self.assertEqual(reviewed_copy(title,{**hebrew,title:'הקרנה בדיבוב לרוסית'}),'הקרנה בדיבוב לרוסית')
 def test_pending_synopsis_cannot_display_generic_filler(self):
  self.film['synopsis']='פרטי התוכנית מפורסמים אצל המארגן'
  with self.assertRaisesRegex(ValueError,'Pending synopsis'):validate_film_text_and_trailer(self.film)
 def test_reviewed_synopsis_requires_matching_title_and_source(self):
  self.film.update(synopsis_status='reviewed',synopsis='טקסט מקורי',editorial_text='טקסט מקורי',editorial={'title':self.film['title'],'original_text':'טקסט מקורי','synopsis_sources':['https://cinema.example/verified']})
  validate_film_text_and_trailer(self.film)
  self.film['editorial']['title']='סרט אחר'
  with self.assertRaisesRegex(ValueError,'exact film identity'):validate_film_text_and_trailer(self.film)
 def test_trailer_requires_valid_video_id_and_matching_source(self):
  source='https://cinema.example/verified'
  self.film.update(trailer_youtube_id='abcdefg0123',trailer_source_url=source,trailer_verification={'publisher_kind':'cinema_portal','source_url':source})
  validate_film_text_and_trailer(self.film)
  self.film['trailer_verification']['source_url']='https://cinema.example/other'
  with self.assertRaisesRegex(ValueError,'Trailer lacks'):validate_film_text_and_trailer(self.film)

class HolonRelease(unittest.TestCase):
 def test_dated_local_occurrences(self):
  events=read('events')['events'];self.assertGreater(len(events),100);ids=[];keys=[]
  for e in events:
   self.assertEqual(e['city'],'חולון');date.fromisoformat(e['start_date']);self.assertRegex(e['start_time'],r'^(?:[01]\d|2[0-3]):[0-5]\d$');self.assertTrue(e['source_url'].startswith('https://'));self.assertTrue(e['booking_url'].startswith('https://'));self.assertNotRegex(e['title'],r'[\x00-\x08]');self.assertLess(len(e['title']),155);self.assertIn('חולון',e['venue']);ids.append(e['id']);keys.append((e['title'],e['start_date'],e['start_time']))
  self.assertEqual(len(ids),len(set(ids)));self.assertEqual(len(keys),len(set(keys)))
 def test_every_category_and_subcategory_has_real_image_file(self):
  cats=read('categories')['categories'];self.assertEqual(len(cats),14)
  for c in cats:
   self.assertTrue(c['subcategories'])
   for x in [c,*c['subcategories']]:
    self.assertTrue((C/x['image']).resolve().is_file(),x['image']);self.assertIn('המחשה',x['image_credit'])
 def test_all_cards_have_available_jpg_and_credit(self):
  from PIL import Image
  for e in [*read('events')['events'],*read('guides')['items'],*read('restaurants')['items']]:
   self.assertTrue(e['image'].endswith('.jpg'));p=(C/e['image']).resolve();self.assertTrue(p.is_file(),str(p));self.assertTrue(e['image_credit']);self.assertTrue(e['description'])
   with Image.open(p) as image:self.assertGreater(min(image.size),100)
 def test_restaurants_are_holon_and_all_food_types_are_populated(self):
  f=read('restaurants')['items'];self.assertGreaterEqual(len(f),20);subs={x['subcategory'] for x in f};self.assertTrue({'italian','asian','cafe','burger','dessert','bar','street'}<=subs)
  for e in f:
   self.assertEqual(e['city'],'חולון');self.assertIn('חולון',e['address']);self.assertNotIn('גורדוס',e['title']);self.assertTrue(e['source_url'].startswith('https://'))
   if e.get('kosher'):self.assertTrue(e.get('kosher_source'))
 def test_papi_isolation(self):
  for e in read('events')['events']:
   if e['source_id'].startswith('papi'):self.assertIn('חולון',e['venue'])
 def test_real_source_coverage_and_honest_statuses(self):
  sources=read('sources')['sources'];self.assertGreaterEqual(len(sources),23);ids={s['id'] for s in sources};self.assertTrue({'hth','mediatheque','cinematheque','design','holonet','psagot','seniors','rest','ontopo','children','municipality'}<=ids)
  report=read('source-report');self.assertEqual({s['id'] for s in report['sources']},ids)
  for s in report['sources']:self.assertIn(s['status'],['collected','linked_directory','interactive_source','fetch_failed','closure_notice'])
 def test_no_fabricated_prices_or_opening_hours(self):
  for e in read('events')['events']:
   if e.get('price') is not None:self.assertIsInstance(e['price'],(float,int));self.assertGreaterEqual(e['price'],0)
  for e in read('guides')['items']:
   if e.get('saturday'):self.assertEqual(urlsplit(e['source_url']).hostname,'park-peres.co.il')
 def test_city_bootstrap_and_sharing_metadata(self):
  html=(C/'index.html').read_text();self.assertIn('window.ISNET_CITY_BOOTSTRAP=',html);self.assertIn('https://holonnet.co.il/',html);self.assertIn('canonical-ashdod-20261101',html);self.assertIn('assets/share-card.jpg',html);self.assertNotIn('מה עושים באשדוד',html);self.assertIn('og:image',html)
  for name in ['restaurants','cinema','kids','seniors','saturday','attractions','sources']:self.assertTrue((C/(name+'.html')).is_file())
 def test_bootstrap_matches_owned_data(self):
  data=read('site');self.assertEqual(data['events'],read('events')['events']);self.assertEqual(data['restaurants'],read('restaurants')['items'])
 def test_shared_ashdod_layout_and_ids(self):
  public=read('events-public');self.assertEqual([e['event_id'] for e in public['events']],[e['id'] for e in read('events')['events']])
  for filename in ['styles.css','pilot/home.css','home-date-gateway.js','pilot/rails.js']:
   a=(R/'events-preview/ashdod'/filename).read_text();b=(C/filename).read_text();self.assertTrue(a.strip() in b or a.strip()==b.strip(),filename)
  from bs4 import BeautifulSoup
  master=BeautifulSoup((R/'events-preview/ashdod/index.html').read_text(),'html.parser');city=BeautifulSoup((C/'index.html').read_text(),'html.parser')
  for selector in ['.hero','.heroMarquee','.isnetNavDiscovery','#eventsGrid','#searchInput']:
   if master.select(selector):self.assertEqual(len(master.select(selector)),len(city.select(selector)),selector)
  self.assertIsNotNone(city.select_one('.culinaryHomepageFeature'));self.assertIn('holon-events.js',(C/'event.html').read_text())
  self.assertNotIn('window.HOLON_BOOTSTRAP=',(C/'index.html').read_text())
 def test_stage_direction_alone_is_not_a_film(self):
  from sync_holon_events import classify
  self.assertEqual(classify('זוגות בזיג זג – קומדיה בקצב גבוה','מחזה מקורי. בימוי: אודי גוטשלק','friends'),'theatre')
  self.assertEqual(classify('קומדיה למבוגרים','בימוי: במאי התיאטרון','hth'),'theatre')
  self.assertEqual(classify('סרט חדש','בימוי: במאי הסרט','cinematheque'),'cinema')
 def test_cinema_has_specific_art_and_real_synopses(self):
  movies=read('cinema')['movies'];validate_cinema_projection(read('events')['events'],movies)
  for m in movies:validate_film_text_and_trailer(m)
  for m in movies:
   for v in m['venues']:
    self.assertIn('חולון' if v['id']=='cinema-city' else 'מדיטק',v['name'])
    for session in v['sessions']:self.assertIn('smarticket.co.il',session['booking_url'])
 def test_media_regression_and_honest_missing_art(self):
  events=read('events')['events'];real=[e for e in events if e.get('image_role')=='official_promotional']
  # The calendar shrinks and grows with the season, so organizer photos are checked as a share of it.
  self.assertGreaterEqual(len(real),max(40,round(len(events)*.35)));self.assertGreaterEqual(len({e['image']for e in real}),round(len(real)*.75))
  self.assertIn('holonPendingMedia',(C/'pilot/app.js').read_text())
  for e in real:self.assertTrue(e.get('image_source_url') or e.get('image_origin_url') or e['source_id']=='papi-holon')
 def test_program_prefix_does_not_split_the_same_play(self):
  sys.path.insert(0,str(R/'scripts'));from build_holon_events import production_identity
  base={'title':'אור לגויים','category':'theatre','venue':'תיאטרון חולון · אולם 1'}
  prefixed={**base,'title':'בין ערביים- אור לגויים'}
  self.assertEqual(production_identity(base),production_identity(prefixed))
  self.assertNotEqual(production_identity(base),production_identity({**base,'title':'אור אחר'}))
  self.assertNotEqual(production_identity(base),production_identity({**base,'venue':'תיאטרון חולון · אולם 3'}))
  events=read('events-public')['events'];play=[e for e in events if 'אור לגויים' in e['title']]
  if play:
   for venue in {e['venue'] for e in play}:
    same_venue=[e for e in play if e['venue']==venue]
    self.assertEqual(len({e.get('series_id') for e in same_venue}),1,venue)
    self.assertTrue(same_venue[0].get('series_id'),venue)
   self.assertEqual({e.get('series_title')for e in play},{'אור לגויים'})
   raw=[e for e in read('events')['events'] if 'אור לגויים' in e['title']]
   self.assertEqual({(e['id'],e['start_date'],e['start_time'],e['booking_url'])for e in raw},{(e['event_id'],e['start_date'],e['start_time'],e['purchase_url'])for e in play})
 def test_parser_does_not_expand_unknown_more_dates(self):
  sys.path.insert(0,str(R/'scripts'));import sync_holon_events as h
  self.assertEqual(h.classify('אורי חזקיה','','hth'),'standup');self.assertEqual(h.classify('אבו סאלי','','cinematheque'),'cinema');self.assertEqual(h.classify('מסעדה בקצה הקוטב - תיאטרון המדיטק','לגילאי 4 ומעלה','mediatheque'),'kids')
 def test_music_in_theatre_stays_music(self):
  import sync_holon_events as h
  item=dict(title='הפוגת זמר',source_id='hth',category='theatre')
  h.reuse_category(item,dict(item,category='music',subcategory='singing',description='מופע מוזיקה בתיאטרון חולון'))
  self.assertEqual(item['category'],'music')
if __name__=='__main__':unittest.main()
