#!/usr/bin/env python3
"""Snapshot the organisation's public work in progress into docs/data/org.json.

The site's Workbench page (docs/research/workbench/) draws from this file: every public repository in
Foundation-0, its branches, its open pull requests, and the pull requests merged in the last WINDOW days.
It holds titles, logins, dates and counts only. It never copies the text of a pull request.

    GH_TOKEN=... python3 scripts/org_map.py        # .github/workflows/pages.yml runs this at deploy time

Standard library only. What it reads:

  1. GitHub search, repositories:  org:Foundation-0 is:public           (the list of public repositories)
  2. GitHub search, pull requests: org:Foundation-0 is:pr is:public ...  (open; merged since the window start)
  3. git ls-remote --heads on each public repository                     (branch heads; needs no token)

A pull request is kept only if its repository is in list 1, so a private repository can never enter the
file even if a token could see it (the site gate checks every URL in the file as well).

scripts/org_map.json holds the editorial switches, each with its reason: repositories left out altogether,
repositories shown by name and counts only (no description, no titles), and single pull requests left out.
The file says how many were left out, so its totals stay honest.

A pull request title is its author's own wording. Nothing here has been checked by this script: an open
pull request is a proposal, and the page says so wherever it shows one.
"""
import datetime
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

ORG = 'Foundation-0'
HOME = f'https://github.com/{ORG}'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', 'data', 'org.json')
CONFIG = os.path.join(ROOT, 'scripts', 'org_map.json')
API = 'https://api.github.com/'
WINDOW = 30           # days of merged pull requests kept
SLICE = 5             # days per merged-search query (GitHub search returns at most 1000 results a query)
NAME = re.compile(r'[A-Za-z0-9._-]+')
NOTE = ('Public work in progress across the Foundation-0 organisation, built by scripts/org_map.py when the site is '
        'published: public repositories, branch counts, open pull requests, and pull requests merged in the last '
        f'{WINDOW} days. Titles, logins, dates and counts only; titles are their authors\' own words and nothing '
        'here was checked by the script. "updated" is when it was built.')


def api(path, params):
    """GET one GitHub REST endpoint with the token in GH_TOKEN; return the parsed answer or exit with the status."""
    token = os.environ.get('GH_TOKEN')
    if not token:
        sys.exit('org_map: set GH_TOKEN (the workflow passes its GITHUB_TOKEN)')
    url = API + path + '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        'Authorization': f'Bearer {token}', 'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'foundation0-org-map'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f'org_map: GitHub answered HTTP {e.code} for {path}')
    except (urllib.error.URLError, TimeoutError) as e:
        sys.exit(f'org_map: could not reach GitHub ({e})')


