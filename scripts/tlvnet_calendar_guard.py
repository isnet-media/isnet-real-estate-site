"""Reject partial snapshots when a previously active calendar stops responding."""
from datetime import datetime
import json


def verify_feed(path, reports, now):
    if not path.exists():
        return
    existing = json.loads(path.read_text())
    active = {e["source"] for e in existing["events"] if datetime.fromisoformat(e["start"]) > now}
    failed = []
    for report in reports:
        if report["name"] not in active:
            continue
        if report["status"] != "ok" and not report.get("retained"):
            failed.append(report["name"])
        elif report["status"] == "ok" and not report.get("count"):
            failed.append(report["name"])
    if failed:
        raise RuntimeError(f"Keeping previous {path.name}: empty or failed active sources {failed}")


def recover_children(previous, reports, now):
    """Only carry future listings through a short outage, never a full outage."""
    if not any(r['status']=='ok' and r.get('count') for r in reports):
        return []
    retained = []
    for report in reports:
        if report['status']=='ok' and report.get('count'):
            continue
        active = [e for e in previous if e['source']==report['name'] and datetime.fromisoformat(e['start']) > now]
        if active and all(e.get('verified_at') and 0 <= (now-datetime.fromisoformat(e['verified_at'])).total_seconds() <= 86400 for e in active):
            retained.extend(active)
            report.update(status='retained',retained=len(active),attempted_at=now.isoformat(),
                          last_verified_at=min(e['verified_at'] for e in active))
            report.pop('checked_at',None)
            print(f"::warning::Retaining {len(active)} verified upcoming listings from {report['name']}")
    return retained
