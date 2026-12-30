import io
import tempfile
from unittest.mock import MagicMock
from download_transit_feed import download, requests, zipfile, Path, REQUIRED

buf = io.BytesIO()
with zipfile.ZipFile(buf, 'w') as archive:
    for name in REQUIRED:
        archive.writestr(name, 'test')

def response(blob):
    result = MagicMock()
    result.__enter__.return_value.iter_content.return_value = [blob]
    return result

with tempfile.TemporaryDirectory() as folder:
    target = Path(folder) / 'feed.zip'
    get = MagicMock(side_effect=[requests.ConnectTimeout(),response(b'bad'),response(buf.getvalue())])
    download(target,get,lambda _: None)
    assert target.read_bytes() == buf.getvalue() and get.call_count == 3
    try:
        download(target,MagicMock(side_effect=requests.Timeout()),lambda _: None)
    except requests.Timeout:
        assert target.read_bytes() == buf.getvalue()
    else:
        raise AssertionError('outage hidden')
