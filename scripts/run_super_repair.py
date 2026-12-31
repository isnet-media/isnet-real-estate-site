"""Run only missed official branches, rebuild affected baskets and test locally.

Use a clean, current checkout after Tuesday collection. Does not push or merge.
Run one process per city for memory isolation. Never publish failed city builds.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from datetime import datetime
from recover_super_sources import CITIES
from super_schedule import TZ

ROOT = Path(__file__).resolve().parents[1]


def run(script, *args):
    runtime = 'node' if script.endswith('.cjs') else sys.executable
    subprocess.run([runtime, 'scripts/'+script, *args], cwd=ROOT, check=True)


def build(city):
    if city == 'ASHDOD':
        for script in ('build_super_city_basket.py', 'test_super_city_basket.py',
                       'build_super_smart_shopping.py', 'test_super_smart_shopping.cjs',
                       'test_super_homepage.py', 'audit_super_site.py'):
            run(script)
    else:
        run(f'build_{city.lower()}_super.py')
        if city == 'TLV':
            run('test_tlv_super_pipeline.py')
            run('test_tlv_super_guard.py')
        else:
            run(f'test_{city.lower()}_super.py', '--deployment-only')
    run('check_super_repair_output.py', city)


def repair(city):
    base = ROOT / ('SUPER.' + city)
    if subprocess.check_output(['git','status','--porcelain','--',base.name],cwd=ROOT):
        raise RuntimeError('Refusing to overwrite existing changes in '+city)
    with tempfile.TemporaryDirectory() as tmp:
        options = [] if datetime.now(TZ).weekday()==1 else ['--weekly-repair']
        run('recover_super_sources.py','--city',city,'--raw-dir',tmp,*options)
    report = json.loads((base/'data/refresh-status.json').read_text())
    if not subprocess.check_output(['git','diff','--name-only','--',base.name],cwd=ROOT):
        print(city,'no changes')
        return
    if not any(b['status']=='updated' and not b.get('skipped_healthy') for b in report['branches']):
        raise RuntimeError('No additional branch verified; do not publish '+city)
    build(city)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--city',choices=CITIES)
    city = parser.parse_args().city
    failures = []
    for target in ([city] if city else CITIES):
        try:
            repair(target)
        except (RuntimeError, subprocess.CalledProcessError, OSError, ValueError) as exc:
            print(target,exc,file=sys.stderr)
            failures.append(target)
        else:
            print('CHECKED',target,flush=True)
    if failures:
        raise SystemExit('Do not publish: '+', '.join(failures))