def ls_remote(repo):
    """Branch heads of a public repository as {branch: sha}, read anonymously with git."""
    try:
        out = subprocess.run(['git', 'ls-remote', '--heads', f'{HOME}/{repo}'], capture_output=True, text=True,
                             timeout=120, check=True, env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'}).stdout
    except (OSError, subprocess.SubprocessError) as e:
        sys.exit(f'org_map: git ls-remote failed for {repo} ({e})')
    heads = {}
    for line in out.splitlines():
        sha, _, ref = line.partition('\t')
        if ref.startswith('refs/heads/') and re.fullmatch(r'[0-9a-f]{40}', sha):
            heads[ref[len('refs/heads/'):]] = sha
    return heads


def search(kind, query):
    """Every result of one search query (at most 1000; the caller keeps its queries below that)."""
    items, page = [], 1
    while True:
        d = api(f'search/{kind}', {'q': query, 'sort': 'created' if kind == 'issues' else 'updated', 'order': 'asc',
                                   'per_page': 100, 'page': page})
        if d.get('incomplete_results'):
            sys.exit(f'org_map: GitHub returned incomplete results for "{query}"; try again')
        got = d.get('items') or []
        items.extend(got)
        total = d.get('total_count', 0)
        if total > 1000:
            sys.exit(f'org_map: the query "{query}" has {total} results, over the 1000 a search returns; shorten SLICE')
        if len(items) >= total or not got:
            return items
        page += 1


def load_config(path=CONFIG):
    with open(path, encoding='utf-8') as f:
        c = json.load(f)
    return ({str(x['repository']) for x in c.get('repositories_left_out', [])},
            {str(x['repository']) for x in c.get('repositories_counts_only', [])},
            {(str(x['repository']), int(x['number'])) for x in c.get('pulls_left_out', [])})


def repo_of(item):
    """'name' from an issue-search item's repository_url, or None if it is not one of this organisation's."""
    m = re.fullmatch(rf'https://api\.github\.com/repos/{re.escape(ORG)}/([A-Za-z0-9._-]+)', str(item.get('repository_url')))
    return m.group(1) if m else None


def pull(item, repo, merged):
    u = item.get('user') or {}
    row = {'number': item['number'], 'title': str(item.get('title') or '').strip(),
           'author': u.get('login'), 'agent': u.get('type') == 'Bot',
           'created': item['created_at'], 'url': f'{HOME}/{repo}/pull/{item["number"]}'}
    if merged:
        row['merged'] = (item.get('pull_request') or {}).get('merged_at') or item.get('closed_at')
    else:
        row['updated'] = item['updated_at']
        row['draft'] = bool(item.get('draft'))
    return row


def snapshot(today, config=CONFIG):
    left_out, counts_only, pulls_out = load_config(config)
    start = today - datetime.timedelta(days=WINDOW)

    found = search('repositories', f'org:{ORG} is:public fork:true')
    repos, hidden = {}, 0
    for r in found:
        name = r.get('name')
        if r.get('private') or r.get('visibility') != 'public' or not isinstance(name, str) or not NAME.fullmatch(name):
            continue   # never list anything that is not plainly public
        if (r.get('owner') or {}).get('login') != ORG:
            continue
        if name in left_out:
            hidden += 1
            continue
        quiet = name in counts_only
        lic = (r.get('license') or {}).get('spdx_id')
        repos[name] = {
            'name': name, 'url': f'{HOME}/{name}',
            'description': None if quiet else (str(r.get('description') or '').strip() or None),
            'default_branch': r.get('default_branch'), 'head': None,
            'pushed': r.get('pushed_at'), 'created': r.get('created_at'),
            'license': lic if lic and lic != 'NOASSERTION' else None,
            'fork': bool(r.get('fork')), 'archived': bool(r.get('archived')), 'counts_only': quiet,
            'branches': 0, 'open_count': 0, 'merged_count': 0, 'open': [], 'merged': []}

    for name, row in repos.items():
        heads = ls_remote(name)
        row['head'] = (heads.get(row['default_branch']) or '')[:7] or None
        row['branches'] = len([b for b in heads if b != row['default_branch']])

    pulls_hidden = 0

    def place(items, merged, skip=()):
        nonlocal pulls_hidden
        seen = set()
        for it in items:
            name = repo_of(it)
            if name not in repos or not isinstance(it.get('pull_request'), dict):
                continue          # a repository that is not in the public list, or an issue
            key = (name, it['number'])
            if key in seen or key in skip:
                continue
            seen.add(key)
            row = repos[name]
            row['merged_count' if merged else 'open_count'] += 1
            if key in pulls_out:
                pulls_hidden += 1
                continue
            if not row['counts_only']:
                row['merged' if merged else 'open'].append(pull(it, name, merged))
        return seen

    opened = search('issues', f'org:{ORG} is:pr is:open is:public')
    merged, day = [], start
    while day <= today:
        end = min(day + datetime.timedelta(days=SLICE - 1), today)
        merged.extend(search('issues', f'org:{ORG} is:pr is:merged is:public merged:{day.isoformat()}..{end.isoformat()}'))
        day = end + datetime.timedelta(days=1)
    # A pull request merged while this script runs is in both answers. It is merged: list it once, as merged.
    place(opened, False, skip=place(merged, True))

    rows = sorted(repos.values(), key=lambda r: r['name'].lower())
    for row in rows:
        row['open'].sort(key=lambda p: (p['updated'], p['number']), reverse=True)
        row['merged'].sort(key=lambda p: (str(p['merged']), p['number']), reverse=True)
    return {
        'note': NOTE, 'org': ORG, 'url': HOME,
        'window': {'from': start.isoformat(), 'to': today.isoformat(), 'days': WINDOW},
        'totals': {'repositories': len(rows), 'branches': sum(r['branches'] for r in rows),
                   'open': sum(r['open_count'] for r in rows), 'merged': sum(r['merged_count'] for r in rows),
                   'drafts': sum(1 for r in rows for p in r['open'] if p['draft'])},
        'left_out': {'repositories': hidden, 'counts_only': sum(1 for r in rows if r['counts_only']), 'pulls': pulls_hidden},
        'repositories': rows}


def main(out=OUT, now=None, config=CONFIG):
    stamp = now or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    today = datetime.date.fromisoformat(stamp[:10])
    snap = snapshot(today, config)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump({'updated': stamp, **snap}, f, ensure_ascii=False, indent=1)
        f.write('\n')
    t = snap['totals']
    print(f'org_map: wrote {os.path.relpath(out)} ({t["repositories"]} repositories, {t["open"]} open and '
          f'{t["merged"]} merged pull requests since {snap["window"]["from"]}, {t["branches"]} branches)')


if __name__ == '__main__':
    main()
