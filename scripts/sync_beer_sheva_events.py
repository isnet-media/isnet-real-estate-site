#!/usr/bin/env python3
"""Refresh the Beer Sheva guide from public, geographically scoped listings."""

import hashlib
import argparse
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from html import unescape
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

import sync_events_from_sources as core

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "events-preview/beer-sheva/data"
CITY = "באר שבע"
SLUG = "beer-sheva"
TZ = ZoneInfo("Asia/Jerusalem")
NOW = datetime.now(TZ)
TODAY = NOW.date().isoformat()
HORIZON = (NOW.date() + timedelta(days=150)).isoformat()
TOURISM = "https://visitbr7.co.il/cafe/"

LOCAL = [
    ("mishkan", "המשכן לאמנויות הבמה", "https://tickets.mishkan7.co.il/", "smarticket"),
    ("kivunim", "כיוונים", "https://kivunimb7.smarticket.co.il/", "smarticket"),
    ("theatre", "תיאטרון באר שבע", "https://b7t.co.il/", "structured"),
    ("fringe", "תיאטרון הפרינג׳", "https://www.thefringe.co.il/", "structured"),
    ("tourism", "תיירות באר שבע", "https://visitbr7.co.il/synced-event/", "structured"),
    ("municipality", "עיריית באר שבע", "https://www.beer-sheva.muni.il/", "structured"),
    ("negev-museum", "מוזיאון הנגב לאמנות", "https://negev-museum.org.il/", "structured"),
    ("lunada", "לונדע", "https://lunada.co.il/", "structured"),
]
NATIONAL_CITY_PAGES = {
    "mevalim": "https://www.mevalim.co.il/beer-sheva/",
    "makore": "https://www.makore.co.il/browse/city/באר שבע",
}
EVENT_CITY = re.compile(r"באר[\s־-]*שבע|be[’' -]*er[ -]*sheva|beersheba", re.I)


def read(name, default):
    path = DATA / (name + ".json")
    return json.loads(path.read_text()) if path.exists() else default


def write(name, value):
    path = DATA / (name + ".json")
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    temp.replace(path)


def fetch(url):
    result = requests.get(url, timeout=18, headers={"Accept-Language": "he-IL,he;q=0.9"})
    result.raise_for_status()
    return BeautifulSoup(result.content, "html.parser"), result.url


def compact(value):
    return " ".join(unescape(str(value or "")).split())


def identity(value):
    return re.sub(r"[^א-תa-z0-9]+", "", value.lower())


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()[:16]


def categories(title, venue):
    if re.search(r"קתדרה|אזרחים ותיקים|גמלאי|גיל השלישי", title + " " + venue):
        return "seniors", "senior-lectures"
    if re.search(r"מחול|בלט", title):
        return "dance", "dance"
    category = core.choose_category(title, venue)
    if category == "other":
        if re.search(r"משחקי[יה]|מדבריום|חנוכי|הורים וילדים", title):
            category = "kids"
        elif re.search(r"תמוז|ג[׳']אז|הופע", title + " " + venue):
            category = "music"
        elif re.search(r"תיאטרון|תאטרון|גודמן", venue):
            category = "theatre"
        elif re.search(r"מרכז קהילתי|קהילתית|מתנ.ס", venue):
            category = "community"
    return category, {
        "music": "live-music", "kids": "kids-shows", "lecture": "general-lectures",
        "standup": "standup", "theatre": "theatre", "exhibition": "exhibitions",
        "community": "community", "sport": "sport",
    }.get(category, category)


def national_sources():
    config = ROOT / "events-preview/admin/data/event-source-priority.json"
    for source in json.loads(config.read_text())["sources"]:
        sid = source["id"]
        if sid == "friends-hist" and source["enabled"]:
            yield sid, "FRIENDS", "https://friends-hist.co.il/city_cat/באר שבע/", "friends"
            continue
        url = NATIONAL_CITY_PAGES.get(sid) or source.get("homepage_url")
        if source["enabled"] and url:
            yield sid, source.get("name") or source["domain"], url, "national"


