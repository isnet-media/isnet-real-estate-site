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
