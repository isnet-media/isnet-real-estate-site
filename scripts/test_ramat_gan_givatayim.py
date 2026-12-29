#!/usr/bin/env python3
"""Validate combined guide data without external network or paid calls."""
import json,re
from pathlib import Path
from urllib.parse import urlsplit
P=Path(__file__).resolve().parents[1]/"events-preview/ramat-gan-givatayim"
def load(name):return json.loads((P/"data"/name).read_text())
cities={"רמת גן","גבעתיים"}
def valid(u):return urlsplit(u).scheme=="https" and bool(urlsplit(u).hostname)
e=load("events.json")["events"]
assert {r["city"] for r in e}==cities
assert len({r["event_id"] for r in e})==len(e)
assert all(r["title"] and r["venue"] and valid(r["source_url"]) and re.fullmatch(r"\d{4}-\d{2}-\d{2}",r["start_date"]) for r in e)
assert all(r["city_slug"]=="ramat-gan-givatayim" for r in e)
assert all(not r.get("video_verified") or re.fullmatch(r"[\w-]{11}",r.get("youtube_id",r.get("trailer_youtube_id",""))) for r in e)
p=load("places.json")["items"]
assert {x["city"] for x in p}==cities and all(valid(x["source_url"]) for x in p)
assert len({x["id"] for x in p})==len(p)
c=load("cinema.json")
branches={v["id"]:v for v in c["venues"]}
assert {v["city"] for v in branches.values()}==cities
assert {v["branch_id"] for v in branches.values()}=={"1025","1058"}
assert all(valid(v["official_url"]) for v in branches.values())
for m in c["movies"]:
    if m.get("trailer_youtube_id"):
        assert m["trailer_youtube_id"]==m["trailer_verification"]["youtube_id"]
    for v in m["venues"]:
        assert v["city"]==branches[v["id"]]["city"]
        for d,times in v["schedule"].items():
            assert re.fullmatch(r"\d{4}-\d{2}-\d{2}",d)
            assert all(re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d",t) for t in times)
assert all(valid(s["url"]) for s in load("sources.json")["sources"])
assert "מה עושים" in (P/"index.html").read_text() and "ברמת גן גבעתיים" in (P/"index.html").read_text()
print(f"Combined guide verified: {len(e)} events, {len(c['movies'])} movies, {len(p)} places")
# No category illustrations or unverified event images may appear.
pics=[r for r in e if r.get("image_verified")]
assert len(pics)>=150, "official image coverage regressed"
assert all(r["image_publishable"] and r["image_represents_event"] and r["image_rights_status"]=="official_promotional" and valid(r["image_url"]) and valid(r["image_origin_url"]) and r["image_credit"] for r in pics)
assert all(urlsplit(r["image_url"]).hostname in {"t-g.co.il","mbe-rg.smarticket.co.il","rgma.smarticket.co.il","beit-zvi.smarticket.co.il"} or (
    r["source_id"] == "tg" and urlsplit(r["image_origin_url"]).hostname == "t-g.smarticket.co.il"
    and urlsplit(r["image_url"]).hostname == "t-g.smarticket.co.il"
    and urlsplit(r["image_url"]).path.startswith("/uploads/")
) for r in pics)
assert len({r["image_url"] for r in pics})>=80
assert "illustrations[" not in (P/"app.js").read_text()
assert "featured-stage" not in (P/"style.css").read_text()
print(f"Official artwork: {len(pics)}/{len(e)} events, {len({r['image_url'] for r in pics})} distinct images")
try:
    from bs4 import BeautifulSoup
    from refresh_ramat_gan_givatayim import smarticket_media, media_match, theater_media
except ModuleNotFoundError as err:
    # Standalone static validator can run without refresh-only dependencies.
    if err.name not in ("bs4","requests","sync_events_from_sources"):raise
else:
    fixture='<a aria-labelledby="show_name_1" href="/production"><div class="details"><span class="h2">בדיקת מופע</span></div><span class="show_datetime">ביום חמישי, 17 בדצמבר 2026 בשעה 20:30</span><span class="theater_name">אולם בדיקה</span><img src="/uploads/no_pic.png" data-src="/uploads/thumbs/thmbabc.jpg"></a>'
    src={"url":"https://mbe-rg.smarticket.co.il/","id":"mbe","name":"בית עמנואל"}
    rows=smarticket_media(BeautifulSoup(fixture,"html.parser"),src)
    event={"source_id":"mbe","title":"בדיקת מופע","start_date":"2026-12-17","start_time":"20:30","venue":"אולם בדיקה"}
    assert len(rows)==1 and media_match(event,rows)["image"].endswith("/thmbabc.jpg")
    assert media_match(dict(event,title="מופע אחר"),rows) is None
    assert media_match(dict(event,start_time="20:31"),rows) is None
    assert media_match(dict(event,venue="אולם אחר"),rows) is None
    assert not smarticket_media(BeautifulSoup(fixture.replace("/uploads/thumbs/thmbabc.jpg","/uploads/no_pic.png"),"html.parser"),src)
    wp='<div><a href="/events/test/"><img src="/wp-content/uploads/2026/12/test.jpg"></a><h3 class="elementor-heading-title"><a href="/events/test/">בדיקת מופע</a></h3><div class="jet-listing-dynamic-field__content">17.12</div></div>'
    rows=theater_media(BeautifulSoup(wp,"html.parser"))
    assert len(rows)==1 and media_match(dict(event,source_id="tg"),rows)
    assert not media_match(dict(event,source_id="tg",title="מופע אחר"),rows)
