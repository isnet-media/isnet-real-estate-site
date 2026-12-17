const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const root=path.join(__dirname,'../events-preview/ramat-gan-givatayim');
const read=n=>JSON.parse(fs.readFileSync(path.join(root,'data',n),'utf8'));
const src=fs.readFileSync(path.join(root,'app.js'),'utf8').split("$('#detail .close').addEventListener")[0];
const env={URLSearchParams,URL,location:{search:'',href:'https://isnet.co.il/events-preview/ramat-gan-givatayim/'},initialEvents:read('events.json').events,initialMovies:read('cinema.json').movies,initialPlaces:read('places.json').items,assert,console};
vm.runInNewContext(src+`
entries=initialEvents;movies=initialMovies;places=initialPlaces;
assert.equal(new Set(entries.map(e=>e.city)).size,2);
state.city='גבעתיים';
assert(filteredEvents(null).every(r=>r.item.city==='גבעתיים'));
assert(filteredPlaces(null).every(r=>r.item.city==='גבעתיים'));
assert(filteredMovies().every(r=>movieVenues(r.item).every(v=>v.city==='גבעתיים')));
state.city='רמת גן';assert(filteredEvents(null).every(r=>r.item.city==='רמת גן'));
state.city='all';state.free=true;assert(filteredEvents(null).every(r=>r.item.price_min_ils===0));assert.equal(filteredMovies().length,0);
state.free=false;state.query='נונסנס בלתי קיים XYZ';assert.equal(filteredEvents(null).length,0);assert.equal(filteredPlaces(null).length,0);
state.query='';state.date='today';assert(filteredEvents(null).every(r=>matchesDate(r.item.start_date,r.item.end_date||r.item.start_date)));
assert(initialEvents.some(e=>getVideo(e)?.id==='htHrlkksMzk'));assert(initialMovies.some(m=>movieVideo(m)));
console.log('Guide city, search, free/date filter and video tests passed');
`,{...env});
vm.runInNewContext(src+`
assert.equal(eventArtwork({image_url:"https://example.com/test.jpg",image_verified:true}),null);
assert.equal(eventArtwork({image_url:"https://example.com/test.jpg",image_verified:true,image_publishable:true,image_represents_event:true,image_rights_status:"official_promotional",image_origin_url:"https://example.com/event",image_credit:"Organizer"}),"https://example.com/test.jpg");
assert.equal(eventArtwork({image_url:"https://example.com/test.jpg",image_verified:true,image_publishable:true,image_represents_event:false}),null);
assert(initialEvents.every(e=>!e.image_verified||eventArtwork(e)));
console.log("Official artwork gate passed");
`,{...env});
