from audit_event_freshness import current, compare, datetime, TZ
now = datetime(2027, 1, 1, 8, 45, tzinfo=TZ)
e = dict(start_date="2027-01-01")
assert current(e, now)
assert not current(dict(e, end_time="08:45"), now)
assert current(dict(e, end_time="08:46"), now)
assert not current(dict(e, publication_status="hidden"), now)
assert not current(dict(e, status="cancelled"), now)
assert not current(dict(e, start_date="2026-12-31"), now)
assert len(list(compare({"cinema":30, "sport":2}, {"cinema":12}))) == 2
assert not list(compare({"sport":3,"kids":20}, {"sport":1,"kids":11}))
