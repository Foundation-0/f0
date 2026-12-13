#!/usr/bin/env python3
"""Check docs/data/breakthroughs.json, and print it as the tracker issue's tables. Standard library only, no network.

The Breakthroughs page (docs/breakthroughs/) draws every entry from docs/data/breakthroughs.json, which mirrors the
tracker issue https://github.com/Foundation-0/f0/issues/82. A change to the tracker reaches the site as a pull request
that edits the JSON; this script is the gate for that pull request (scripts/check_site.py runs it too):

  schema   the file matches docs/data/breakthroughs.schema.json (types, enums, patterns, lengths, no extra fields)
  ids      every id is a unique slug, so each entry keeps its own address on the page (#b-<id>)
  links    every link is on github.com under the entry's own organisation and repository
  totals   meta.total_breakthroughs, total_lean_theorems, total_repos and orgs agree with the items
  sense    dates are real and not after meta.updated_utc; a mutation audit kills no more than it ran;
           an entry with no Lean theorems does not claim they import only Init
  hygiene  no host paths and no internal work-tracking codes in any string (public copy only)
  home     the counts printed on the home page (data-bt="...") match the file

Usage:
  python3 scripts/validate_breakthroughs.py               check the site's copy; exit 0 = clean
  python3 scripts/validate_breakthroughs.py FILE          check another copy (a new export, before it replaces the site's)
  python3 scripts/validate_breakthroughs.py --markdown    print the tracker tables (one per domain) as Markdown
  python3 scripts/validate_breakthroughs.py --markdown FILE

Typical update: edit the tracker issue, export the same entries to JSON, run this script on the export, copy it to
docs/data/breakthroughs.json, run `node scripts/prerender.mjs docs/breakthroughs/index.html` to refresh the page's
no-JavaScript copy, update the home page counts if they changed, and open a pull request.
"""
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')
DATA = os.path.join(DOCS, 'data', 'breakthroughs.json')
SCHEMA = os.path.join(DOCS, 'data', 'breakthroughs.schema.json')

# Strings that must never reach public copy: paths on someone's machine, and work-tracking codes (a word of capitals,
# a hyphen and a number). Standard names that share that shape are listed in CODE_OK.
HOST_PATH = re.compile(r'(?:^|[\s(\'"`])(?:/home/|/Users/|/root/|/tmp/|/mnt/|~/|[A-Za-z]:\\)')
CODE = re.compile(r'\b[A-Z][A-Z0-9]{1,6}-[0-9]{1,4}[a-z]?\b')
CODE_OK = {'AVX-512', 'AVX-256', 'SHA-1', 'SHA-224', 'SHA-256', 'SHA-384', 'SHA-512', 'AES-128', 'AES-192',
           'AES-256', 'UTF-8', 'UTF-16', 'ISO-8601', 'RFC-3339', 'CRC-32', 'CRC-64', 'MD-5', 'IEEE-754', 'ASCII-7'}
TRACK = re.compile(r'\bTrack [A-Z]\d|\bB(?:[1-9]|[1-5][0-9]|6[0-4])\b|#77[0-9]{2}\b')
ORGS = ('Foundation-0', 'Moissanite-Labs', 'aska-physical')


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


# ---------------- the JSON-Schema subset the schema file uses (as in scripts/check_site.py) ----------------
def check_value(errs, where, v, spec):
    t = spec.get('type')
    types = t if isinstance(t, list) else [t]
    py = {'string': str, 'integer': int, 'boolean': bool, 'array': list, 'object': dict, 'null': type(None)}
    if t and not any(isinstance(v, py[x]) and not (x == 'integer' and isinstance(v, bool)) for x in types):
        errs.append(f'{where}: expected {t}, got {type(v).__name__}')
        return
    if 'enum' in spec and v not in spec['enum']:
        errs.append(f'{where}: {v!r} is not one of {spec["enum"]}')
    if isinstance(v, str):
        if 'minLength' in spec and len(v) < spec['minLength']:
            errs.append(f'{where}: shorter than {spec["minLength"]} characters')
        if 'maxLength' in spec and len(v) > spec['maxLength']:
            errs.append(f'{where}: {len(v)} characters, more than {spec["maxLength"]}')
        if 'pattern' in spec and not re.search(spec['pattern'], v):
            errs.append(f'{where}: {v!r} does not match {spec["pattern"]}')
    if isinstance(v, int) and not isinstance(v, bool):
        if 'minimum' in spec and v < spec['minimum']:
            errs.append(f'{where}: {v} < {spec["minimum"]}')
        if 'maximum' in spec and v > spec['maximum']:
            errs.append(f'{where}: {v} > {spec["maximum"]}')
    if isinstance(v, list):
        if 'minItems' in spec and len(v) < spec['minItems']:
            errs.append(f'{where}: fewer than {spec["minItems"]} items')
        if 'maxItems' in spec and len(v) > spec['maxItems']:
            errs.append(f'{where}: more than {spec["maxItems"]} items')
        for i, x in enumerate(v):
            check_value(errs, f'{where}[{i}]', x, spec.get('items', {}))
    if isinstance(v, dict):
        props = spec.get('properties', {})
        for k in spec.get('required', []):
            if k not in v:
                errs.append(f'{where}: missing {k}')
        if spec.get('additionalProperties') is False:
            for k in v:
                if k not in props:
                    errs.append(f'{where}: unexpected field {k}')
        for k, x in v.items():
            if k in props:
                check_value(errs, f'{where}.{k}', x, props[k])