def collect(spec):
    sid, label, url, parser = spec
    result = {"id": sid, "name": label, "url": url, "published": 0}
    try:
        page, final_url = fetch(url)
        posters = {}
        info = {"name": sid, "url": final_url, "venue": label if parser == "smarticket" else CITY}
        if parser == "friends":
            from friends_city_source import collect as collect_friends
            rows = collect_friends(CITY, lambda address: fetch(address)[0])
        elif parser == "smarticket":
            rows = core.smarticket_rows(page, info)
            venues = {
                urljoin(final_url, anchor["href"]): compact(place.get_text(" ", strip=True))
                for anchor in page.select("a[href]") if (place := anchor.select_one(".theater_name"))
            }
            for anchor in page.select('a[href] img[data-src^="/uploads/thumbs/"]'):
                event_url = urljoin(final_url, anchor.find_parent("a")["href"])
                poster = urljoin(final_url, anchor["data-src"])
                if urlsplit(event_url).netloc == urlsplit(final_url).netloc:
                    posters[event_url] = poster
            for row in rows:
                row["venue"] = venues.get(row["ticket_url"]) or row["venue"]
        else:
            rows = core.generic_jsonld_rows(page, info)
    except (requests.RequestException, ValueError, KeyError) as error:
        return [], dict(result, status="unavailable", detail=str(error)[:250])

    events = []
    for row in rows:
        title, venue = compact(row.get("title")), compact(row.get("venue"))
        day, clock = row.get("start_date", ""), row.get("start_time", "")
        url = row.get("ticket_url") or row.get("purchase_url")
        if not (title and venue and url and urlsplit(url).scheme == "https" and TODAY <= day <= HORIZON):
            continue
        if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", clock or ""):
            continue
        if parser == "national" and sid not in NATIONAL_CITY_PAGES and not EVENT_CITY.search(venue):
            continue
        if re.search(r"חוג שנתי|הרשמה שנתית|כרטיסייה|מנוי עונתי|דמי חבר|תשלום חומרים", title):
            continue
        category, subcategory = categories(title, venue)
        price = row.get("price_min_ils")
        tid = "bs-" + digest("|".join((identity(title), day, clock, identity(venue))))
        event = {
            "event_id": tid, "title": title, "venue": venue, "city": CITY, "city_slug": SLUG,
            "start_date": day, "start_time": clock, "category": category, "subcategory": subcategory,
            "description": f"{title} · {venue}. מועד לפי הלוח של {label}.",
            "source_id": sid, "source_url": url, "ticket_url": url, "purchase_url": url,
            "ticket_status": row.get("ticket_status", "unknown"), "price_min_ils": price,
            "is_active": True, "publication_status": "published",
            "sources": [{"name": label, "url": url}],
        }
        if poster := posters.get(url):
            event.update(
                image_url=poster, image_source=url, image_origin_url=url,
                image_credit=f"תמונת יח״צ באדיבות {label}",
                image_rights_status="official_promotional", source_image_kind="official_promotional",
                image_publishable=True, image_verified=True, image_represents_event=True,
            )
        events.append(event)
    return events, dict(result, status="collected" if events else "directory_only", published=len(events))


# These two tourism entries are confirmed aliases at https://ohlala.co.il/.
# Use the stable primary ID and keep both paths as evidence, not two cards.
OH_LA_LA_PATHS = {"/cafe/או-לה-לה", "/cafe/או-לה-לה-2"}


