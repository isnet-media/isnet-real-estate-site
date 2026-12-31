"""Cross-check public price shards and branch evidence before releasing a repair."""
from collections import Counter
from datetime import date, datetime
import json
from pathlib import Path
import sys
import subprocess

from super_schedule import TZ, expected_collection_day
from recover_super_sources import CITIES

ROOT = Path(__file__).resolve().parents[1]


def verify(city):
    if city not in CITIES:
        raise ValueError(city)
    data = ROOT / ('SUPER.' + city) / 'data'
    def read(name):
        return json.loads((data / (name + '.json')).read_text())
    catalog, prices, report = map(read, ['catalog', 'prices', 'refresh-status'])
    branches = {b['id']: b for b in prices['branches']}
    assert catalog['branches'] == prices['branches']
    assert len(branches) == prices['branch_count'] == len(prices['branches'])
    rows = {row[0]: row for row in catalog['rows']}
    assert len(rows) == len(catalog['rows']) == prices['product_count']
    counts = Counter()
    for path in (data / 'offers').glob('*.json'):
        for key, product in json.loads(path.read_text()).items():
            offers = product['offers']
            row = rows.pop(key)
            assert offers and len(offers) == row[7], key
            ids = [o['branch_id'] for o in offers]
            assert len(set(ids)) == len(ids) and ids == row[8], key
            assert min((o['price'] for o in offers if o.get('eligible_for_basket') and o['price']>0),
                       default=None) == row[6], key
            counts.update(ids)
    assert not rows and set(counts) == set(branches)
    assert sum(counts.values()) == catalog['offer_count'] == prices['offer_count']
    cutoff = expected_collection_day(datetime.now(TZ))
    evidence = {r['branch_id']:r for r in report['branches']}
    retained = set()
    for key, branch in branches.items():
        assert counts[key] == branch['product_count'], key
        entry = evidence[key]
        if date.fromisoformat(branch['file_date']) < cutoff:
            assert entry['status']=='retained_previous', (city,key,branch['file_date'])
            retained.add(key)
        if entry['status']=='updated' and not entry.get('skipped_healthy'):
            assert entry['file_date'] == branch['file_date'] and entry['files'] == branch['source_files'], key
    if retained:
        # A failed source must keep the exact previous evidence and prices.
        def previous(path):
            return json.loads(subprocess.check_output(
                ['git','show','HEAD:'+str(path.relative_to(ROOT))],cwd=ROOT))
        old = {b['id']:b for b in previous(data/'prices.json')['branches']}
        assert all(old[k]==branches[k] for k in retained)
        def subset(shard):
            return {(pid,o['branch_id']):o for pid,p in shard.items()
                    for o in p['offers'] if o['branch_id'] in retained}
        for path in (data/'offers').glob('*.json'):
            assert subset(previous(path))==subset(json.loads(path.read_text())), path
        print(city,'WARNING unchanged older sources', sorted(retained))
    print(city,len(branches),sum(counts.values()),'verified',dict(Counter(b['file_date'] for b in branches.values())))


if __name__ == '__main__':
    for city in sys.argv[1:] or CITIES:
        verify(city)
