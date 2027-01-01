"""Daily read-only health checks for all event editions, including both TLV feeds."""
import json
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1] / "events-preview"
CITIES = "ashdod rishon-lezion yavne kiryat-gat holon herzliya beer-sheva ramat-gan-givatayim tel-aviv".split()
TZ = ZoneInfo("Asia/Jerusalem")


def current(event, now):
    day = now.date().isoformat()
    end = event.get("end_date") or event.get("start_date") or (event.get("start") or "")[:10]
    if end < day or event.get("duplicate_of") or event.get("is_active") is False:
        return False
    if end == day and event.get("end_time"):
        finish = event["end_time"][:5]
        if finish >= (event.get("start_time") or "")[:5] and finish <= now.strftime("%H:%M"):
            return False
    return not any(event.get(k) in {"archived", "cancelled", "canceled", "draft", "hidden", "deleted", "trashed", "unpublished"} for k in ("status", "publication_status"))


def compare(previous, counts):
    for key, before in previous.items():
        after = counts.get(key, 0)
        if before and (not after or before >= 10 and after * 2 < before):
            yield f"{key} dropped from {before} to {after}"


def audit(city, now):
    folder = ROOT / city / "data"
    counts = Counter()
    alerts = []
    def read(name):
        return json.loads((folder / (name + ".json")).read_text())
    def age(name, stamp):
        if not stamp or datetime.fromisoformat(stamp[:10]).date() < now.date() - timedelta(days=1):
            alerts.append(f"{city}/{name} stale as of {stamp}")
    feed = read("events")
    stamp = feed.get("generated_at") or feed.get("updated_at")
    if city in ("ashdod", "rishon-lezion"):
        sync = json.loads((ROOT / "source-sync-report.json").read_text())
        statuses = sync["cities"][city]["sources"]
        if any(v.get("status") == "ok" for v in statuses.values()) and not sync["dry_run"]:
            stamp = max(stamp or "", sync["run_at"])
        else:
            alerts.append(f"{city} no successful city sources")
    age("events", stamp)
    items = feed["events"]
    if city == "tel-aviv":
        kids = read("children")
        age("children", kids.get("updated_at"))
        for calendar in [feed, kids]:
            for source in calendar["sources"]:
                if source.get("status") == "failed":
                    alerts.append(f"{city} source failed: {source['name']}")
        items = items + kids["events"]
    for event in items:
        if current(event, now):
            counts[city + "/events"] += 1
            categories = {event.get("category")}
            categories.update(m.get("category") for m in event.get("category_memberships") or [] if m.get("category"))
            for category in categories:
                counts[city + "/category/" + str(category)] += 1
    if city == "ashdod":
        for group in ('lecture', 'kids', 'music', 'theatre', 'standup', 'workshop', 'seniors', 'exhibition'):
            if not counts[city + '/category/' + group]:
                alerts.append(f"ashdod/{group} no current listings")
        for source in ('ashdod-local', 'ashdod-supplemental', 'mevalim-ashdod-direct'):
            report = json.loads((ROOT / "admin/data" / (source + "-report.json")).read_text())
            report_at = report.get("at")
            if not report_at or now - datetime.fromisoformat(report_at) > timedelta(hours=48):
                alerts.append(f"ashdod/{source} no recent import as of {report_at}")
        fixtures = [e for e in items if e.get("source") == "ashdod_fixtures" and
                    e.get("category") == "sport" and current(e, now) and
                    (e["start_date"], e["start_time"]) > (now.date().isoformat(), now.strftime("%H:%M"))]
        if not fixtures:
            alerts.append("ashdod/sport no upcoming confirmed home games")
        for branch in ("כדורגל", "כדורסל", "כדורעף גברים", "כדורעף נשים"):
            age("sport/" + branch, max((e["last_verified_at"] for e in fixtures
                                        if e["sport_branch"] == branch), default=None))
    for name in (["cinema-local", "cinema-additional"] if city == "tel-aviv" else ["cinema"]):
        feed = read(name)
        age(name, feed.get("schedule_checked_at") or feed.get("updated_at") or (stamp if city == "yavne" else None))
        for film in feed["movies"]:
            active = False
            for venue in film["venues"]:
                if any(day > now.date().isoformat() or day == now.date().isoformat() and t > now.strftime("%H:%M")
                       for day, times in venue["schedule"].items() for t in times):
                    active = True
                    counts[city + "/venue/" + str(venue.get("id") or venue["name"])] += 1
            if active:
                counts[city + "/" + name] += 1
        if not counts[city + "/" + name]:
            alerts.append(f"{city}/{name} empty")
    for key in ["events", "category/kids"]:
        if not counts[city + "/" + key]:
            alerts.append(f"{city}/{key} empty")
    return counts, alerts


def main():
    now = datetime.now(TZ)
    counts, alerts = {}, []
    baseline = Path("event-counts.json")
    for city in CITIES:
        try:
            city_counts, issues = audit(city, now)
            counts.update(city_counts)
            alerts.extend(issues)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            alerts.append(f"{city} invalid feed {exc}")
    if baseline.exists():
        alerts.extend(compare(json.loads(baseline.read_text()), counts))
    print(json.dumps(counts, ensure_ascii=False, sort_keys=True))
    for issue in alerts:
        print("::error title=Event freshness::" + issue.replace("\n", " "))
    if alerts:
        raise SystemExit(1)
    baseline.write_text(json.dumps(counts, sort_keys=True))


if __name__ == "__main__":
    main()
