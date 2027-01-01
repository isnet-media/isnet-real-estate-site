const assert=require('node:assert/strict');
const q=require('../events-preview/shared/event-overlay.js').integrity;
const base={city:'אשדוד',start_date:'2027-01-09',start_time:'21:00',category:'standup'};
for(const [title,venue,otherTitle,otherVenue] of [
 ['דניאל חן','בית יד לבנים אשדוד','דניאל חן','יד לבנים אשדוד'],
 ['פיטר פן','מרכז קהילתי טנה -אולם קטן','פיטר פן','מרכז קהילתי טנה -אולם קטן שבזי 3 אשדוד'],
 ['לילה ברומא','המשכן לאמנויות הבמה אשדוד','לילה ברומא – קונצרט של תשוקה איטלקית','המשכן לאמנויות הבמה אשדוד']
]){
 const a={...base,event_id:'a',title,venue},b={...base,event_id:'b',title:otherTitle,venue:otherVenue};
 if(title==='פיטר פן')b.venue_institution_id='ironit_tene';
 const rows=q.reconcile([a,b]);
 assert.equal(rows.length,1);
 for(const id of ['a','b'])assert.equal(q.resolve([a,b],id).event_id,rows[0].event_id);
 for(const change of [{start_time:'21:30'},{start_date:'2027-01-10'},{venue:'אולם אחר',venue_institution_id:null},{title:'מופע אחר'}])
   assert.equal(q.reconcile([a,{...b,...change}]).length,2);
 assert.equal(q.reconcile([{...a,venue:venue+' אולם 1'},{...b,venue:otherVenue+' אולם 2'}]).length,2);
}
console.log('PASS Ashdod production and venue aliases, links and distinct sessions');
