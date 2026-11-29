#!/usr/bin/env python3
"""Render local directory records into the shared guide schemas."""

from sync_beer_sheva_events import CITY, DATA, TODAY, read, write

ART = "../kiryat-gat/assets/illustrations/"
BASE = "https://isnet.co.il/events-preview/kiryat-gat/assets/illustrations/"
GROUPS = {
    "parks": ("פארקים בבאר שבע", "park.jpg"),
    "culture": ("מוסדות תרבות בבאר שבע", "theatre-stage.jpg"),
    "nature": ("טיולים ופינות פתוחות בבאר שבע", "nature.jpg"),
    "attractions": ("אטרקציות בבאר שבע", "park.jpg"),
    "must-see": ("מקומות להכיר בבאר שבע", "nature.jpg"),
    "beaches": ("מקומות פתוחים בבאר שבע", "park.jpg"),
}


def place(item):
    return dict(id=item["id"], name=item["title"], title=item["title"], description=item["description"],
                source_url=item["url"], operator_website_url=item["url"], museum_url=item["url"],
                image=BASE + item["image"], image_credit="תמונת המחשה", image_alt="תמונת המחשה",
                image_role="illustration", location=item["address"], map_query=item["address"] + " " + CITY,
                checked_at=TODAY, kind="culture" if "culture" in item["groups"] else "outdoor",
                audiences=["families", "kids", "adults"])


def build():
    from build_event_public_assets import compact, hub_event

    events = read("events", {"events": []})
    write("events-cards", dict(events, events=[compact(e) for e in events["events"]], listing_only=True))
    write("events-hubs", dict(events, events=[hub_event(e) for e in events["events"]], hub_schema=1))
    places = read("local-places", [])
    groups = {}
    for key, (title, image) in GROUPS.items():
        groups[key] = dict(title=title, intro="המדריך המקומי לתרבות ולבילוי בעיר.",
                           hero_image=BASE + image, hero_credit="תמונת המחשה",
                           hero_alt="תמונת המחשה", hero_image_role="illustration",
                           items=[place(item) for item in places if key in item["groups"]])
    write("places", {"categories": groups})
    write("institutions", {"institutions": groups["culture"]["items"]})
    write("attractions-guide", {"items": [], "verified_sources": groups["attractions"]["items"]})
    write("family-guide", {"links": [[ART + item["image"], item["title"], item["description"], item["url"]]
                                     for item in places if "attractions" in item["groups"]]})
    write("senior-guide", {"links": [{"title": "כיוונים — פעילויות ותרבות", "description": "מרכזים קהילתיים ומידע על תוכניות בעיר.", "url": "https://kivunim7.co.il/"},
                                     {"title": "המשכן לאמנויות הבמה", "description": "הרצאות, מופעים ותוכניות לקהל בוגר.", "url": "https://tickets.mishkan7.co.il/"}]})
    for name, sample in (("editorial", {"events": {}}), ("senior-culture", {"programs": []}),
                         ("sports", {"branches": {}, "teams": []}), ("classes", {"records": []}),
                         ("saturday-guide", {"items": []})):
        if not (DATA / (name + ".json")).exists():
            write(name, sample)
    path = DATA.parent / "category-fallbacks.json"
    path.write_text("{}\n")


if __name__ == "__main__":
    build()
