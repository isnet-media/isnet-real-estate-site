"""Download one complete official timetable before either collector runs."""
import sys
import time
import zipfile
from pathlib import Path
import requests
from collect_city_bus import SOURCE

REQUIRED = {'trips.txt','routes.txt','agency.txt','calendar.txt','stop_times.txt','stops.txt'}


def download(target, get=requests.get, sleep=time.sleep):
    partial = target.with_suffix('.part')
    for attempt in range(3):
        try:
            with get(SOURCE, stream=True, timeout=(35, 90)) as response:
                response.raise_for_status()
                with partial.open('wb') as out:
                    for chunk in response.iter_content(1024 * 1024):
                        out.write(chunk)
            with zipfile.ZipFile(partial) as archive:
                if REQUIRED.difference(archive.namelist()) or any(not archive.getinfo(n).file_size for n in REQUIRED):
                    raise zipfile.BadZipFile('Missing GTFS tables')
            partial.replace(target)
            return
        except (requests.RequestException, zipfile.BadZipFile) as exc:
            partial.unlink(missing_ok=True)
            if attempt == 2 or (getattr(exc, 'response', None) is not None and
                                exc.response.status_code < 500 and exc.response.status_code not in (408, 429)):
                raise
            print(f'GTFS {type(exc).__name__}, retrying download', flush=True)
            sleep(10 * (attempt+1))


if __name__ == '__main__':
    download(Path(sys.argv[1]))