def strings(v, where):
    if isinstance(v, str):
        yield where, v
    elif isinstance(v, list):
        for i, x in enumerate(v):
            yield from strings(x, f'{where}[{i}]')
    elif isinstance(v, dict):
        for k, x in v.items():
            yield from strings(x, f'{where}.{k}')


def real_date(s, fmt):
    try:
        datetime.datetime.strptime(s, fmt)
        return True
    except (TypeError, ValueError):
        return False


def check_data(d, schema):
    """Every problem with one parsed breakthroughs file, as a list of messages (empty = clean)."""
    errs = []
    if not isinstance(d, dict):
        return ['top level: expected an object with "meta" and "items"']
    check_value(errs, 'breakthroughs', d, schema)
    meta, items = d.get('meta'), d.get('items')
    if not isinstance(meta, dict) or not isinstance(items, list):
        return errs or ['top level: needs "meta" {} and "items" []']
    rows = [x for x in items if isinstance(x, dict)]
    stamp = meta.get('updated_utc')
    if not real_date(stamp, '%Y-%m-%dT%H:%M:%SZ'):
        errs.append(f'meta.updated_utc: {stamp!r} is not a real UTC time')
        stamp = None
    seen = set()
    for i, it in enumerate(rows):
        where = f'items[{i}]({it.get("id", "?")})'
        iid = it.get('id')
        if iid in seen:
            errs.append(f'{where}: id is used twice')
        seen.add(iid)
        date = it.get('date')
        if not real_date(date, '%Y-%m-%d'):
            errs.append(f'{where}: date {date!r} is not a real day')
        elif stamp and date > stamp[:10]:
            errs.append(f'{where}: date {date} is after meta.updated_utc {stamp}')
        org, repo, url = it.get('org'), str(it.get('repo', '')), str(it.get('pr_or_url', ''))
        if repo.split('/')[0] != org:
            errs.append(f'{where}: repo {repo} is not under its org {org}')
        if not re.fullmatch(r'https://github\.com/' + re.escape(repo) + r'(?:/pull/[0-9]+)?', url):
            errs.append(f'{where}: pr_or_url {url} is not {repo} or one of its pull requests')
        if it.get('status') == 'Merged' and '/pull/' not in url:
            errs.append(f'{where}: a merged entry must name the pull request that was merged')
        v = it.get('verification') if isinstance(it.get('verification'), dict) else {}
        lean = v.get('lean_theorems')
        if v.get('lean_pure_init') is True and not (isinstance(lean, int) and lean > 0):
            errs.append(f'{where}: lean_pure_init is true but the entry lists no Lean theorems')
        m = re.fullmatch(r'([0-9]+)/([0-9]+)', str(v.get('mutants_killed') or ''))
        if m and (int(m.group(1)) > int(m.group(2)) or int(m.group(2)) == 0):
            errs.append(f'{where}: mutants_killed {v.get("mutants_killed")} kills more than it ran')
        tags = it.get('tags') if isinstance(it.get('tags'), list) else []
        if len(tags) != len(set(map(str, tags))):
            errs.append(f'{where}: a tag is listed twice')
    for where, s in strings(d, 'breakthroughs'):
        hp = HOST_PATH.search(s)
        if hp:
            errs.append(f'{where}: names a path on a machine ({s[hp.start():hp.end() + 40]!r}); public copy only')
        for code in CODE.findall(s):
            if code not in CODE_OK:
                errs.append(f'{where}: {code!r} looks like a work-tracking code; public copy only (or add a real name to CODE_OK)')
        if TRACK.search(s):
            errs.append(f'{where}: {TRACK.search(s).group(0)!r} looks like a work-tracking code; public copy only')
    want = totals(rows)
    for k in ('total_breakthroughs', 'total_lean_theorems', 'total_repos'):
        if meta.get(k) != want[k]:
            errs.append(f'meta.{k}: {meta.get(k)!r}, but the items give {want[k]}')
    orgs = meta.get('orgs') if isinstance(meta.get('orgs'), list) else []
    if len(orgs) != len(set(orgs)) or set(orgs) != set(want['orgs']):
        errs.append(f'meta.orgs: {orgs}, but the items name {want["orgs"]}')
    return errs


