const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const {parseHTML}=require('linkedom');
const registry=JSON.parse(fs.readFileSync('events-preview/shared/data/movie-editorial.json','utf8'));
const pages=JSON.parse(fs.readFileSync('events-preview/shared/data/movie-page-index.json','utf8'));
const {window,document}=parseHTML('<html><body><section><p id="fullSynopsis"></p></section><article class="mainColumn"></article></body></html>');
const context={window,document,location:{pathname:'/events-preview/ashdod/cinema.html',origin:'https://isnet.co.il'},URL,console,fetch:async url=>({ok:true,json:async()=>url.includes('movie-page-index')?pages:registry})};
vm.runInNewContext(fs.readFileSync('events-preview/shared/cinema-editorial.js','utf8'),context);
(async()=>{const api=window.CinemaEditorial;await api.ready;
for(const id of ['cinema-city-6555','cinema-city-6639']){
 assert.equal(api.key(id),'matchmaking-3');
 const film=api.merge([{id,title:'בחורים טובים 3',synopsis:'French source variant',venues:[]}],id);
 assert.equal(film.editorial_text,registry.movies['matchmaking-3'].original_text);
 assert(film.synopsis.startsWith('רגע לפני חתונתו'));
}
assert.equal(api.key('unreviewed-movie-variant'),'unreviewed-movie-variant');
for(const city of Object.keys(pages)){
 const feed=JSON.parse(fs.readFileSync('events-preview/'+city+'/data/cinema.json','utf8')).movies;
 const result=api.unique(feed);assert.equal(result.length,new Set(feed.map(m=>api.key(m.id))).size);
 for(const m of feed){const merged=api.merge(feed,m.id);assert(merged);assert.equal(merged.editorial_text,registry.movies[api.key(m.id)]?.original_text);assert.equal(api.url(m.id,city),pages[city][m.id]);
  for(const v of m.venues)for(const [date,times] of Object.entries(v.schedule||{}))for(const time of times)assert(merged.venues.find(x=>x.id===v.id).schedule[date].includes(time));
 }
}
api.mount({id:'our-loves'});assert.equal(document.getElementById('fullSynopsis').textContent,registry.movies['our-loves'].original_text);assert(document.getElementById('movieEditorial').textContent.includes(registry.movies['our-loves'].audience_rating.value+'/10'));
assert(!document.querySelector('#movieEditorial a[href^="https://"]'));assert(document.getElementById('movieEditorial').textContent.includes('Seret'));
assert.equal(api.merge([],'missing'),null);console.log('PASS: city aliases, merged showtimes, canonical destinations, original text and attributed audience grade');
})().catch(e=>{console.error(e);process.exitCode=1});

// The full synopsis remains in the DOM while the accessible control expands it.
const desc=parseHTML('<html><body><p id="fullSynopsis">Complete original story</p><button id="synopsisToggle" aria-expanded="false" hidden>קרא עוד</button></body></html>').document;
const text=desc.getElementById('fullSynopsis'),toggle=desc.getElementById('synopsisToggle');
Object.defineProperty(text,'scrollHeight',{get:()=>240});Object.defineProperty(text,'clientHeight',{get:()=>text.classList.contains('is-collapsed')?112:240});
const script=fs.readFileSync('events-preview/ashdod/movie.js','utf8');
const scope={$:id=>desc.getElementById(id)};vm.createContext(scope);vm.runInContext(script.slice(script.indexOf('function configureDescription(){'),script.indexOf('configureDescription();\nif(document.fonts')),scope);
scope.configureDescription();assert(!toggle.hidden);assert(text.classList.contains('is-collapsed'));toggle.onclick();assert.equal(toggle.getAttribute('aria-expanded'),'true');assert(!text.classList.contains('is-collapsed'));assert.equal(toggle.textContent,'קרא פחות');scope.configureDescription();assert(!text.classList.contains('is-collapsed'));toggle.onclick();assert(text.classList.contains('is-collapsed'));assert.equal(text.textContent,'Complete original story');
console.log('PASS: read more/less, ARIA state, preserved expansion on resize, full crawlable story');
// City template localization must not rename Planet or cinematheque ticket labels.
for(const [city,name,expected] of [['ashdod','HOT Cinema אשדוד','הוט סינמה אשדוד'],['rishon-lezion','פלאנט ראשון לציון','פלאנט ראשון לציון'],['yavne','סינמטק יבנה','סינמטק יבנה']]){
 const doc=parseHTML('<html><body><div id="ticketLinks"></div><p id="ticketAvailability"></p></body></html>').document;
 const source=fs.readFileSync('events-preview/'+city+'/movie.js','utf8');
 const scope={$:id=>doc.getElementById(id),activeMovieVenues:m=>m.venues,escapeHtml:s=>String(s)};vm.createContext(scope);vm.runInContext(source.slice(source.indexOf('function renderSources('),source.indexOf('function renderRelated(')),scope);
 scope.renderSources({venues:[{name,article_url:'https://cinema.example/movie'}]},null);
 assert(doc.getElementById('ticketLinks').textContent.includes(expected),city+' venue identity');
}
console.log('PASS: city-local ticket labels keep HOT Cinema, Planet and cinematheque identities');
