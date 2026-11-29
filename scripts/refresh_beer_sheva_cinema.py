#!/usr/bin/env python3
"""Refresh original Cinema City and Planet schedules for Beer Sheva only."""

from concurrent.futures import ThreadPoolExecutor

import planet_rishon_source as planet
import refresh_ashdod_cinema as cinema
from sync_beer_sheva_events import CITY, SLUG, read, write

PLANET_URL = planet.SITE + "/cinemas/beersheva/1074"
CITY_URL = cinema.CITY + "/city/beer-sheva"


def source_result(collect, poster, source_url):
    try:
        rows = [item for item in collect() if item.get("sessions")]
        if not rows:
            raise ValueError("No scheduled sessions verified")
        with ThreadPoolExecutor(max_workers=8) as pool:
            rows = list(pool.map(poster, rows))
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
    updated.update(city=CITY, source_url=CITY_URL, source_name="סינמה סיטי ופלאנט באר שבע")
    report["city"] = CITY
    write("cinema", updated)
    write("cinema-refresh-status", report)
    print({key: (value["status"], value.get("sessions"), value.get("error")) for key, value in results.items()})


if __name__ == "__main__":
    refresh()
