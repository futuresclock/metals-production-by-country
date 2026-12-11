#!/usr/bin/env python3
"""Refresh a fixed set of public USGS JSON files; no authentication or Git calls."""
import hashlib
from pathlib import Path
import sys
from urllib.request import HTTPRedirectHandler, Request, build_opener

from contract import JSON_FILES, MANIFEST, META, STEMS, decode, outputs

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = 'https://metalsgowhere.com/data/'
MAX_BYTES = 8 * 1024 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Dataset redirects require source review')


def fetch_bytes(name):
    if name not in JSON_FILES:
        raise ValueError('Not an allowlisted public JSON file: ' + name)
    url = BASE_URL + name
    request = Request(url, headers={'Accept': 'application/json', 'Accept-Encoding': 'identity',
                                   'User-Agent': 'mgw-open-usgs/1.0 (+https://metalsgowhere.com/atlas/en/sources/)'})
    with build_opener(NoRedirect()).open(request, timeout=30) as response:
        if response.status != 200 or response.geturl() != url:
            raise ValueError('Unexpected HTTP response for ' + name)
        if response.headers.get_content_type() != 'application/json':
            raise ValueError('Expected application/json: ' + name)
        raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError('Dataset size limit exceeded: ' + name)
        return raw


def refresh(root=ROOT, fetch=fetch_bytes):
    # Download and validate everything before the first write. A failing field
    # guard aborts the bundle rather than quietly removing restricted columns.
    incoming = {name: fetch(name) for name in JSON_FILES}
    parsed = {name: decode(raw) for name, raw in incoming.items()}
    expected = outputs({stem: parsed[stem + '.json'] for stem in STEMS}, parsed[META])
    if parsed[MANIFEST] != decode(expected[MANIFEST]):
        raise ValueError('Public manifest does not match validated JSON and generated CSV')
    for name in JSON_FILES:
        if incoming[name] != expected[name]:
            raise ValueError('Unexpected noncanonical JSON bytes: ' + name)
    changed = False
    for name, raw in expected.items():
        target = Path(root) / 'data' / name
        if target.is_file() and target.read_bytes() == raw:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        print(f'Updated data/{name}: {hashlib.sha256(raw).hexdigest()}')
        changed = True
    print('Changed snapshot.' if changed else 'No changes; no commit, tag or release needed.')
    return changed


if __name__ == '__main__':
    try:
        refresh()
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f'Update failed: {error}', file=sys.stderr)
        sys.exit(1)
