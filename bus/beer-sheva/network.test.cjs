'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const E=require('./engine'),R=require('./rail'),S=require('./streets'),A=require('./address-choices');
const bus=require('./data/network.json'),rail=require('./data/rail.json'),streets=require('./data/streets.json');
const city='באר שבע',local=E.groups(bus).filter(s=>s.city===city),places=E.places(bus);
const iso=n=>n.slice(0,4)+'-'+n.slice(4,6)+'-'+n.slice(6);
let date=iso(bus.valid_from);while(new Date(date+'T12:00:00Z').getUTCDay()!==0)date=E.dayShift(date,1);
test('official city data has valid stops, trips, and calendar references',()=>{
 assert.equal(bus.city,city);assert.equal(rail.city,city);assert.equal(bus.live,false);
 assert.ok(local.length>=700);assert.ok(bus.trips.length>=8000);
 assert.ok(date<=iso(bus.valid_until)&&date<=iso(rail.valid_until));
 for(const n of [bus,rail]){
  assert.match(n.source_url,/^https:\/\/gtfs\.mot\.gov\.il\//);assert.match(n.source_sha256,/^[a-f0-9]{64}$/);
  for(const p of n.patterns){assert.ok(n.routes[p.route]);let last=-Infinity;for(const s of p.stops){assert.ok(n.stops[s[0]]);assert.ok(s[1]>=last&&s[2]>=s[1]);last=s[2]}}
  for(const t of n.trips){assert.ok(n.patterns[t[0]]);assert.ok(n.services[t[1]])}
 }
 assert.equal(rail.source_sha256,bus.source_sha256);
});
test('seven local shortcuts use actual public stops, with the rail hubs separated',()=>{
 assert.equal(places.length,7);for(const p of places)assert.ok(p.ids.length&&p.ids.every(id=>bus.stops[id].city===city));
 const center=places.find(p=>p.id==='place:beer-sheva-rail'),north=places.find(p=>p.id==='place:beer-sheva-rail-north');
 assert.equal(center.lat,rail.stops['37312'].lat);assert.equal(north.lon,rail.stops['37314'].lon);
 assert.ok(E.distance(center,north)>1500);assert.ok(!center.ids.some(id=>north.ids.includes(id)));
});
test('direct city bus from Soroka to the central station is scheduled',()=>{
 const from=local.find(g=>g.ids.includes('26121')),to=places.find(p=>p.id==='place:beer-sheva-central');
 const [r]=E.plan(bus,{from,to,date,time:'11:00',maxTransfers:0,limit:1});
 assert.ok(r);assert.equal(r.transfers,0);assert.equal(r.legs[0].route.mode,'bus');assert.equal(r.legs[0].from.city,city);assert.ok(r.duration>0&&r.duration<65*60&&r.depart>=39600);
});
test('both Beer Sheva stations independently produce an official rail result to Tel Aviv',()=>{
 assert.deepEqual([...rail.origin_ids].sort(),['37312','37314']);
 for(const id of rail.origin_ids){
  const [r]=R.plan(rail,{city:'תל אביב יפו',date,time:'11:00',originId:id});
  assert.ok(r,id);assert.equal(r.legs[0].from.id,id);assert.equal(r.legs.at(-1).to.city,'תל אביב יפו');assert.ok(r.legs.every(l=>l.route.mode==='rail'));
 }
 assert.deepEqual(R.plan(rail,{city:'תל אביב יפו',date:'2000-01-01',time:'11:00'}),[]);
});
test('official street search asks for actual nearby stop choices without asserting house coordinates',()=>{
 assert.equal(streets.city,city);assert.ok(streets.streets.length>=900);
 const choices=S.choices(streets,local),street=A.streetFor('יצחק רגר 20',choices);
 assert.ok(street&&!street.verifiedCoordinates);const options=A.candidates('יצחק רגר 20',street,local);
 assert.ok(options.length&&options.length<=3);for(const s of options)assert.ok(s.ids.every(id=>bus.stops[id].city===city));
});
