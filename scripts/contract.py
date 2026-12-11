"""Standard-library serialization and validation shared with the dataset repository."""
import csv
import hashlib
import io
import json
import math
import re

STEMS = (
    'usgs-mcs-country-production',
    'usgs-mcs-country-reserves',
    'usgs-mcs-country-capacity',
    'usgs-mcs-supply-watch-denominators',
)
FIELDS = ('metal', 'country', 'year', 'quantity', 'unit', 'basis', 'estimated',
          'usgs_table', 'usgs_url', 'mcs_edition', 'raw_quantity', 'qualifier',
          'row_type', 'notes')
METALS = frozenset(('copper', 'nickel', 'aluminium', 'zinc', 'lead', 'tin',
                    'lithium', 'iron-ore', 'cobalt'))
BASES = {
    STEMS[0]: {'mine', 'refinery', 'smelter', 'usable_ore', 'contained_iron'},
    STEMS[1]: {'reserves', 'reserves_crude_ore', 'reserves_contained_iron'},
    STEMS[2]: {'yearend_smelter_capacity'},
    STEMS[3]: {'mine'},
}
META = 'usgs-mcs-metadata.json'
MANIFEST = 'usgs-mcs-manifest.json'
JSON_FILES = tuple(stem + '.json' for stem in STEMS) + (META, MANIFEST)
LICENSE = 'https://creativecommons.org/licenses/by/4.0/'


def assert_public(value, path='$'):
    """Fail closed on project/company fields, including nested and camelCase keys."""
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', str(key).casefold())
            if any(word in normalized for word in ('project', 'company', 'companies', '项目', '公司')):
                raise ValueError(f'{path}/{key}: project/company fields are forbidden')
            assert_public(child, path + '/' + str(key))
    elif isinstance(value, list):
        for i, child in enumerate(value):
            assert_public(child, f'{path}[{i}]')
    elif isinstance(value, str) and value.lstrip().startswith(('{', '[')):
        try:
            embedded = json.loads(value)
        except ValueError:
            return
        assert_public(embedded, path + '/embedded')


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key: ' + key)
        result[key] = value
    return result


def decode(raw):
    def invalid(value):
        raise ValueError('Invalid JSON constant: ' + value)
    value = json.loads(raw.decode('utf-8'), object_pairs_hook=_pairs, parse_constant=invalid)
    assert_public(value)
    return value


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')


def csv_bytes(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator='\n')
    writer.writeheader()
    for row in rows:
        writer.writerow({**row, 'estimated': str(row['estimated']).lower()})
    return stream.getvalue().encode('utf-8')


def chapter_url(url, metal):
    chapter = 'aluminum' if metal == 'aluminium' else metal
    return bool(re.fullmatch(r'https://pubs\.usgs\.gov/periodicals/mcs(\d{4})/mcs\1-'
                             + re.escape(chapter) + r'\.pdf', url))


def validate_rows(stem, rows):
    assert_public(rows)
    if not isinstance(rows, list) or not rows:
        raise ValueError(stem + ': expected nonempty row array')
    identities = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != set(FIELDS):
            raise ValueError(stem + ': unexpected row fields')
        if row['metal'] not in METALS or row['basis'] not in BASES[stem]:
            raise ValueError(stem + ': unapproved metal/basis')
        if not all(isinstance(row[k], str) and row[k] for k in
                   ('country', 'unit', 'usgs_table', 'usgs_url', 'mcs_edition')):
            raise ValueError(stem + ': missing provenance or identity')
        if not chapter_url(row['usgs_url'], row['metal']) or not re.fullmatch(r'\d{4}-\d{2}', row['mcs_edition']):
            raise ValueError(stem + ': unapproved source/edition')
        if '/mcs' + row['mcs_edition'][:4] + '/' not in row['usgs_url']:
            raise ValueError(stem + ': source edition mismatch')
        if row['year'] is not None and (type(row['year']) is not int or not 1900 <= row['year'] <= 2200):
            raise ValueError(stem + ': invalid year')
        if (stem == STEMS[1]) != (row['year'] is None):
            raise ValueError(stem + ': reserves have no annual flow year')
        if type(row['estimated']) is not bool or row['row_type'] not in {'country_or_territory', 'aggregate', 'world'}:
            raise ValueError(stem + ': invalid flag/row type')
        if not isinstance(row['notes'], str) or not isinstance(row['raw_quantity'], str):
            raise ValueError(stem + ': invalid qualification')
        q = row['quantity']
        if q is not None and (type(q) not in (int, float) or not math.isfinite(q) or q < 0):
            raise ValueError(stem + ': invalid quantity')
        qualifier = row['qualifier']
        if qualifier not in {'value', 'greater_than', 'withheld', 'not_available', 'missing', 'none_reported'}:
            raise ValueError(stem + ': invalid qualifier')
        if (q is None) != (qualifier in {'withheld', 'not_available', 'missing'}):
            raise ValueError(stem + ': missing-value mismatch')
        if qualifier in {'value', 'greater_than'}:
            raw = row['raw_quantity'].replace(',', '').strip().lstrip('>').lstrip('e').strip()
            if not re.fullmatch(r'\d+(?:\.\d+)?', raw) or float(raw) != q:
                raise ValueError(stem + ': raw/numeric quantity mismatch')
        if qualifier == 'greater_than' and not row['raw_quantity'].startswith('>'):
            raise ValueError(stem + ': lost lower-bound sign')
        identity = tuple(row[k] for k in ('metal', 'country', 'year', 'basis'))
        if identity in identities:
            raise ValueError(stem + ': duplicate observation')
        identities.add(identity)


def outputs(datasets, metadata):
    """Complete deterministic bundle, without a fetch-time-only change."""
    if set(datasets) != set(STEMS):
        raise ValueError('Unexpected dataset set')
    assert_public(metadata)
    if (not isinstance(metadata, dict) or metadata.get('schema') != 'mgw-open-usgs-v1' or metadata.get('license') != LICENSE
            or not isinstance(metadata.get('sources'), dict)):
        raise ValueError('Unexpected metadata contract')
    result = {}
    for stem in STEMS:
        validate_rows(stem, datasets[stem])
        result[stem + '.json'] = json_bytes(datasets[stem])
        result[stem + '.csv'] = csv_bytes(datasets[stem])
    result[META] = json_bytes(metadata)
    manifest = {'schema': 'mgw-open-usgs-manifest-v1', 'files': [
        {'path': name, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
         'rows': len(datasets[name.rsplit('.', 1)[0]]) if name != META else None}
        for name, raw in sorted(result.items())]}
    result[MANIFEST] = json_bytes(manifest)
    return result
