"""Refresh independent Ofek date evidence without editing the public listings."""
import json
from datetime import datetime
from sync_ashdod_local import SOURCES, OUT, Z, page, fetch_once, extract_ofek_events

if __name__ == '__main__':
    name = 'ofek_ashdod'
    spec = SOURCES[name]
    rows = extract_ofek_events(page(spec['url']), spec, fetch_once, limit=1000)
    if not rows:
        raise SystemExit('No verified dates. Keeping previous evidence.')
    events = [dict(start_date=r['start_date'], start_time=r['start_time'], title=r['title'],
                   content_source_url=r['ticket_url'], local_source_name=name) for r in rows]
    evidence = dict(verified_at=datetime.now(Z).isoformat(), source=spec['url'], events=events)
    out = OUT/'ofek-verified-dates.json'
    tmp = out.with_suffix('.tmp')
    tmp.write_text(json.dumps(evidence, ensure_ascii=False, indent=2)+'\n')
    tmp.replace(out)
