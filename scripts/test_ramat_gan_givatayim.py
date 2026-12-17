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
