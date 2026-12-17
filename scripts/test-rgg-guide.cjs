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

// Design and interaction invariants: the new gateways map to existing local data
// without substituting illustrative art or importing another city's records.
const markup=fs.readFileSync(path.join(root,'index.html'),'utf8');
for(const id of ['heroRail','heroStats','siteMenu','menuLinks','customDate','search','clearSearch','city','dates','categories','results','resultsTitle','favoritesOnly','shareFavorites','sortSelect','resetFilters','eventsGrid','sourceBtn','detail','calendarBox','isnetOpenCalendar','monthGrid','dateRail'])assert(markup.includes('id="'+id+'"'),'Missing #'+id);
for(const name of ['styles.css','home-next-section.css','stage-showcase.css','isnet-category-rails.css','pilot/home.css','home-brand-header.css','home-city-discover.css'])assert(markup.includes('href="../ashdod/'+name+'?'),'Missing shared Ashdod stylesheet '+name);
for(const name of ['siteTopbar isnetBrandHeader','heroTitle__top','heroTitle__bottom','stageShowcase__track','isnetNavDiscovery__primary','isnetNavDiscovery__lifestyle','isnetNavDiscovery__secondary','isnetDateGateway','cityDiscover__grid'])assert(markup.includes(name),'Missing canonical markup '+name);
for(const name of ['eventArtStage','eventCard','isnetCategoryRail','homeCinemaCard','isnetUpcomingCards','stageShowcase__set'])assert(src.includes(name),'Missing canonical render component '+name);
assert(!markup.includes('ashdodnet.com')&&!markup.includes('featured-stage/')&&!markup.includes('meusharim-ashdod'),'Wrong-city data');
class FixedDate extends Date{constructor(...x){super(...(x.length?x:['2026-12-17T10:00:00+02:00']))}}
vm.runInNewContext(src+`
entries=initialEvents;movies=initialMovies;places=initialPlaces;
const records=heroRecords();
assert(records.length>=4&&records.length<=12);
assert.equal(new Set(records.map(eventArtwork)).size,records.length);
assert.equal(new Set(records.map(e=>norm(e.title))).size,records.length);
assert(records.every(e=>eventArtwork(e)&&e.publication_status==='published'));
assert.equal(new Set(records.map(e=>e.city)).size,2);
state.city='גבעתיים';assert(heroRecords().every(e=>e.city==='גבעתיים'));
state.city='all';assert(filteredEvents('stage').length>0);assert(filteredEvents('stage').every(r=>stages.has(r.item.category)));
state.date='custom';state.customDate='2026-12-23';assert.equal(activeDates().join(','),'2026-12-23,2026-12-23');
state.date='saturday';assert.equal(activeDates().join(','),'2026-12-19,2026-12-19');
state.date='month';assert.equal(activeDates().join(','),'2026-12-17,2026-12-31');
state.date='all';const r=filteredEvents(null)[0];assert(r);
favorites.add(recordKey(r.type,r.item));state.favoritesOnly=true;
assert(filteredEvents(null).every(isFavorite));assert.equal(filteredMovies().length,0);
state.favoritesOnly=false;state.sort='priceLow';const price=filteredEvents(null).map(r=>r.item.price_min_ils).filter(x=>typeof x==='number');assert(price.every((x,i)=>!i||x>=price[i-1]));
console.log('Unified home gateways, source-art diversity, custom date, Saturday, favorites and price order passed');
`,{...env,Date:FixedDate});
const adapterCSS=fs.readFileSync(path.join(root,'style.css'),'utf8');
assert(adapterCSS.includes('repeat(auto-fill,minmax(min(100%,220px),280px))'),'Week cards must never stretch to fill the viewport');
assert(adapterCSS.includes('.isnetUpcomingCards>.eventCard{width:100%!important;min-width:0!important;max-width:280px!important}'),'Explicit weekly card size cap required');
console.log('Weekly event cards are capped at canonical rail width');
