"""Offline acceptance for all-or-nothing validation and unchanged weekly checks."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import update
from contract import JSON_FILES, MANIFEST, META, STEMS, assert_public, decode, json_bytes, outputs


class UpdateTests(unittest.TestCase):
    def setUp(self):
        self.good = {name: (ROOT / 'data' / name).read_bytes() for name in JSON_FILES}

    def test_initial_snapshot_and_repeated_checks_are_identical(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertTrue(update.refresh(root, self.good.__getitem__))
            before = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in (root / 'data').iterdir()}
            self.assertFalse(update.refresh(root, self.good.__getitem__))
            after = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in (root / 'data').iterdir()}
            self.assertEqual(before, after)
            for name, (raw, _) in before.items():
                self.assertEqual(raw, (ROOT / 'data' / name).read_bytes())

    def test_corruption_or_last_download_failure_writes_nothing(self):
        for mode in ('hash', 'quantity', 'last_download', 'metadata'):
            incoming = dict(self.good)
            if mode == 'hash':
                value = decode(incoming[MANIFEST]); value['files'][0]['sha256'] = '0' * 64
                incoming[MANIFEST] = json_bytes(value)
            elif mode == 'quantity':
                value = decode(incoming[STEMS[0] + '.json']); value[0]['quantity'] = -1
                incoming[STEMS[0] + '.json'] = json_bytes(value)
            elif mode == 'metadata':
                incoming[META] = b'[]\n'
            def fetch(name):
                if mode == 'last_download' and name == MANIFEST:
                    raise OSError('download interrupted')
                return incoming[name]
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                with self.assertRaises((ValueError, OSError)):
                    update.refresh(root, fetch)
                self.assertEqual(list(root.iterdir()), [])

    def test_valid_changed_snapshot_then_no_change(self):
        datasets = {stem: decode(self.good[stem + '.json']) for stem in STEMS}
        cell = next(row for row in datasets[STEMS[0]] if row['qualifier'] == 'value')
        cell['quantity'] += 1
        cell['raw_quantity'] = str(cell['quantity'])
        changed = outputs(datasets, decode(self.good[META]))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertTrue(update.refresh(root, self.good.__getitem__))
            self.assertTrue(update.refresh(root, changed.__getitem__))
            self.assertFalse(update.refresh(root, changed.__getitem__))
            self.assertEqual((root / 'data' / MANIFEST).read_bytes(), changed[MANIFEST])

    def test_project_company_and_unknown_fields_rejected_before_any_write(self):
        for key in ('project', 'projectId', 'company', 'companyName', 'companies', '项目', '公司产量', 'unexpected'):
            incoming = dict(self.good)
            value = decode(incoming[STEMS[0] + '.json'])
            value[0][key] = {'value': 42}
            incoming[STEMS[0] + '.json'] = json_bytes(value)
            with self.subTest(key=key), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                with self.assertRaises(ValueError):
                    update.refresh(root, incoming.__getitem__)
                self.assertFalse((root / 'data').exists())
        with self.assertRaises(ValueError):
            assert_public({'nested': [{'notes': '{"companyId": 1}'}]})

    def test_duplicate_keys_nan_bounds_units_and_arbitrary_sources_rejected(self):
        for raw in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"project_id":1}'):
            with self.assertRaises(ValueError):
                decode(raw)
        with self.assertRaises(ValueError):
            update.fetch_bytes('../../private.json')
        with self.assertRaises(ValueError):
            update.NoRedirect().redirect_request(None, None, 302, '', {}, 'https://example.com')
        for status, url, content_type, body in (
            (404, update.BASE_URL + JSON_FILES[0], 'application/json', b'{}'),
            (200, 'https://example.com/data.json', 'application/json', b'{}'),
            (200, update.BASE_URL + JSON_FILES[0], 'text/html', b'<html>'),
            (200, update.BASE_URL + JSON_FILES[0], 'application/json', b'x' * (update.MAX_BYTES + 1)),
        ):
            class Response:
                def __enter__(self): return self
                def __exit__(self, *args): pass
                def geturl(self): return url
                def read(self, limit): return body[:limit]
            response = Response(); response.status = status
            from email.message import Message
            response.headers = Message(); response.headers['Content-Type'] = content_type
            with self.subTest(status=status, url=url, content_type=content_type), patch('update.build_opener') as opener:
                opener.return_value.open.return_value = response
                with self.assertRaises(ValueError):
                    update.fetch_bytes(JSON_FILES[0])


if __name__ == '__main__':
    unittest.main()
