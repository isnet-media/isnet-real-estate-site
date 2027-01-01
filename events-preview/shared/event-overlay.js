(function(root){
  'use strict';
  const fields=['title','short_pitch','long_description','category','subcategory','start_date','end_date','start_time','venue','address','purchase_url','youtube_id','image_credit','image_publishable','image_verified','image_url','thumbnail_url','age_min','age_max','organizer','accessibility','contact_phone','content_source_url','ticket_status'];
  const same=(a,b)=>JSON.stringify(a??null)===JSON.stringify(b??null);
  function merge(base={},payload={}){
    const out={...base,...payload};
    if(payload.overlay_version===2){
      const locked=new Set(payload.locked_fields||[]);
      for(const key of fields)if(!locked.has(key)){
        if(Object.prototype.hasOwnProperty.call(base,key))out[key]=base[key];else delete out[key];
      }
    }
    if(payload.description_manual_override===true){
      const text=out.long_description||'';
      out.description=text;out.series_description=text;out.editorial_description=text;
    }
    if(payload.image_manual_override===true&&payload.image_data_url){
      out.image_url=payload.image_data_url;out.thumbnail_url=payload.image_data_url;
      out.thumbnail_ready=true;
    }
    return out;
  }
  function patch(values,baseline,previous={}){
    const locked=new Set(previous.overlay_version===2?previous.locked_fields||[]:fields.filter(k=>Object.prototype.hasOwnProperty.call(previous,k)));
    for(const key of fields)if(!same(values[key],baseline[key]))locked.add(key);
    const out={...previous,...values,overlay_version:2,locked_fields:[...locked]};
    out.category_manual_override=locked.has('category');out.subcategory_manual_override=locked.has('subcategory');
    out.description_manual_override=locked.has('long_description');
    out.image_manual_override=previous.image_manual_override===true||Boolean(values.image_data_url);
    if(out.image_manual_override)for(const key of ['image_url','thumbnail_url','image_credit','image_verified','image_publishable'])if(!out.locked_fields.includes(key))out.locked_fields.push(key);
    return out;
  }
  function visible(e){return Boolean(e)&&!["hidden","draft","archived","trashed","deleted","cancelled","canceled"].includes(e.status)&&!["draft","unpublished","hidden","archived"].includes(e.publication_status)&&e.is_active!==false;}
  const api={fields,merge,patch,visible};root.ISNET_EVENT_OVERLAY=api;
  if(typeof module==='object'&&module.exports)module.exports=api;
})(typeof window==='object'?window:globalThis);
/* Shared event identity and media safety: no fuzzy matching, no guessed times. */
(function(root){'use strict';
const norm=s=>String(s||'').replace(/&#(?:0*39|x0*27);|&apos;/gi,"'").replace(/&amp;/gi,'&').normalize('NFKC').toLowerCase().replace(/[\u0591-\u05c7]/g,'').replace(/["'״׳]/g,'').replace(/[^\p{L}\p{N}]+/gu,' ').trim().replace(/\s+/g,' ');
// 937027352d… is one Makore children's poster that the source repeats on unrelated shows; 546a51217296… is our cached card of it.
const BAD=/^data:(?!image\/(?:png|jpeg|webp);base64,)|^blob:|placeholder|no_pic|no-pic|favicon|artistshadow|eventnew\.jpg|microsoft_oauth_logo|spacer\.|blank\.|937027352d2036a9a67ae49336a4101b|546a51217296ababa2b55158/i;
const illustration=u=>/\/illustrations\/|\/defaults\//i.test(String(u||''));
let mediaRegistry={},factRegistry={};
function sourceKey(value){try{const u=new URL(value);if(!/^https?:$/.test(u.protocol))return '';u.hash='';for(const k of [...u.searchParams.keys()])if(/^(utm_|fbclid|gclid)/.test(k))u.searchParams.delete(k);if(u.pathname==='/'||/\/(?:events|calendar|tickets-culture)\/?$/.test(u.pathname)&&!u.search)return '';return decodeURIComponent(u.hostname.toLowerCase()+u.pathname.replace(/\/+$/,'')+u.search).toLowerCase()}catch{return ''}}
// Reviewed aliases: https://www.teatron.org.il/shows/עופרה/ (14.11.2026, 21:00, Ashdod).
const ofraAliases=new Set(['עפרה','עופרה','עפרה המחזמר על עופרה חזה','עפרה המחזמר על עפרה חזה','עופרה המחזמר על עופרה חזה','עופרה המחזמר על עפרה חזה','עפרה מחזמר התיאטרון העברי','עפרה תיאטרון העברי','עפרה מחזמר מרהיב על עפרה חזה','עפרה מחזמר מרהיב על עופרה חזה']);
// Only source metadata is removed. Cast, adaptations, sequels and meaningful subtitles stay intact.
function theatreTitle(value){
 let title=norm(value).replace(/תאטרון/g,'תיאטרון');
 let previous;
 do{previous=title;title=title.replace(/\s+(?:עונת (?:ה)?מנויים|סדרת (?:ה)?מנויים)(?:\s+\d{2,4}){0,2}$/,'').replace(/\s+(?:(?:תיאטרון|התיאטרון|ת)\s+(?:הקאמרי|קאמרי|בית ליסין|באר שבע|הבימה|חיפה|העברי)|בית ליסין)$/,'').trim()}while(title!==previous);
 return title||norm(value);
}
function baseTitleKey(e){if(e.category==='theatre'&&ofraAliases.has(norm(e.title)))return 'production:ofra-hebrew-theatre';return (e.category==='theatre'?theatreTitle(e.title):norm(e.title)).replace(/\s+לוח הופעות והזמנת כרטיסים$/,'').replace(/^סינדרלה מחזמר חנוכה עם נעמה סופר על$/,'סינדרלה').replace(/^פאטמה הסטנדאפיסטית הבדואית$/,'פאטמה הסטנדאפיסטית').replace(/^מרתון סטנדאפ יום רביעי חגיגה פאצו בר$/,'מרתון סטנדאפ יום רביעי חגיגה').replace(/\s+(?:במופע סטנדאפ|במופע סטנד אפ|מופע סטנדאפ|סטנדאפ|סטנד אפ)(?: חדש)?$/,'').replace(/\s+(?:התיאטרון העברי|תיאטרון בית ליסין|תיאטרון הקאמרי|חנוכה 2026)$/,'').trim()}
// Exact reviewed alternatives only. These never strip a cast name or guess from image similarity.
const reviewedProductions=[
 // Official Mishkan booking confirms 7 Dec 2026, 17:30. The second title only
 // repeats the venue after a separator; preserve both source IDs and offers.
 {id:'hipazon-sipur-hanes-2026',titles:['משכן אומנויות הבמה אשדוד - סיפור הנס חיפזון וזהירון חנוכה','משכן אומנויות הבמה אשדוד - סיפור הנס חיפזון וזהירון חנוכה | המשכן לאמנויות הבמה אשדוד'],source:'https://mishkan-ashdod.smarticket.co.il/סיפור_הנס/?id=8223'},
 {id:'dragon-keepers-2026',titles:['שומרי הדרקונים - חנוכה 2026','שומרי הדרקונים - מחזמר הרפתקאות - חנוכה 2026'],source:'https://sababa.events/he/event/khraniteli-drakonov-priklyuchencheskiy-myuzikl-khanuka-2026/ashdod/'},
 {id:'daniel-styopin-standup',titles:['דניאל סטיופין ("קופה ראשית") - מופע סטנדאפ','דניאל סטיופין במופע סטנדאפ'],source:'https://tickets.mevalim.co.il/event/XWqbBU_QbiHlpJ6'},
 {id:'imi-generalit-musical',titles:['אמי הגנרלית - התיאטרון העברי','אמי הגנרלית - מחזמר','אמי הגנרלית - המחזמר'],source:'https://www.teatron.org.il/shows/אמי-הגנרלית-מחזמר/'},
 {id:'fiddler-hebrew-theatre',titles:['כנר על הגג - התיאטרון העברי','כנר על הגג - מחזמר תיאטרון העברי'],source:'https://www.teatron.org.il/shows/כנר-על-הגג-המחזמר/'},
 {id:'voca-people-20',titles:['VOCA PEOPLE ווקה פיפל','voca people - ווקה פיפל - הסנסציה הבינלאומית חוגגת 20'],source:'https://htrl.co.il/show/voca-people-ווקה-פיפל/'},
 {id:'yonatan-gruber-ze-ma-yesh',titles:['יונתן גרובר - זה מה יש','יונתן גרובר - סטנדאפ'],source:'https://www.heichalbair.co.il/יונתן_גרובר_-_סטנדאפ/?id=3139'},
 // Both official listings identify the same Ashdod performance (12 Nov 2026, 20:30, Mishkan).
 {id:'nova-andalusian-ashdod-2026',titles:['נוּבָּה חדשה','נוֹבָּה חדשה - הדור הבא של המוזיקה האנדלוסית'],source:'https://tickets.mevalim.co.il/event/u7D6qOMHCmG7pOx'}
];
// Editorially verified aliases: same production, exact original city/venue/date/time in primary show boards.
// The occurrence matcher still requires identical date, time and venue; source IDs and offers are retained.
reviewedProductions.push(
 {id:'dragon-keepers-2026',titles:['שומרי הדרקונים'],source:'https://friends-hist.co.il/show/שומרי-הדרקונים/'}, // Ashdod 2026-11-29 18:30
 {id:'high-school-drama-2026',titles:['היי סקול דרמה - האקדמיה למדעי היוטיוב - חנוכה 2026','היי סקול דרמה – האקדמיה למדעי היוטיוב – חנוכה 2026 – משפחת טרסוב'],source:'https://friends-hist.co.il/show/היי-סקול-דרמה-האקדמיה-למדעי-היוטיוב-ח/'}, // Ashdod 2026-12-16 17:30
 {id:'nuclear-marriage-comedy-2026',titles:['נישואים גרעיניים','נישואים גרעיניים - קומדיה זוגית פרועה','נישואים גרעיניים - הצגת הבידור שתחסוך לכם טיפול זוגי'],source:'https://friends-hist.co.il/show/נישואים-גרעיניים/'}, // Ashdod 2026-12-19 21:00
 {id:'imi-generalit-musical',titles:['אמי הגנרלית – המחזמר! – התיאטרון העברי'],source:'https://friends-hist.co.il/show/אימי-הגנרלית-המחזמר/'}, // Ashdod 2027-01-16 21:00
 {id:'roni-sasson-comedy-bar',titles:['רוני ששון במופע סטנדאפ','רוני ששון במופע סטנד אפ – קומדי בר'],source:'https://friends-hist.co.il/show/רוני-ששון-במופע-סטנד-אפ-קומדי-בר/'}, // Rishon 2026-11-06 22:00
 {id:'daniel-cohen-comedy-bar',titles:['דניאל כהן במופע סטנדאפ','דניאל כהן במופע סטנד אפ – קומדי בר'],source:'https://friends-hist.co.il/show/דניאל-כהן-במופע-סטנד-אפ/'}, // Rishon 2026-11-20 22:00
 {id:'nova-andalusian-rishon-2026',titles:['נובה חדשה התזמורת האנדלוסית','נובה חדשה – התזמורת האנדלוסית אשדוד'],source:'https://friends-hist.co.il/show/נובה-חדשה-התזמורת-האנדלוסית-אשדוד/'} // Rishon 2026-11-22 20:30
);
// FRIENDS, the official Mishkan board and the linked booking listing were read on 12 Nov 2026.
// Exact same production/cast at Mishkan Ashdod, 26 Dec 2026 21:00; retain both booking IDs.
reviewedProductions.push({id:'toc-toc-tomix-2026',titles:['טוק טוק – קומדיה אובססיבית','טוק טוק – קומדיה אובססיבית – Toc-toc'],source:'https://friends-hist.co.il/show/טוק-טוק-קומדיה-אובססיבית/'});
// Primary venue page reviewed 13 Nov 2026: same named cast, 3 Dec 2026,
// 21:00 at Heichal Rishon. Keep both original IDs, source titles and offers.
reviewedProductions.push({id:'lets-not-talk-yael-guy-2026',titles:['בוא לא נדבר על זה','בוא לא נדבר על זה - המופע של יעל בר זוהר וגיא זו ארץ | בוא לא נדבר על זה-יעל בר זהר וגיא זוארץ • חמישי 03/12/2026'],source:'https://htrl.co.il/show/בוא-לא-נדבר-על-זה-2/'});
// Source-matched Ashdod aliases (same scheduled occurrence and venue); preserve both IDs and ticket links.
// Makore and Mevalim: 2 Dec 2026, 18:30, Beit Yad Labanim, Ashdod.
reviewedProductions.push({id:'plastelina-mi-ani-2026',titles:['פלסטלינה בצבעים - מי אני באמת','פלסטלינה בצבעים- מי אני באמת מחזמר על הרצון להשתייך ועל החופש להיות מי שאנחנו'],source:'https://www.makore.co.il/event/פלסטלינה-בצבעים-מי-אני-באמת-מחזמר-על-הרצון-להשתיי--e1f48616'});
// Two entries of the same Mishkan production: 1 Feb 2027, 20:30, Ashdod.
reviewedProductions.push({id:'muteret-lekol-adam-2027',titles:['מותרת לכל אדם- תיאטרון באר שבע','מותרת לכל אדם'],source:'https://live.tickchak.co.il/event/ernPGdJDj'});
// Same Sababa source and Mishkan slot (16 Jan 2027, 21:00); the longer board title is another alias.
reviewedProductions.push({id:'imi-generalit-musical',titles:['אמי הגנרלית - מחזמר - תיאטרון העברי'],source:'https://sababa.events/he/event/moya-mat-generalsha-myuzikl/ashdod/'});
// FRIENDS and Mevalim listings: Ayelet Metayelet, 19 Jan 2027 17:30 at Diona, Ashdod.
reviewedProductions.push({id:'ayelet-metayelet-2027',titles:['איילת מטיילת','איילת מטיילת - הצגה חדשה ע"פ רב המכר של רינת הופר'],source:'https://friends-hist.co.il/show/איילת-מטיילת/'});
// Official Mishkan subscription listing: same performance on each of 2 and 6 Feb 2027;
// occurrence matcher still requires exact day/time/venue, so distinct performances stay separate.
reviewedProductions.push({id:'muteret-lekol-adam-2027',titles:['מותרת לכל אדם- עונת המנויים 26-27'],source:'https://www.mishkan-ashdod.co.il/event.asp?event=5652'});
// Mevalim spelling variant, same Mishkan Ashdod slot as the official subscription record (3 Feb 2027, 20:30).
reviewedProductions.push({id:'muteret-lekol-adam-2027',titles:['מותרת לכל אדם - תאטרון באר שבע'],source:'https://www.mishkan-ashdod.co.il/event.asp?event=5652'});
// Rishon LeZion: reviewed source variants. Same city, hall, date and time are always required by sameOccurrence().
// Official Heichal Hatarbut lists 27 Dec 2026 at 17:30 with Naama Super Al.
reviewedProductions.push({id:'back-to-light-naama-2026',titles:['בחזרה אל האור – חנוכה 2026','בחזרה אל האור – נעמה סופר על – חנוכה 2026'],source:'https://htrl.co.il/show/בחזרה-אל-האור-חנוכה-2026/'});
// Bravo confirms the 19 Jan 2027 Gili Shohat / Niki Goldstein concert, 20:30 in Heichal Meir Nitzan.
reviewedProductions.push({id:'gili-shohat-niki-2027',titles:['גיל שוחט','גיל שוחט מארח את ניקי גולדשטיין'],source:'https://kupatbravo.co.il/announce/87949'});
// Exact performer, same date/time/venue; retain each originating ticket ID.
reviewedProductions.push({id:'adir-miller-rishon-2027',titles:['אדיר מילר','אדיר מילר בהיכל התרבות ראשון לציון'],source:'https://www.makore.co.il/event/אדיר-מילר--cfd97607'});
// FRIENDS venue: 11 Mar 2027 21:00; hosted board adds the hall to the name.
reviewedProductions.push({id:'daniel-styopin-rishon-2027',titles:['דניאל סטיופין','דניאל סטיופין ב-Friends ראשון לציון'],source:'https://friends-hist.co.il/show/דניאל-סטיופין/'});
// FRIENDS 20 Mar 2027 11:30, exact Hansel & Gretel children's performance.
reviewedProductions.push({id:'hansel-gretel-friends-2027',titles:['עמי ותמי','עמי ותמי - הצגת ילדים'],source:'https://www.hakartis.co.il/event/עמי-ותמי/'});
const reviewedTitleKeys=new Map(reviewedProductions.flatMap(p=>p.titles.map(t=>[norm(t),'production:'+p.id])));
// Verified primary venue occurrence: https://www.mishkan-ashdod.co.il/event.asp?event=5662
// Another performance at 09:30 must remain separate. Match only the two reviewed source IDs.
const naamanMishkanIds=new Set(['tickchak_as_3f58d78733a59e32e4','mevalim_as_135023']);
// Primary organizer/venue cross-checks. Each pair is limited to these two IDs and this exact venue and slot.
const rishonReviewedPairs=[
 {"key": "slot-board_e005f01292b2f45d15", "day": "2027-01-12", "time": "20:00", "venue": "mishkan_ashdod", "members": [["board_e005f01292b2f45d15", "Huun Huur Tu"], ["local_65617ebf57df69bce1c5a4", "HUUN HUUR TU — סיבוב הופעות גדול בישראל"]]},
 {"key":"reviewed-rishon_friends_3e822adb7b2e17b7ed05","day":"2027-03-12","time":"22:00","venue":"rishon_friends","members":[["rishon_friends_3e822adb7b2e17b7ed05","אורי ברויר- סטנדאפ"],["rishon_tickchak_04f82718ae94f0ab4e15","אורי ברויר באולם מופת ראשון לציון"]]},
 {"key":"reviewed-auto_ri_a8d1626ef9872c959e88","day":"2027-05-08","time":"21:00","venue":"htrl","members":[["auto_ri_a8d1626ef9872c959e88","אודי כגן"],["rishon_tickchak_bb82a4c05296cb659c65","אודי כגן בהיכל התרבות ראשון לציון"]]},
 {"key":"reviewed-holon-4cf4e17edf5526b4","day":"2027-01-02","time":"21:30","venue":"holon-theatre:room2","members":[["holon-4cf4e17edf5526b4","דניאל כהן במופע סטנד אפ"],["holon-f5c21d3fe46951cb","דניאל כהן במופע סטנד אפ – קומדי בר"]]},
 // Keep the Hanukkah musical separate from the January ballet at the same venue.
 {"key":"rishon-cinderella-hanukkah-2026","day":"2026-12-27","time":"17:30","venue":"htrl","members":[["auto_ri_7e8cfd70075e79bee52e","סינדרלה"],["rishon_makore_a717e7f6dbfdd87ac209","סינדרלה - חנוכה 2026"],["mevalim_ri_1eefd1529c92d3ae","סינדרלה — מחזמר חנוכה עם נעמה סופר על"]],"source":"https://www.makore.co.il/event/סינדרלה-חנוכה-2026--1b822909"},
 {"key":"reviewed-ashdod-makore_as_a26730d6ed49abd28e","day":"2027-01-05","time":"20:00","venue":"ironit_diyona","members":[["makore_as_a26730d6ed49abd28e","מוני מושונוב | פס הקול הישראלי"],["board_c51f26873f69d70f1f","מוני מושונוב פס הקול הישראלי - לשיר עם הקומיקאים הגדולים"],["board_2b7eb71678bdaaadc6","ערב זמר – מוני מושונוב"]],"source":"https://www.makore.co.il/event/מוני-מושונוב-פס-הקול-הישראלי--9daef8aa"},
 {"key":"reviewed-ashdod-makore_as_313192f1cdf0d1bf3e","day":"2027-02-02","time":"20:00","venue":"ironit_diyona","members":[["makore_as_313192f1cdf0d1bf3e","דרור קרן – כל העולם במה"],["board_243148d0d04c6daf8c","דרור קרן כל העולם במה - לשיר עם הקומיקאים הגדולים"]],"source":"https://www.makore.co.il/event/דרור-קרן-כל-העולם-במה--eb6cecb0"},
 {"key":"reviewed-ashdod-board_0349815256fe0800de","day":"2027-02-07","time":"17:30","venue":"mishkan_ashdod","members":[["board_0349815256fe0800de","כספיון - התאטרון השחור- 2027"],["board_bea0c4200992119c69","כספיון — התאטרון השחור — 2027 עפ\"י ספרו של פאול קור"],["mevalim_as_132952","כספיון - התיאטרון השחור"],["sababa_as_c0f3e2c25ce926cd95","כספיון - התאטרון השחור"]],"source":"https://sababa.events/he/event/kaspion-teatr-nadneda/ashdod/"},
 {"key":"reviewed-ashdod-makore_as_9163e13b0877914e49","day":"2027-03-16","time":"20:00","venue":"ironit_diyona","members":[["makore_as_9163e13b0877914e49","ציפי שביט – השירים שגדלנו עליהם"],["board_2ccdc8d1a3a8167296","ציפי שביט השירים שגדלנו עליהם - לשיר עם הקומיקאים הגדולים"]],"source":"https://www.makore.co.il/event/ציפי-שביט-השירים-שגדלנו-עליהם--60ab24ef"},
 {"key":"reviewed-ashdod-auto_as_eefd94726e060dae25dd","day":"2027-05-13","time":"20:30","venue":"mishkan_ashdod","members":[["auto_as_eefd94726e060dae25dd","אלכס חולה אהבה - קומדיה רומנטית"],["board_96ae75f5dd882ba0c5","אלכס חולה אהבה - קומדיה רומנטית עפ\"י סרטו של בועז דוידזון"]],"source":"https://tickets.mevalim.co.il/event/nNB4AawUxIc59mu"},
 {"key":"reviewed-rishon-lezion-rishon_makore_49071957d0e88d12191a","day":"2027-01-11","time":"15:45","venue":"htrl","members":[["rishon_makore_49071957d0e88d12191a","מותק FOREVER"],["board_f25c841e746cfef4b3","מותק FOREVER- חנוכה- ילדים"]],"source":"https://www.makore.co.il/event/מותק-forever--dd92e26e"},
 {"key":"reviewed-rishon-lezion-auto_ri_558a219d1052b39696d6","day":"2027-01-27","time":"20:30","venue":"htrl","members":[["auto_ri_558a219d1052b39696d6","יום המזל שלי"],["board_a7385e84ad7f8addc4","יום המזל שלי – בית ליסין"]],"source":"https://htrl.co.il/show/%d7%99%d7%95%d7%9d-%d7%94%d7%9e%d7%96%d7%9c-%d7%a9%d7%9c%d7%99/"},
 {"key":"reviewed-rishon-lezion-board_5d3784a3a03f1cec76","day":"2027-03-02","time":"20:30","venue":"rishon_friends","members":[["board_5d3784a3a03f1cec76","ציקי – מופע בידור מוגזם"],["board_d520c9c58243e698b6","ציקי - מופע בידור מוגזם | ציקי • שלישי 02/03/2027"]],"source":"https://friends-hist.co.il/show/%D7%A6%D7%99%D7%A7%D7%99/"},
 {
  "key": "reviewed-rishon-0",
  "day": "2027-01-06",
  "time": "20:30",
  "venue": "htrl",
  "members": [
   [
    "rishon_makore_0513a3610e840cb115ac",
    "קרוב לבית התזמורת האנדלוסית"
   ],
   [
    "board_de2ec24e7b756c92cd",
    "\"קרוב לבית\" – התזמורת האנדלוסית ושמעון בוסקילה"
   ],["auto_ri_01e7fa6db30e906a4b31","\"קרוב לבית\" - התזמורת האנדלוסית ושמעון בוסקילה"],["auto_ri_70dedb798d17a8edcbe3","קרוב לבית התזמורת האנדלוסית"],["rishon_makore_f169e925789af6cc234a","שמעון בוסקילה – קרוב לבית"]
  ],
  "source": "https://andalusit.smarticket.co.il/שמעון_בוסקילה___קרוב_לבית?id=1847"
 },
 {
  "key": "reviewed-rishon-1",
  "day": "2027-01-26",
  "time": "20:30",
  "venue": "htrl",
  "members": [
   [
    "board_6bb909814248333e75",
    "Gennady Khazanov"
   ],
   [
    "board_e507ed84cfda65ed7b",
    "Gennady Khazanov | היכל התרבות ראשון לציון"
   ]
  ],
  "source": "https://friends-hist.co.il/show/gennady-khazanov/"
 },
 {
  "key": "reviewed-rishon-2",
  "day": "2027-01-28",
  "time": "21:30",
  "venue": "htrl",
  "members": [
   [
    "board_92076c57d007fc02e7",
    "אורן זוזל במופע סטנד אפ – קומדי בר"
   ],
   [
    "mevalim_ri_134387",
    "אורן זוזל במופע סטנדאפ"
   ],
   ["board_92076c57d007fc02e7","אורן זוזל במופע סטנד אפ"],["board_6257a6324aef9bbd8e","אורן זוזל במופע סטנד אפ – קומדי בר"]
  ],
  "source": "https://htrl.smarticket.co.il/אורן_זוזל/?id=9358"
 },
 {
  "key": "reviewed-rishon-3",
  "day": "2027-02-11",
  "time": "21:30",
  "venue": "htrl",
  "members": [
   [
    "auto_ri_ceda088d85593128364a",
    "רוני ששון במופע סטנדאפ"
   ],
   [
    "board_d05080796e4ade4fe3",
    "רוני ששון במופע סטנד אפ"
   ]
  ],
  "source": "https://htrl.smarticket.co.il/event/9364"
 },
 {
  "key": "reviewed-rishon-4",
  "day": "2027-02-20",
  "time": "11:00",
  "venue": "htrl",
  "members": [
   [
    "rishon_makore_a2ed086cff30e40dc74c",
    "פטר והזאב"
   ],
   [
    "board_5d4ca7ace9ba6c425a",
    "פטר והזאב - תיאטרון אורנה פורת"
   ],["auto_ri_02ebffc6eafa01a5a110","פטר והזאב"]
  ],
  "source": "https://porat-theater.smarticket.co.il/פטר_והזאב/?id=3916"
 },
 {
  "key": "reviewed-rishon-5",
  "day": "2027-03-11",
  "time": "21:00",
  "venue": "rishon_friends",
  "members": [
   [
    "rishon_friends_355bbe6758fd3f649b90",
    "דניאל סטיופין"
   ],
   [
    "board_83203a24e9b9606ee4",
    "דניאל סטיופין (\"קופה ראשית\") - מופע סטנדאפ"
   ]
  ],
  "source": "https://tickets.friends-hist.co.il/דניאל_סטיופין_3400/?id=20433"
 }
];
const rishonReviewedById=new Map(rishonReviewedPairs.flatMap(p=>p.members.map(([id,title])=>[id+"|"+norm(title),{p,title}])));
function rishonReviewedKey(e){
 const row=rishonReviewedById.get(e.event_id+"|"+norm(e.title));
 if(!row)return '';
 const {p,title}=row;
 return e.start_date===p.day&&e.start_time===p.time&&venueKey(e)===p.venue&&norm(e.title)===norm(title)?'production:'+p.key:'';
}
// Ashdod feeds often omit the institution ID. Only map reviewed venue spellings.
// Numbered rooms are appended below and remain distinct.
const ashdodVenues=new Map([
 ['יד לבנים','yadlabanim_ashdod'],['בית יד לבנים','yadlabanim_ashdod'],
 ['מרכז קהילתי טנה אולם קטן','ironit_tene'],['מרכז קהילתי עם שלום','ironit_am_shalom'],
 ['בית לברון לא מסומן','מרכז קהילתי בית לברון'],['המשכן לאמנויות הבמה הפיס','mishkan_ashdod'],
 ['hot cinema','hot-cinema']
]);
const inAshdod=e=>e.city==='אשדוד'||e.city==='ashdod';
// Exact production keys per venue. Occurrences still require identical date and time.
const ashdodProductions=new Map();
for(const [venue,key,...aliases] of [
 ["philistine_culture_museum_ashdod","הדרכה בתערוכה סיורים מודרכים לקהל הרחב","סיורים מודרכים לקהל הרחב"],
 ["mishkan_ashdod","קרוב לבית התזמורת האנדלוסית ושמעון בוסקילה","שמעון בוסקילה קרוב לבית"],
 ["hot-cinema","יעקב חמו מגיע לעשות סטנדאפ ב hot cinema","יעקב חמו מגיע לעשות סטנדאפ ב hot cinema אשדוד"],
 ["mishkan_ashdod","אגדת הטנגו העולמי מרכוס אשלה tango buenos aires","אגדת הטנגו העולמית"],
 ["mishkan_ashdod","production:imi-generalit-musical","אמי הגנרלית אשדוד"],
 ["ironit_diyona","production:ayelet-metayelet-2027","איילת מטיילת הצגה חדשה ע quot פ רב המכר של רינת הופר"],
 ["mishkan_ashdod","לילה ברומא","לילה ברומא קונצרט של תשוקה איטלקית"],
 ["ironit_diyona","מיקי אריה שאהב תות","מיקי האריה שאהב תות"],
 ["mishkan_ashdod","vivo המופע הבינלאומי מאחד על במה אחת את כל השמות הגדולים","vivo"],
 ["mishkan_ashdod","פרפר נחמד תיאטרון אורנה פורת","פרפר נחמד עונת המנויים 26 27 הצגה לבחירה"],
 ["ironit_diyona","הרפתקה בשכונה חיפזון וזהירון","חיפזון וזהירון"],
 ["mishkan_ashdod","gennady khazanov","геннадий хазанов gennady khazanov","גנאדי חזנוב ערבי יצירה"],
 ["mishkan_ashdod","production:muteret-lekol-adam-2027","מותרת לכל אדם"],
 ["mishkan_ashdod","בואי נעשה לנו חג","בואו נעשה לנו חג עונת המנויים 26 27"],
 ["ironit_diyona","production:high-school-drama-2026","היי סקול דרמה האקדמיה למדעי היוטיוב","היי סקול דרמה האקדמיה למדעי היוטיוב משפחת טרסוב"],
 ["ironit_diyona","זוגות בזיג זג","זוגות בזיג זג קומדיה בקצב גבוה"],
 ["mishkan_ashdod","רומאו ויוליה בלט פלמנקו ברצלונה","רומיאו ויוליה בלט פלמנקו ברצלונה barcelona flamenco ballet","רומיאו ויוליה הבלט הפלמנקו ברצלונה barcelona flamenco ballet"],
 ["mishkan_ashdod","משוררי הרוק מחווה לבוב דילן לאונרד כהן ופול סיימון","משוררי רוק"],
 ["mishkan_ashdod","לאס וגאס 4","las vegas 4"],
 ["ironit_diyona","מטוסי העל נוחתים בישראל ההצגה","מטוסי על נוחתים בישראל הצגה"],
 ["mishkan_ashdod","production:fiddler-hebrew-theatre","כנר על הגג"],
 ["ironit_diyona","חנן הגנן עפ רב המכר של רינת הופר","חנן הגנן הצגה חדשה עפי רב המכר של רינת הופר"],
 ["yadlabanim_ashdod","להקת קרניבנד מציגה מחווה ענקית לברברה סטרייסנד הקול של דור שלם","קרניבנד במחווה לברברה סטרייסנד"],
 ["mishkan_ashdod","היו ימים חבר","היו ימים חבר עונת המנויים 26 27"],
 ["mishkan_ashdod","con teh partiro","con te partiro עונת המנויים 26 27"],
])for(const alias of aliases)ashdodProductions.set(venue+'|'+alias,key);
function titleKey(e){
 const key=originalTitleKey(e);
 return inAshdod(e)?ashdodProductions.get(venueKey(e).split(':room')[0]+'|'+key)||key:key
}
function originalTitleKey(e){
 const rishon=rishonReviewedKey(e);if(rishon)return rishon;
 if(naamanMishkanIds.has(e.event_id)&&e.start_date==='2027-01-12'&&e.start_time==='11:30'&&venueKey(e)==='mishkan_ashdod'&&
    (norm(e.title)===norm('נאמן למקור')||norm(e.title)===norm("״נאמן למקור״ ג'קי לוי ועירן צנחני - במופע תנ״כי"))) return 'production:naaman-mishkan-20270112-1130';
 return ['theatre','music','kids','standup'].includes(e.category)&&reviewedTitleKeys.get(norm(e.title))||baseTitleKey(e)
}
function venueKey(e){const room=String(e.venue||'').match(/(?:אולם|חדר)\s*([1-9]\d*)/);const v=norm(e.venue||e.venue_name||'').replace(/(?:אולם|חדר)\s*\d+/g,'').replace(/^(?:אולם|אודיטוריום)\s+/,'');let key=e.venue_institution_id;
if(!key){for(const [re,id] of [[/שיכוני המזרח|השדרה 50/,'rishon_shikunei'],[/(?:friends|mofet|מופת).*ראשון/,'rishon_friends'],[/פלשתים/,'philisti-museum'],[/מאירהוף/,'ashdod_city_library'],[/היכל.*(?:מאיר ניצן|ראשון)|מאיר ניצן.*היכל/,'htrl'],[/דיונה/,'ironit_diyona'],[/מונארט/,'ironit_monart'],[/משכן.*אשדוד/,'mishkan_ashdod'],[/תיאטרון חולון/,'holon-theatre'],[/שטיינברג/,'holon-steinberg'],[/הוט סינמה|dream stage/,'hot-cinema'],[/סינמטק יבנה/,'yavne-cinema']])if(re.test(v)){key=id;break}}
const fallback=v.replace(/אשדוד|ראשון לציון|הרצליה|חולון|יבנה|קרית גת|קריית גת/g,'').replace(/\b(?:אולם|מופעים)\b/g,'').trim();
return String(key||(inAshdod(e)&&ashdodVenues.get(fallback))||fallback)+(room?':room'+room[1]:'')}
function groupKey(e){return (e.series_id&&e.category!=='theatre'&&!titleKey(e).startsWith('production:')?'series:'+e.series_id:'title:'+titleKey(e))+'|venue:'+venueKey(e)}
function sameProduction(a,b){return titleKey(a)===titleKey(b)&&venueKey(a)===venueKey(b)}
function safeImage(e){return Boolean(e&&e.image_url&&!BAD.test(e.image_url)&&e.image_verified===true&&e.image_publishable===true&&e.source_image_kind!=='source_placeholder'&&(e.image_represents_event!==false||e.source_image_kind==='illustration'))}
// Ticket pages checked 2027-01-01. Keep these exact corrections available
// even when a listing renders before the asynchronous fact registry loads.
const ashdodTicketFacts={
 "mevalim_as_131056":{"match":{"city":"אשדוד","title":"טריפונס","start_date":"2027-01-15","start_time":"13:00","venue":"המשכן לאמנויות הבמה אשדוד"},"fields":{"start_time":"12:30"},"source_url":"https://tickets.mevalim.co.il/event/j30kcProHSSqXsO"},
 "auto_as_88bfa1b12f98353659e1":{"match":{"city":"אשדוד","title":"טריפונס","start_date":"2027-01-15","start_time":"12:30","venue":"המשכן לאמנויות הבמה - אשדוד"},"fields":{"purchase_url":"https://tickets.mevalim.co.il/event/j30kcProHSSqXsO","ticket_url":"https://tickets.mevalim.co.il/event/j30kcProHSSqXsO"},"source_url":"https://tickets.mevalim.co.il/event/j30kcProHSSqXsO"},
 "makore_as_628cdb6405771aa264":{"match":{"city":"אשדוד","title":"חני נחמיאס – קלסיקה ישראלית","start_date":"2027-04-13","start_time":"21:00","venue":"קק\"ל 90, אשדוד, ישראל"},"fields":{"start_date":"2027-07-06","start_time":"20:00","venue":"אולם דיונה -קק\"ל 90 אשדוד","purchase_url":"https://ashdod.smarticket.co.il/event/17357","ticket_url":"https://ashdod.smarticket.co.il/event/17357"},"source_url":"https://ashdod.smarticket.co.il/event/17357"},
 "tickchak_as_6c8fc4c380bf760d9d":{"match":{"city":"אשדוד","title":"חני נחמיאס – קלסיקה ישראלית","start_date":"2027-04-13","start_time":"20:00","venue":"אולם דיונה -קק\"ל 90 אשדוד"},"fields":{"start_date":"2027-07-06","purchase_url":"https://ashdod.smarticket.co.il/event/17357","ticket_url":"https://ashdod.smarticket.co.il/event/17357"},"source_url":"https://ashdod.smarticket.co.il/event/17357"},
 "makore_as_0776e3fc9e53525346":{"match":{"city":"אשדוד","title":"גיל קופטש, משה פרסטר, אריק זילברמן - אמני הקומדי קלאב – צוחקים ושרים","start_date":"2027-07-06","start_time":"20:00","venue":"אולם דיונה -קק\"ל 90 אשדוד"},"fields":{"start_date":"2027-04-13","venue":"אולם דיונה - קק\"ל 90 אשדוד - מעודכן","purchase_url":"https://ashdod.smarticket.co.il/event/17361","ticket_url":"https://ashdod.smarticket.co.il/event/17361"},"source_url":"https://ashdod.smarticket.co.il/event/17361"},
 "makore_as_17118aa26c2d6a7540":{"match":{"city":"אשדוד","title":"שביליסט","start_date":"2027-04-06","start_time":"09:30","venue":"המשכן לאמנויות הבמה - אשדוד"},"fields":{"category":"theatre","subcategory":"theatre","title":"הגדה מרוקאית- עונת המנויים 26-27","purchase_url":"https://mishkan-ashdod.smarticket.co.il/event/8125","ticket_url":"https://mishkan-ashdod.smarticket.co.il/event/8125"},"source_url":"https://mishkan-ashdod.smarticket.co.il/event/8125"},
 "makore_as_a443cd01658da0e9ac":{"match":{"city":"אשדוד","title":"שביליסט","start_date":"2027-04-06","start_time":"11:30","venue":"המשכן לאמנויות הבמה - אשדוד"},"fields":{"category":"theatre","subcategory":"theatre","title":"הגדה מרוקאית- עונת המנויים 26-27","purchase_url":"https://mishkan-ashdod.smarticket.co.il/event/8126","ticket_url":"https://mishkan-ashdod.smarticket.co.il/event/8126"},"source_url":"https://mishkan-ashdod.smarticket.co.il/event/8126"},
};
function sanitize(e){let out={...e};
// Exact disputed Herzliya slot: venue's first-party listing confirms a SOLO standup
// (31 Dec 2026, 21:30, Heichal Ba'ir). Third-party Mevalim feed asserts a DUO.
// Hold only the conflicting third-party occurrence from public publication pending
// source correction; retain its raw record and purchase URL for editorial review.
// Verified official: https://www.heichalbair.co.il/עידן_אלתרמן_-_סטנדאפ/?id=3116
if(e.event_id==='herzliya-94323f69accb9675' && e.start_date==='2026-12-31' && e.start_time==='21:30' && e.title==='עידן אלתרמן ויעל לבנטל במופע משותף')out={...out,status:'hidden',publication_status:'hidden',source_conflict_review:'official_venue_solo_listing'};const fact=factRegistry[e.event_id]||ashdodTicketFacts[e.event_id];if(fact&&!e.human_manual_override&&Object.entries(fact.match).every(([k,v])=>e[k]===v)&&!Object.keys(fact.fields).some(k=>(e.locked_fields||[]).includes(k)||e[k+'_manual_override']))out={...out,...fact.fields,_verified_fact_repair:fact.source_url};delete out.duplicate_of;delete out._duplicate_ids;const repair=mediaRegistry[sourceKey(out.content_source_url||out.detail_source_url||out.source_url)];if(repair&&(!safeImage(out)||illustration(out.image_url))&&norm(repair.title)===norm(e.title)&&!e.image_manual_override&&!(e.locked_fields||[]).includes('image_url'))out={...out,...repair.fields};
if(BAD.test(String(out.image_url||''))){out.image_url=null;out.thumbnail_url=null;out.thumbnail_ready=false;out.image_verified=false;out.image_publishable=false;out.image_represents_event=false;out.source_image_kind='source_placeholder';}
if(BAD.test(String(out.thumbnail_url||''))){out.thumbnail_url=null;out.thumbnail_ready=false}
if(illustration(out.image_url)){out.image_represents_event=false;out.source_image_kind='illustration';out.image_credit='תמונת המחשה — לא צילום מהאירוע';}
if(out.image_represents_event===false&&out.source_image_kind!=='illustration'){out.thumbnail_url=null;out.thumbnail_ready=false}
return out}
function sameOccurrence(a,b){if(!a.start_date||!a.start_time||a.start_date!==b.start_date||a.start_time!==b.start_time)return false;const av=venueKey(a),bv=venueKey(b),sameVenue=av&&bv&&(av===bv||(av.split(':room')[0]===bv.split(':room')[0]&&(!av.includes(':room')||!bv.includes(':room'))));const sameSource=sourceKey(a.content_source_url||a.detail_source_url)&&sourceKey(a.content_source_url||a.detail_source_url)===sourceKey(b.content_source_url||b.detail_source_url);if(!sameVenue&&!((!av||!bv)&&sameSource))return false;if(titleKey(a)&&titleKey(a)===titleKey(b))return true;const u=sourceKey(a.content_source_url||a.detail_source_url),v=sourceKey(b.content_source_url||b.detail_source_url);return Boolean(u&&u===v&&norm(a.title)===norm(b.title))}
// A suspicion blocks publication for source review; it is never an automatic fuzzy merge.
function suspectedDuplicates(events){
 const slots=new Map(),pairs=[];
 for(const e of events.filter(e=>root.ISNET_EVENT_OVERLAY.visible(e)&&!e.duplicate_of&&e.start_date&&e.start_time&&venueKey(e)&&['theatre','music','standup','kids'].includes(e.category))){const k=e.start_date+'|'+e.start_time+'|'+venueKey(e);if(!slots.has(k))slots.set(k,[]);slots.get(k).push(e)}
 for(const group of slots.values())for(let i=0;i<group.length;i++)for(let j=i+1;j<group.length;j++){const a=group[i],b=group[j],x=baseTitleKey(a),y=baseTitleKey(b),short=x.length<y.length?x:y,long=x.length<y.length?y:x;if(titleKey(a)!==titleKey(b)&&(x===y||short.split(' ').length>=2&&long.startsWith(short+' ')))pairs.push([a,b])}
 return pairs;
}
function score(e){return (ashdodTicketFacts[e.event_id]&&e._verified_fact_repair?-200:0)+(e.source_content_authoritative?100:0)+(e.image_manual_override?50:0)+(e.description_manual_override?30:0)+(safeImage(e)&&!illustration(e.image_url)?20:0)+(e.purchase_url?5:0)+(e.description?2:0)-(Number(e.source_priority)||10)/100}
function reconcile(input,options={}){const unique=new Map;for(const raw of input||[]){const e=sanitize(raw),id=e.event_id||e.id,prev=unique.get(id);if(prev){if(!sameOccurrence(prev,e))throw Error('Conflicting event ID: '+id);if(score(e)>score(prev))unique.set(id,e)}else unique.set(id,e)}const all=[...unique.values()],groups=[],slots=new Map;
for(const e of all){const slot=String(e.start_date)+'|'+String(e.start_time||e.event_id||e.id),peers=slots.get(slot)||[];const g=peers.find(g=>{const known=g.filter(x=>venueKey(x));return venueKey(e)&&known.length?known.every(x=>sameOccurrence(x,e)):g.some(x=>sameOccurrence(x,e))});if(g)g.push(e);else{const fresh=[e];groups.push(fresh);peers.push(fresh);slots.set(slot,peers)}}
const canonical=new Map();for(const g of groups){g.sort((a,b)=>Number(Boolean(venueKey(b)))-Number(Boolean(venueKey(a)))||Number(venueKey(b).includes(':room'))-Number(venueKey(a).includes(':room'))||score(b)-score(a)||String(a.event_id||a.id).localeCompare(String(b.event_id||b.id)));const first=g[0],id=first.event_id||first.id;
const approved={};for(const k of [...(root.ISNET_EVENT_OVERLAY?.fields||[]),'description','series_description','editorial_description','image_represents_event','source_image_kind']){const owner=g.find(x=>(x.locked_fields||[]).includes(k)||(x.description_manual_override&&['description','long_description','series_description','editorial_description','short_pitch'].includes(k))||(x.image_manual_override&&['image_url','thumbnail_url','image_credit','image_verified','image_publishable','image_represents_event','source_image_kind'].includes(k)));if(owner&&Object.prototype.hasOwnProperty.call(owner,k))approved[k]=owner[k]}
if(Object.keys(approved).length){approved.locked_fields=[...new Set(g.flatMap(e=>e.locked_fields||[]))];if(g.some(e=>e.image_manual_override))approved.image_manual_override=true;if(g.some(e=>e.description_manual_override))approved.description_manual_override=true}
for(const e of g)canonical.set(e.event_id||e.id,{...e,...(e!==first?{duplicate_of:id}:approved),_integrity_group_key:groupKey(first)});
if(g.length>1){const memberships=new Map;for(const e of g)for(const m of [{category:e.category,subcategory:e.subcategory},...(e.category_memberships||[])])if(m.category)memberships.set(m.category+'|'+(m.subcategory||''),m);canonical.set(id,{...canonical.get(id),category_memberships:[...memberships.values()],audiences:[...new Set(g.flatMap(e=>e.audiences||[]))],_image_alternatives:[...new Set(g.filter(e=>safeImage(e)&&!illustration(e.image_url)).flatMap(e=>[e.thumbnail_ready&&e.thumbnail_url,e.image_url]).filter(Boolean))],source_aliases:[...new Map([...g.flatMap(e=>e.source_aliases||[]),...g.slice(1).map(e=>({event_id:e.event_id||e.id,title:e.title,url:e.purchase_url||e.ticket_url}))].map(a=>[JSON.stringify(a),a])).values()],_duplicate_ids:g.slice(1).map(e=>e.event_id||e.id)})}}
return all.map(e=>canonical.get(e.event_id||e.id)).filter(e=>options.keepDuplicates||!e.duplicate_of)}
function resolve(events,id){const all=reconcile(events,{keepDuplicates:true}),found=all.find(e=>(e.event_id||e.id)===id||(e.source_aliases||[]).some(a=>a.event_id===id));return found?.duplicate_of?all.find(e=>(e.event_id||e.id)===found.duplicate_of):found}
const matchesCategory=(e,ids)=>ids.has(e.category)||(e.category_memberships||[]).some(m=>ids.has(m.category));
function imageError(img){let urls=[];try{urls=JSON.parse(img.dataset.mediaAlternatives||'[]')}catch{}const next=urls.find(u=>u&&u!==img.getAttribute('src')&&!BAD.test(u));if(next){img.dataset.mediaAlternatives=JSON.stringify(urls.slice(urls.indexOf(next)+1));img.src=next;return}const fallback=img.ownerDocument.createElement('div');fallback.className='image placeholder fallback';fallback.textContent='תמונה אינה זמינה';img.replaceWith(fallback)}
// Dynamic CMS reads must not bypass the build gate. Reject only the suspect overlays;
// leave the source records intact and expose the rejected IDs for operational review.
function guardPublishedOverlays(source,rows){
 const proposed=new Map(source.map(e=>[String(e.event_id||e.id),e]));
 for(const row of rows)if(proposed.has(String(row.event_id))||row.record_type==='manual')proposed.set(String(row.event_id),{...row.payload,event_id:row.event_id});
 const day=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Jerusalem',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
 const suspects=suspectedDuplicates(reconcile([...proposed.values()]).filter(e=>(e.end_date||e.start_date||'')>=day));
 const ids=new Set(suspects.flatMap(pair=>pair.flatMap(e=>[e.event_id||e.id,...(e._duplicate_ids||[]),...(e.source_aliases||[]).map(a=>a.event_id)])));
 const blocked=rows.filter(r=>ids.has(r.event_id));
 if(blocked.length){api.rejectedOverlayIds=[...new Set([...(api.rejectedOverlayIds||[]),...blocked.map(r=>r.event_id)])];if(typeof console!=='undefined')console.warn('ISNET duplicate guard: withheld suspect CMS overlays for review',blocked.map(r=>r.event_id))}
 return blocked.length?rows.filter(r=>!ids.has(r.event_id)):rows;
}
const api={policyVersion:'20261102-production2',theatreTitle,suspectedDuplicates,guardPublishedOverlays,imageError,setFactRegistry:r=>{factRegistry=r||{}},matchesCategory,norm,sourceKey,titleKey,venueKey,groupKey,sameProduction,sameOccurrence,safeImage,sanitize,reconcile,resolve,setMediaRegistry:r=>{mediaRegistry=Object.fromEntries(Object.entries(r||{}).map(([k,v])=>[sourceKey(k),v]))}};root.ISNET_EVENT_IDENTITIES=api;api.ready=root.document&&typeof fetch==='function'?fetch(new URL('data/event-quality-media.json',root.document.currentScript.src),{cache:'no-cache',signal:typeof AbortSignal!=='undefined'&&AbortSignal.timeout?AbortSignal.timeout(10000):undefined}).then(r=>r.ok?r.json():{}).then(r=>{api.setMediaRegistry(r.repairs);api.setFactRegistry(r.fact_repairs)}).catch(()=>{}):Promise.resolve();if(typeof module==='object'&&module.exports)module.exports.integrity=api;
})(typeof window==='object'?window:globalThis);