def canonicalize_food_aliases(records):
    aliases = [r for r in records
               if urlsplit(r.get("source_url", "")).hostname == "visitbr7.co.il"
               and unquote(urlsplit(r["source_url"]).path).rstrip("/") in OH_LA_LA_PATHS
               and identity(r.get("name", "")) == "אולהלה"]
    if not aliases:
        return records
    selected = min(aliases, key=lambda row: row["id"] != "bs-food-b3cfd6c9edd7f32b")
    sources = sorted({r["source_url"] for r in aliases} | {u for r in aliases for u in r.get("source_aliases", [])})
    one = dict(selected, id="bs-food-b3cfd6c9edd7f32b", address="ראובן רובין 3, באר שבע",
               site="https://ohlala.co.il/", source_aliases=sources,
               description="בית קפה ומעדנייה עם מנות עונתיות, פסטות ותפריט יין. שעות ותפריט עדכניים באתר המקום.",
               address_source_url="https://ohlala.co.il/", address_verified_at="2026-12-01")
    result=[]
    for row in records:
        if row is selected:
            result.append(one)
        elif row not in aliases:
            result.append(row)
    return result


def restaurants():
    page, _ = fetch(TOURISM)
    places = {}
    for link in page.select("a[href]"):
        href = urljoin(TOURISM, link["href"])
        path = urlsplit(href)
        title = compact(link.get_text(" ", strip=True))
        if path.hostname != "visitbr7.co.il" or not re.fullmatch(r"/cafe/[^/]+/?", path.path):
            continue
        if not 2 <= len(title) <= 52 or not re.search(r"[א-תa-zA-Z]", title):
            continue
        if href in places:
            continue
        kinds = (
            ("cafe", "בית קפה", r"קפה|לוטוס|או לה לה"),
            ("italian", "מטבח איטלקי", r"ויוינו|פיצה|פסטה"),
            ("asian", "מטבח אסייתי", r"קמפאי|סושי|אסייתי"),
            ("bar", "בר ומסעדה", r"רינגבלום|בר-"),
            ("meat", "בשרים", r"בשר|בוצ.רי|רד ?meat"),
        )
        kind, label = next(((k, l) for k, l, pat in kinds if re.search(pat, title, re.I)), ("local", "אוכל מקומי"))
        places[href] = {
            "id": "bs-food-" + digest(path.path.lower()), "name": title, "kind": kind, "label": label,
            "address": CITY, "description": f"{title} מופיע במדריך האוכל של תיירות באר שבע. שעות, תפריט וכשרות יש לבדוק מול המקום.",
            "moods": ["coffee"] if kind == "cafe" else ["evening"], "source_url": href,
            "site": href, "source_label": "תיירות באר שבע", "checked_at": TODAY,
        }
    return canonicalize_food_aliases(list(places.values()))


def refresh_events():
    specs = [*LOCAL, *national_sources()]
    with ThreadPoolExecutor(max_workers=8) as workers:
        results = list(workers.map(collect, specs))
    previous = read("events", {"events": []})["events"]
    # A failed or changed listing cannot erase its last verified future occurrences.
    merged, seen = [], set()
    for rows, report in results:
        if report["status"] != "collected":
            rows = [e for e in previous if e.get("source_id") == report["id"] and e["start_date"] >= TODAY]
        for event in rows:
            key = (identity(event["title"]), event["start_date"], event["start_time"])
            if key not in seen:
                seen.add(key)
                merged.append(event)
    merged.sort(key=lambda row: (row["start_date"], row["start_time"], row["title"]))
    if not merged:
        raise RuntimeError("No verified Beer Sheva events; preserving existing public data")
    write("events", {"city": CITY, "city_slug": SLUG, "generated_at": NOW.isoformat(), "events": merged})
    write("source-report", {"checked_at": NOW.isoformat(), "sources": [info for _, info in results]})
    print(f"Beer Sheva: {len(merged)} upcoming events")


def refresh_restaurants():
    try:
        food = restaurants()
    except requests.RequestException as error:
        raise RuntimeError("Beer Sheva restaurant source unavailable; preserving the existing directory") from error
    if not food:
        raise RuntimeError("No verified Beer Sheva listings; preserving the existing restaurant directory")
    write("restaurants", {"checked_at": TODAY, "items": food})
    print(f"Beer Sheva: {len(food)} verified restaurant directory entries")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("section", choices=("events", "restaurants"), nargs="?", default="events")
    args = cli.parse_args()
    if args.section == "events":
        refresh_events()
    else:
        refresh_restaurants()


if __name__ == "__main__":
    main()
