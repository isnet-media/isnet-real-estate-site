#!/usr/bin/env python3
"""Refresh original Cinema City and Planet schedules for Beer Sheva only."""

import json
import re
from concurrent.futures import ThreadPoolExecutor

import planet_rishon_source as planet
import refresh_ashdod_cinema as cinema
from sync_beer_sheva_events import CITY, SLUG, read, write

PLANET_URL = planet.SITE + "/cinemas/beersheva/1074"
CITY_URL = cinema.CITY + "/city/beer-sheva"

TRAILER_FIELDS = (
    "trailer_youtube_id", "trailer_url", "trailer_source_url",
    "trailer_source_name", "trailer_verification",
)
SHARED_EDITIONS = ("ashdod", "rishon-lezion")
FOCKER_PLANET_ID = "planet:8181s2r1"


def verified(movie):
    evidence = movie.get("trailer_verification") or {}
    return bool(movie.get("trailer_youtube_id") and evidence.get("youtube_id") == movie["trailer_youtube_id"])


def share_verified_trailers(movies):
    # Only film-level data crosses editions. Schedules and booking links stay local.
    by_title = {}
    by_source = {}
    for slug in SHARED_EDITIONS:
        path = cinema.ROOT / "events-preview" / slug / "data/cinema.json"
        for other in json.loads(path.read_text())["movies"]:
            if not verified(other):
                continue
            by_title.setdefault(cinema.base_title(other["title"]), []).append(other)
            for source in other.get("source_movies", {}):
                by_source.setdefault(source, []).append(other)

    for movie in movies:
        if verified(movie):
            continue
        sources = set(movie.get("source_movies", {}))
        direct = [other for source in sorted(sources) for other in by_source.get(source, ())]
        same_title = by_title.get(cinema.base_title(movie["title"]), [])
        compatible = [
            other for other in same_title
            if not (movie.get("year") and other.get("year") and movie["year"] != other["year"])
        ]
        matches = [*direct, *compatible]
        if matches:
            def rank(other):
                proof = other["trailer_verification"]
                return (
                    proof.get("publisher_kind") == "official_publisher",
                    bool(sources & other.get("source_movies", {}).keys()),
                    bool(re.search("[א-ת]", proof.get("title") or "")),
                )
            trailer = max(matches, key=rank)
            movie.update({key: trailer[key] for key in TRAILER_FIELDS if trailer.get(key)})
        elif FOCKER_PLANET_ID in sources:
            row = cinema.verify_trailer({
                "title": movie["title"],
                "trailer_url": "https://www.youtube.com/watch?v=9CKu3WoMYCg",
            })
            evidence = row.get("trailer_verified") or {}
            if evidence.get("author") == "Paramount Pictures International" and "Focker In-Law" in (evidence.get("title") or ""):
                movie.update(
                    trailer_youtube_id=evidence["youtube_id"], trailer_url=row["trailer_url"],
                    trailer_source_url=row["trailer_url"], trailer_source_name=evidence["author"],
                    trailer_verification={**evidence, "publisher_kind": "official_publisher"},
                )


def source_result(collect, poster, source_url):
    try:
        rows = [item for item in collect() if item.get("sessions")]
        if not rows:
            raise ValueError("No scheduled sessions verified")
        trailer_titles = {}
        for row in rows:
            video = cinema.youtube_id(row.get("trailer_url"))
            if video:
                trailer_titles.setdefault(video, set()).add(cinema.base_title(row["title"]))

        def verify_media(row):
            video = cinema.youtube_id(row.get("trailer_url"))
            if video and len(trailer_titles[video]) == 1:
                cinema.verify_trailer(row)
            return poster(row)

        with ThreadPoolExecutor(max_workers=8) as pool:
            rows = list(pool.map(verify_media, rows))
        return {"status": "ok", "movies": rows, "source_url": source_url,
                "sessions": sum(len(item["sessions"]) for item in rows)}
    except (ValueError, KeyError, OSError, TypeError) as error:
        return {"status": "failed", "error": str(error)[:300], "movies": [], "source_url": source_url}


def refresh():
    cinema.CITY_SLUG = SLUG
    cinema.VENUES.update({"cinema-city": "סינמה סיטי באר שבע", "planet": "פלאנט באר שבע"})
    existing = read("cinema", {"city": CITY, "movies": []})
    with ThreadPoolExecutor(max_workers=2) as pool:
        city = pool.submit(source_result, cinema.collect_city, cinema.verify_poster, CITY_URL)
        other = pool.submit(source_result, lambda: planet.collect("1074", PLANET_URL, CITY),
                            planet.verify_poster, PLANET_URL)
        results = {"cinema-city": city.result(), "planet": other.result()}
    if not any(value["status"] == "ok" for value in results.values()) and not existing["movies"]:
        raise RuntimeError("No original local cinema schedule could be verified")
    updated, report = cinema.merge(existing, results)
    share_verified_trailers(updated["movies"])
    report["beer_sheva_verified_trailers"] = sum(verified(movie) for movie in updated["movies"])
    updated.update(city=CITY, source_url=CITY_URL, source_name="סינמה סיטי ופלאנט באר שבע")
    report["city"] = CITY
    write("cinema", updated)
    write("cinema-refresh-status", report)
    print({key: (value["status"], value.get("sessions"), value.get("error")) for key, value in results.items()})


if __name__ == "__main__":
    refresh()
