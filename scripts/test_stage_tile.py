from build_stage_tile import clean_title,clean_venue,rows,from_holon
import json,subprocess
base={'event_id':'a','category':'music','start_date':'2027-01-05','start_time':'20:30','title':'מופע','venue':'היכל - אשדוד','image_url':'https://x.co/a.jpg','image_verified':True,'image_publishable':True}
make=lambda **k:{**base,**k}
assert clean_title('אור לגויים- עונת המנויים 26-27')=='אור לגויים'
assert clean_title('גאלה חגיגי – Праздничный')=='גאלה חגיגי'
assert clean_venue('מתנ&quot;ס דיונה, אשדוד אשדוד','אשדוד')=='מתנ"ס דיונה'
assert clean_venue('מוזאון אשדוד לאמנות','אשדוד')=='מוזאון אשדוד לאמנות'
assert clean_venue('מרכז קהילתי ספרא -לא מסומן רח\' אב 4 אשדוד','אשדוד')=='מרכז קהילתי ספרא'
day='2027-01-01'
assert [r['id'] for r in rows([make()],day)]==['a'] and rows([make()],day)[0]['v']=='היכל'
for bad in ({'image_url':None},{'image_verified':False},{'source_image_kind':'illustration'},{'image_represents_event':False},{'start_date':'2026-12-31'},{'start_date':'2027-06-01'},{'start_time':''},{'status':'cancelled'},{'publication_status':'hidden'},{'category':'kids'},{'duplicate_of':'z'},{'image_url':'/events-preview/media-bank/defaults/standup.webp'}):
    assert rows([make(**bad)],day)==[],bad
assert len(rows([make(),make(event_id='b',title='מופע אחר')],day))==1,'same hall and hour is one show'
assert len(rows([make(),make(event_id='b',start_date='2027-01-06')],day))==1,'a show appears once, nearest date'
holon={'id':'h','category':'theatre','start_date':'2027-01-05','start_time':'20:30','title':'הצגה','venue':'תיאטרון חולון · אולם 2','image':'assets/events/x.jpg','image_role':'official_promotional'}
got=rows([from_holon(holon)],day,'חולון')
assert got[0]['i']=='https://isnet.co.il/events-preview/holon/assets/events/x.jpg' and got[0]['v']=='תיאטרון חולון, אולם 2'
assert rows([from_holon({**holon,'image_role':'illustration'})],day,'חולון')==[]
# The repeated Makore children's poster must never represent another show.
out=subprocess.run(['node','-e',"const q=require('./events-preview/shared/event-overlay.js').integrity;for(const u of ['https://images.makore.co.il/events/x/937027352d2036a9a67ae49336a4101b1d56236242d2218ae297103b6ee96375.webp','/events-preview/media-bank/cards/546a51217296ababa2b55158.webp']){const e=q.sanitize({event_id:'x',title:'t',image_url:u,image_verified:true,image_publishable:true});if(e.image_url||q.safeImage(e))process.exit(1)}"])
assert out.returncode==0
print('stage tile: ok')
