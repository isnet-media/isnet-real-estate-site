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
}


CATEGORY_DETAILS = {
    "parks": ("גני משחקים, מדשאות ומרחבים פתוחים בשכונות העיר ולאורך הנחל.", "פארק בבאר שבע", [("families", "עם ילדים")]),
    "culture": ("מוזיאונים, גלריות, במות והופעות בבאר שבע, מהעיר העתיקה ועד המשכן.", "תרבות בבאר שבע", [("museums", "מוזיאונים וגלריות"), ("stage", "במה ומוזיקה"), ("community", "קהילה ולימוד")]),
    "nature": ("מסלולים קצרים בעיר, תצפיות על הנגב וטיולים מחוץ לעיר.", "טיול בבאר שבע והסביבה", [("city", "בתוך העיר"), ("nearby", "מחוץ לעיר"), ("families", "עם ילדים")]),
    "attractions": ("מוזיאונים, מרכזי מבקרים, משחקים ואטרקציות פעילות למשפחות.", "אטרקציה", [("families", "עם ילדים"), ("culture", "מדע ומורשת"), ("sport", "ספורט ואקסטרים"), ("games", "משחקים ובאולינג")]),
    "must-see": ("אתרי המורשת והתחנות שעוזרים להכיר את העיר, מהשוק ומדרחוב סמילנסקי עד תל באר שבע.", "מקום שכדאי להכיר", [("culture", "תרבות ומורשת"), ("nature", "מרחבים פתוחים וסיורים")]),
}

STAGES = {"mishkan", "theatre", "fringe", "tammuz", "goodman"}
COMMUNITY = {"kivunim", "bat-dor"}


def place(item, media):
    tags = item.get("tags", [])
    if "culture" in item["groups"]:
        category = "stage" if item["id"] in STAGES else "community" if item["id"] in COMMUNITY else "museums"
        tags = [*tags, category]
    return dict(
        id=item["id"], name=item["title"], title=item["title"], description=item["description"],
        source_url=item["url"], operator_website_url=item["url"],
        location=item["address"], **media.get(item["id"], {}),
        map_query=item["title"] + ", " + item["address"] + ("" if item.get("area") == "nearby" else ", " + CITY),
        checked_at=item.get("checked_at", TODAY), kind=item.get("kind", "nature"),
        tagline=item.get("tagline"), highlights=[item["address"], *item.get("highlights", [])],
        badges=item.get("badges", []), tags=tags, area=item.get("area", "beer-sheva"),
        audiences=item.get("audiences", ["adults"]),
    )


def build():
    from build_event_public_assets import compact, hub_event

    events = read("events", {"events": []})
    write("events-cards", dict(events, events=[compact(e) for e in events["events"]], listing_only=True))
    write("events-hubs", dict(events, events=[hub_event(e) for e in events["events"]], hub_schema=1))
    places = read("local-places", [])
    enhancements = read("attraction-overrides", {})
    media = enhancements.get("overrides", {})
    heroes = {
        "culture": "locomotive", "parks": "children-park", "attractions": "funky-world",
        "nature": "negev-river", "must-see": "old-city",
    }
    groups = {}
    for key, (title, image) in GROUPS.items():
        intro, label, choices = CATEGORY_DETAILS.get(key, ("", "", []))
        items = [place(item, media) for item in places if key in item["groups"]]
        tags = {tag for item in items for tag in item["tags"]}
        filters = [{"id": value, "label": label} for value, label in choices if value in tags]
        hero = next((item for item in items if item["id"] == heroes.get(key) and item.get("image")), {})
        groups[key] = dict(title=title, intro=intro, item_label=label,
                           hero_image=hero.get("image", BASE + image),
                           hero_credit=hero.get("image_credit", "תמונת המחשה"),
                           hero_alt=hero.get("name", "תמונת המחשה"),
                           hero_image_role=hero.get("image_role", "illustration"),
                           filters=[{"id": "all", "label": "הכול"}, *filters] if filters else [],
                           stats=[{"value": len(items), "label": "מקומות במדריך"}] if items else [],
                           items=items)
    write("places", {"categories": groups})
    write("institutions", {"institutions": groups["culture"]["items"]})
    attractions = [
        place(item, media) for item in places
        if set(item["groups"]) & {"attractions", "parks", "nature"}
    ]
    attractions.extend({**item, **media.get(item["id"], {})} for item in enhancements.get("additional", []))
    write("attractions-guide", {"items": [], "verified_sources": attractions})
    write("family-guide", {"links": [[ART + item["image"], item["title"], item["description"], "attraction.html?guide=" + item["id"]]
                                     for item in places if "attractions" in item["groups"] and "kids" in item.get("audiences", [])]})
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