def totals(rows):
    lean = [r.get('verification', {}).get('lean_theorems') for r in rows if isinstance(r.get('verification'), dict)]
    status = {}
    for r in rows:
        status[r.get('status')] = status.get(r.get('status'), 0) + 1
    orgs = [o for o in ORGS if any(r.get('org') == o for r in rows)]
    return {'total_breakthroughs': len(rows),
            'total_lean_theorems': sum(x for x in lean if isinstance(x, int) and not isinstance(x, bool)),
            'total_repos': len({r.get('repo') for r in rows}),
            'orgs': orgs,
            'domains': len({r.get('domain') for r in rows}),
            'merged': status.get('Merged', 0),
            'open': status.get('Open PR', 0),
            'published': status.get('Published', 0),
            'not_on_main': status.get('Not on main', 0)}


# ---------------- the home page counts ----------------
def check_home(d, docs=DOCS):
    """The home page prints a few counts from this file in plain HTML (<span data-bt="total">45</span>); they must
    agree with it. Returns a list of messages."""
    path = os.path.join(docs, 'index.html')
    try:
        with open(path, encoding='utf-8') as f:
            src = f.read()
    except OSError as e:
        return [f'index.html: {e}']
    rows = [x for x in d.get('items', []) if isinstance(x, dict)] if isinstance(d, dict) else []
    t = totals(rows)
    want = {'total': t['total_breakthroughs'], 'lean': t['total_lean_theorems'], 'repos': t['total_repos'],
            'orgs': len(t['orgs']), 'merged': t['merged'], 'open': t['open']}
    errs = []
    found = re.findall(r'data-bt="([a-z]+)"[^>]*>([^<]*)<', src)
    for k, text in found:
        if k not in want:
            errs.append(f'index.html: data-bt="{k}" is not a count this script knows ({sorted(want)})')
        elif text.replace(',', '').strip() != str(want[k]):
            errs.append(f'index.html: data-bt="{k}" says {text!r}, data/breakthroughs.json gives {want[k]:,}')
    if 'breakthroughs/' in src and not found:
        errs.append('index.html: links to the Breakthroughs page but prints none of its counts with data-bt')
    return errs


def check_site_copy(docs=DOCS):
    """What scripts/check_site.py runs: the site's file against the schema, and the home page against the file."""
    try:
        d = load_json(os.path.join(docs, 'data', 'breakthroughs.json'))
        schema = load_json(os.path.join(docs, 'data', 'breakthroughs.schema.json'))
    except (OSError, ValueError) as e:
        return [f'data/breakthroughs.json: {e}']
    return check_data(d, schema) + check_home(d, docs)


# ---------------- Markdown, as the tracker issue lays it out ----------------
DOMAINS = ('Mathematics', 'Physics & Geometry', 'Efficient Computing', 'Systems & Control', 'Materials & Physical',
           'Historical Science & Method')


def cell(s):
    return str(s).replace('|', '\\|').replace('\n', ' ')


def verification_md(v):
    parts = []
    if v.get('lean_theorems'):
        parts.append(f'{v["lean_theorems"]} Lean 4')
    if v.get('c11_throughput'):
        parts.append(f'C11 {v["c11_throughput"]}')
    if v.get('mutants_killed'):
        parts.append(f'{v["mutants_killed"]} mutants')
    return ' · '.join(parts) if parts else v.get('oracle_type', '')


def markdown(d):
    rows = d['items']
    out = []
    for dom in DOMAINS:
        group = [r for r in rows if r['domain'] == dom]
        if not group:
            continue
        lean = sum(r['verification']['lean_theorems'] for r in group)
        out += [f'## {dom} ({len(group)} · `{lean:,}` Pure-`Init` Lean theorems)', '',
                '| Date | Breakthrough | Repository / PR | Key Verified Invariant | Verification | Status |',
                '| --- | --- | --- | --- | --- | --- |']
        for r in group:
            m = re.search(r'/pull/([0-9]+)$', r['pr_or_url'])
            label = f'{r["repo"]}#{m.group(1)}' if m else r['repo']
            out.append(f'| {r["date"]} | **{cell(r["title"])}** | [`{label}`]({r["pr_or_url"]}) | '
                       f'{cell(r["key_invariant"])} | {cell(verification_md(r["verification"]))} | {r["status"]} |')
        out.append('')
    return '\n'.join(out).rstrip('\n') + '\n'


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    path = os.path.abspath(args[0]) if args else DATA
    try:
        d = load_json(path)
        schema = load_json(SCHEMA)
    except (OSError, ValueError) as e:
        print(f'FAIL {path}: {e}')
        return 1
    errs = check_data(d, schema)
    if path == DATA:
        errs += check_home(d)
    if errs:
        for e in errs:
            print('FAIL', e, file=sys.stderr if '--markdown' in argv else sys.stdout)
        return 1
    if '--markdown' in argv:
        sys.stdout.write(markdown(d))
        return 0
    t = totals(d['items'])
    print(f'breakthroughs: {t["total_breakthroughs"]} entries, {t["total_lean_theorems"]:,} Lean theorems, '
          f'{t["total_repos"]} repositories, {len(t["orgs"])} organisations, {t["domains"]} domains '
          f'({t["merged"]} merged, {t["open"]} open pull requests); all checks pass')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
