#!/usr/bin/env python3
"""Reject mixed-city content and verify the shared guide entry points."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "events-preview/beer-sheva"


def load(name):
    return json.loads((ROOT / "data" / (name + ".json")).read_text())


events = load("events")["events"]
assert events and all(row["city_slug"] == "beer-sheva" and row["source_url"].startswith("https://") for row in events)
assert len({e["event_id"] for e in events}) == len(events)
assert load("restaurants")["items"]
cinema = load("cinema")["movies"]
assert cinema
assert {v["id"] for m in cinema for v in m["venues"] if v["schedule"]} == {"cinema-city", "planet"}
for name in ["index.html", "category.html", "cinema.html", "restaurants.html", "places.html", "event.html"]:
    page = (ROOT / name).read_text()
    assert "באר שבע" in page and "https://ashdodnet.com" not in page
assert "restaurants.html" in (ROOT / "index.html").read_text()
assert "beer-sheva" in (ROOT / "pilot/app.js").read_text()
print(f"Beer Sheva guide: {len(events)} events, {len(cinema)} films and local culinary data")
