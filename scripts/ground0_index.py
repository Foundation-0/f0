#!/usr/bin/env python3
"""Mirror the ground0 catalogue into docs/data/ground0.json.

Foundation-0/ground0 is the organisation's permanent index of results: each entry pins one published result
to the commit that first published it, in the repository where the work lives. This script copies the part
of its PROVENANCE_MANIFEST.json the site shows: per entry the title, the catalogue's own summary, the
repository, the commit, the date, the catalogue's novelty tier and its kind of check. It adds nothing and
rates nothing; every label in the output is ground0's own.

    python3 scripts/ground0_index.py                      # fetch the manifest from ground0's main branch
    python3 scripts/ground0_index.py --from path/to/PROVENANCE_MANIFEST.json

Standard library only; the fetch needs no token (the catalogue is public). .github/workflows/pages.yml runs it
at deploy time, so an entry merged into ground0 reaches the site at the next deploy. "updated" is when the
copy was made; "generated" is the manifest's own timestamp.
"""
import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.request

LEDGER = 'Foundation-0/ground0'
HOME = f'https://github.com/{LEDGER}'
RAW = f'https://raw.githubusercontent.com/{LEDGER}/main/PROVENANCE_MANIFEST.json'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', 'data', 'ground0.json')
NOTE = ('Copy of the public catalogue Foundation-0/ground0 (PROVENANCE_MANIFEST.json), made by scripts/ground0_index.py '
        'when the site is published. Titles, summaries, novelty tiers ("tier") and kinds of check ("oracle") are the '
        'catalogue\'s own words and ratings; the site adds none. "generated" is the manifest\'s timestamp, "updated" is '
        'when this copy was made.')
SHA = re.compile(r'[0-9a-f]{40}')
STAMP = re.compile(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ')
TIERS = ('N1', 'N2')                                                   # the site gate knows these and no others;
ORACLES = ('C11', 'CUDA', 'Lean4', 'empirical', 'exact-Q', 'methodology')  # a new one stops here, not at the gate
REPO = re.compile(r'[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]+')


def fetch(url=RAW):
    req = urllib.request.Request(url, headers={'User-Agent': 'foundation0-ground0-index'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f'ground0_index: GitHub answered HTTP {e.code} for the manifest')
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        sys.exit(f'ground0_index: could not read the manifest ({e})')


def index(manifest):
    if manifest.get('ledger_repo') != LEDGER or not isinstance(manifest.get('entries'), list):
        sys.exit('ground0_index: this is not the ground0 manifest')
    allowed = set(manifest.get('public_origin_repos') or [])
    topics = [{'folder': t['folder'], 'title': t['title'], 'url': f'{HOME}/tree/main/{t["folder"]}'}
              for t in manifest.get('topics') or []]
    folders = {t['folder'] for t in topics}
    entries = []
    for e in manifest['entries']:
        repo, sha, slug = str(e.get('origin_repo')), str(e.get('origin_commit_sha')), str(e.get('slug'))
        if repo not in allowed or not REPO.fullmatch(repo) or not SHA.fullmatch(sha) or e.get('topic_folder') not in folders:
            sys.exit(f'ground0_index: entry {slug!r} is not on the manifest\'s public list, or is malformed')
        merged = e.get('merge_status') == 'on-main'
        pr = None if merged else e.get('pull_request_url')
        th = e.get('theorem_count')
        if (e.get('novelty_tier') not in TIERS or e.get('oracle_type') not in ORACLES
                or not STAMP.fullmatch(str(e.get('original_published_utc')))
                or not (th is None or isinstance(th, int) and not isinstance(th, bool) and th > 0)
                or not merged and not (isinstance(pr, str) and re.fullmatch(rf'https://github\.com/{re.escape(repo)}/pull/[0-9]+', pr))):
            sys.exit(f'ground0_index: entry {slug!r} uses a tier, a kind of check, a date or a state this site does not know yet')
        entries.append({
            'slug': slug, 'title': str(e['title']).strip(), 'summary': str(e['summary']).strip(),
            'topic': e['topic_folder'], 'repository': repo, 'commit': sha,
            'commit_url': f'https://github.com/{repo}/commit/{sha}',
            'entry_url': f'{HOME}/blob/main/{e["topic_folder"]}/README.md#{slug}',
            'published': e['original_published_utc'], 'tier': e['novelty_tier'], 'oracle': e['oracle_type'],
            'theorems': th, 'merged': merged, 'pull_url': pr})
    entries.sort(key=lambda x: (x['published'], x['slug']), reverse=True)
    repos = sorted({x['repository'] for x in entries}, key=str.lower)
    return {'note': NOTE, 'ledger': LEDGER, 'url': HOME, 'generated': manifest.get('generated_at_utc'),
            'totals': {'entries': len(entries), 'theorems': sum(x['theorems'] or 0 for x in entries),
                       'repositories': len(repos), 'organisations': len({r.split('/')[0] for r in repos}),
                       'topics': len(topics), 'pending': sum(1 for x in entries if not x['merged'])},
            'topics': topics, 'entries': entries}


def main(out=OUT, now=None, source=None):
    if source:
        with open(source, encoding='utf-8') as f:
            manifest = json.load(f)
    else:
        manifest = fetch()
    snap = index(manifest)
    stamp = now or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    with open(out, 'w', encoding='utf-8') as f:
        json.dump({'updated': stamp, **snap}, f, ensure_ascii=False, indent=1)
        f.write('\n')
    t = snap['totals']
    print(f'ground0_index: wrote {os.path.relpath(out)} ({t["entries"]} entries from {t["repositories"]} repositories '
          f'in {t["organisations"]} organisations, {t["theorems"]} Lean theorems)')


if __name__ == '__main__':
    args = sys.argv[1:]
    main(source=args[1] if len(args) == 2 and args[0] == '--from' else None)
