#!/usr/bin/env python3
"""Workbench data tests (no network): scripts/org_map.py against canned GitHub answers, scripts/ground0_index.py
against a canned manifest, and the site gate's checks of docs/data/org.json and docs/data/ground0.json
against corrupted copies.

    python3 tests/run_org.py
"""
import copy
import importlib.util
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORG = 'https://github.com/Foundation-0'
fails = []


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check(cond, what):
    print(('PASS: ' if cond else 'FAIL: ') + what)
    if not cond:
        fails.append(what)


def repo(name, **kw):
    return {'name': name, 'owner': {'login': kw.get('owner', 'Foundation-0')}, 'private': kw.get('private', False),
            'visibility': kw.get('visibility', 'public'), 'description': kw.get('description', f'About {name}.'),
            'default_branch': 'main', 'pushed_at': '2026-12-01T08:00:00Z', 'created_at': '2026-10-19T08:00:00Z',
            'license': kw.get('license', {'spdx_id': 'Apache-2.0'}), 'fork': kw.get('fork', False), 'archived': False}


def pr(name, n, title, created, merged=None, draft=False, login='someone', kind='User', org='Foundation-0'):
    return {'repository_url': f'https://api.github.com/repos/{org}/{name}', 'number': n, 'title': title,
            'user': {'login': login, 'type': kind}, 'created_at': created, 'updated_at': merged or created,
            'closed_at': merged, 'draft': draft, 'body': 'TEXT THAT MUST NOT BE COPIED',
            'pull_request': {'merged_at': merged}}


REPOS = [repo('alpha'), repo('beta', description=None, license=None), repo('quiet'), repo('gone'),
         repo('secret', private=True, visibility='private'), repo('elsewhere', owner='Someone-Else'), repo('bad name')]
OPEN = [pr('alpha', 7, '<script>alert(1)</script> & "quotes"', '2026-10-20T10:00:00Z', draft=True),
        pr('alpha', 9, 'Add a certificate', '2026-11-30T10:00:00Z', login='a-bot[bot]', kind='Bot'),
        pr('alpha', 9, 'Add a certificate', '2026-11-30T10:00:00Z'),                         # the same one twice
        pr('alpha', 3, 'Withheld by the switches', '2026-11-01T10:00:00Z'),
        pr('alpha', 5, 'Merged in the window', '2026-11-10T10:00:00Z'),                      # merged while the script ran
        pr('quiet', 2, 'A title the site must not repeat', '2026-11-29T10:00:00Z'),
        pr('secret', 1, 'From a private repository', '2026-11-29T10:00:00Z'),
        pr('gone', 4, 'From a repository left out', '2026-11-29T10:00:00Z'),
        pr('alpha', 1, 'From another organisation', '2026-11-29T10:00:00Z', org='Other-Org'),
        {**pr('alpha', 11, 'An issue, not a pull request', '2026-11-29T10:00:00Z'), 'pull_request': None}]
MERGED = [pr('alpha', 5, 'Merged in the window', '2026-11-10T10:00:00Z', merged='2026-11-12T09:00:00Z'),
          pr('beta', 1, 'First', '2026-11-03T10:00:00Z', merged='2026-11-03T12:00:00Z'),
          pr('quiet', 1, 'Another title not to repeat', '2026-11-20T10:00:00Z', merged='2026-11-21T10:00:00Z')]
CONFIG = {'repositories_left_out': [{'repository': 'gone', 'reason': 'test'}],
          'repositories_counts_only': [{'repository': 'quiet', 'reason': 'test'}],
          'pulls_left_out': [{'repository': 'alpha', 'number': 3, 'reason': 'test'}]}


def fake_api(calls):
    def api(path, params):
        q = params['q']
        calls.append(q)
        assert params.get('order') == 'asc' and params.get('sort'), 'every search is sorted, so paging cannot skip a result'
        assert 'org:Foundation-0' in q and 'is:public' in q, 'every query is scoped to the public organisation'
        if path == 'search/repositories':
            return {'total_count': len(REPOS), 'items': copy.deepcopy(REPOS)}
        assert path == 'search/issues' and 'is:pr' in q
        if 'is:open' in q:
            return {'total_count': len(OPEN), 'items': copy.deepcopy(OPEN)}
        lo, hi = q.split('merged:')[1].split('..')
        got = [m for m in MERGED if lo <= m['pull_request']['merged_at'][:10] <= hi]
        return {'total_count': len(got), 'items': copy.deepcopy(got)}
    return api


def main():
    om = load('org_map', 'scripts/org_map.py')
    tmp = tempfile.mkdtemp(prefix='f0-org-')
    cfg = os.path.join(tmp, 'switches.json')
    json.dump(CONFIG, open(cfg, 'w'))
    out = os.path.join(tmp, 'org.json')

    # 1. the fetch script
    calls = []
    om.api = fake_api(calls)
    om.ls_remote = lambda name: {'main': 'a' * 40, 'work': 'b' * 40, 'more': 'c' * 40} if name == 'alpha' else {'main': 'd' * 40}
    om.main(out=out, now='2026-12-02T03:00:00Z', config=cfg)
    d = json.load(open(out, encoding='utf-8'))
    by = {r['name']: r for r in d['repositories']}
    check(sorted(by) == ['alpha', 'beta', 'quiet'], 'only public repositories of this organisation are listed; one is left out by the switches')
    check(d['window'] == {'from': '2026-11-02', 'to': '2026-12-02', 'days': 30}, 'the window is the 30 days up to the build day')
    merged_q = [c for c in calls if 'is:merged' in c]
    check(len(merged_q) == 7 and merged_q[0].endswith('merged:2026-11-02..2026-11-06') and merged_q[-1].endswith('merged:2026-12-02..2026-12-02'),
          'merged pull requests are fetched in 5-day slices that cover the window exactly once')
    a = by['alpha']
    check(a['branches'] == 2 and a['head'] == 'aaaaaaa', 'branches are counted besides the main branch; head is its short commit')
    check([p['number'] for p in a['open']] == [9, 7] and a['open_count'] == 3, 'open pull requests: newest activity first, a repeat dropped, a withheld one counted but not listed')
    check(a['open'][1]['title'] == '<script>alert(1)</script> & "quotes"' and a['open'][1]['draft'] is True, 'titles are stored as given (the page escapes them); drafts are marked')
    check(a['open'][0]['agent'] is True and a['open'][0]['author'] == 'a-bot[bot]', 'a GitHub app is marked as one')
    check(a['merged'][0]['merged'] == '2026-11-12T09:00:00Z' and a['merged_count'] == 1, 'a merged pull request keeps its merge time')
    check(5 not in [p['number'] for p in a['open']] and [p['number'] for p in a['merged']] == [5],
          'a pull request merged while the script ran is listed once, as merged')
    check(by['beta']['description'] is None and by['beta']['license'] is None, 'a missing description or licence becomes null')
    qt = by['quiet']
    check(qt['counts_only'] and qt['open'] == [] and qt['merged'] == [] and qt['description'] is None and qt['open_count'] == 1 and qt['merged_count'] == 1,
          'a repository shown by counts only carries counts and no text')
    text = json.dumps(d)
    check('TEXT THAT MUST NOT BE COPIED' not in text and 'not repeat' not in text and 'private repository' not in text and 'left out' not in text.replace('left_out', ''),
          'no pull request text, no withheld title and nothing from a private repository is copied')
    check(d['totals'] == {'repositories': 3, 'branches': 2, 'open': 4, 'merged': 3, 'drafts': 1}, 'totals count what the lists and counts hold')
    check(d['left_out'] == {'repositories': 1, 'counts_only': 1, 'pulls': 1}, 'the file says how much the switches left out')

    # 2. the gate accepts it, and the committed files, and refuses corrupted copies
    site = load('check_site', 'scripts/check_site.py')
    os.makedirs(os.path.join(tmp, 'data'), exist_ok=True)

    def gate(doc, name, fn):
        with open(os.path.join(tmp, 'data', name), 'w', encoding='utf-8') as f:
            json.dump(doc, f)
        site.DOCS = tmp
        del site.errs[:]
        getattr(site, fn)()
        return list(site.errs)

    real = json.load(open(os.path.join(ROOT, 'docs', 'data', 'org.json'), encoding='utf-8'))
    check(gate(d, 'org.json', 'check_org') == [], 'gate accepts the test snapshot')
    check(gate(real, 'org.json', 'check_org') == [], 'gate accepts the committed docs/data/org.json')
    probes = {
        'a pull request from another repository': lambda x: x['repositories'][0]['open'][0].update(url=f'{ORG}/members/pull/9'),
        'a pull request link off GitHub': lambda x: x['repositories'][0]['open'][0].update(url='https://example.com/pull/9'),
        'a repository link to another organisation': lambda x: x['repositories'][0].update(url='https://github.com/Other-Org/alpha'),
        'the text of a pull request': lambda x: x['repositories'][0]['open'][0].update(body='some text'),
        'an extra field on a repository': lambda x: x['repositories'][0].update(readme='some text'),
        'a title on a repository shown by counts only': lambda x: x['repositories'][2]['open'].append(dict(x['repositories'][0]['open'][0], url=f'{ORG}/quiet/pull/9')),
        'a description on a repository shown by counts only': lambda x: x['repositories'][2].update(description='About it.'),
        'totals that do not match the lists': lambda x: x['totals'].update(open=99),
        'more pull requests listed than counted': lambda x: x['repositories'][0].update(open_count=1),
        'a pull request listed twice': lambda x: x['repositories'][0]['open'].append(dict(x['repositories'][0]['open'][0])),
        'a bad timestamp': lambda x: x['repositories'][0]['open'][0].update(created='yesterday'),
        'a merge outside the window': lambda x: x['repositories'][0]['merged'][0].update(merged='2026-09-01T00:00:00Z'),
        'repositories out of order': lambda x: x['repositories'].reverse(),
        'a login that is not a login': lambda x: x['repositories'][0]['open'][0].update(author='<b>x</b>'),
        'a window that does not end on the build day': lambda x: x['window'].update(to='2026-12-01'),
        'a wrong count of what was left out': lambda x: x['left_out'].update(counts_only=0),
        'a window whose days do not match its dates': lambda x: x['window'].update(days=100000),
        'a date that does not exist': lambda x: x['repositories'][0]['open'][0].update(created='2026-13-40T00:00:00Z'),
        'a pull request opened after the build day': lambda x: x['repositories'][0]['open'][0].update(created='2026-12-05T00:00:00Z'),
        'a repository named with dots only': lambda x: x['repositories'][0].update(name='..', url=f'{ORG}/..'),
        'two repositories that would share one place on the page': lambda x: (x['repositories'][0].update(name='be.ta', url=f'{ORG}/be.ta'), x['repositories'][1].update(name='be-ta', url=f'{ORG}/be-ta')),
    }
    om.api = lambda path, params: {'total_count': 1, 'incomplete_results': True, 'items': []}
    try:
        om.main(out=os.path.join(tmp, 'partial.json'), now='2026-12-02T03:00:00Z', config=cfg)
        stopped = False
    except SystemExit:
        stopped = True
    check(stopped, 'the script stops when GitHub says a search answer is incomplete')
    for what, f in probes.items():
        bad = copy.deepcopy(d)
        f(bad)
        check(gate(bad, 'org.json', 'check_org') != [], f'gate refuses {what}')

    # 3. the ground0 copy
    g0 = load('ground0_index', 'scripts/ground0_index.py')
    sha = '0123456789abcdef0123456789abcdef01234567'
    entry = {'slug': 'one-result', 'title': 'One result', 'summary': 'What it is.', 'verification_summary': 'How.', 'topic_folder': '01-topic',
             'origin_repo': 'Foundation-0/alpha', 'origin_commit_sha': sha, 'original_published_utc': '2026-11-01T00:00:00Z',
             'novelty_tier': 'N1', 'oracle_type': 'exact-Q', 'theorem_count': None, 'merge_status': 'on-main', 'pull_request_url': None,
             'key_files': ['PROOF.md'], 'license': 'Apache-2.0'}
    pending = {**entry, 'slug': 'in-review', 'title': 'In review', 'origin_repo': 'Sister-Org/beta', 'original_published_utc': '2026-11-05T00:00:00Z',
               'oracle_type': 'Lean4', 'theorem_count': 12, 'merge_status': 'pull-request-head-pending-merge',
               'pull_request_url': 'https://github.com/Sister-Org/beta/pull/4'}
    manifest = {'ledger_repo': 'Foundation-0/ground0', 'generated_at_utc': '2026-12-01T10:00:00Z',
                'public_origin_repos': ['Foundation-0/alpha', 'Sister-Org/beta'],
                'topics': [{'folder': '01-topic', 'title': 'A topic', 'entry_count': 2, 'theorem_count': 12}], 'entries': [entry, pending]}
    src = os.path.join(tmp, 'manifest.json')
    json.dump(manifest, open(src, 'w'))
    gout = os.path.join(tmp, 'ground0.json')
    g0.main(out=gout, now='2026-12-02T03:00:00Z', source=src)
    g = json.load(open(gout, encoding='utf-8'))
    check([e['slug'] for e in g['entries']] == ['in-review', 'one-result'], 'ground0 copy: newest entry first')
    check(g['totals'] == {'entries': 2, 'theorems': 12, 'repositories': 2, 'organisations': 2, 'topics': 1, 'pending': 1}, 'ground0 copy: totals counted from the entries')
    check(g['entries'][0]['merged'] is False and g['entries'][0]['pull_url'].endswith('/pull/4') and g['entries'][1]['pull_url'] is None,
          'ground0 copy: an entry still in a pull request says so and links it')
    check('verification_summary' not in json.dumps(g) and 'key_files' not in json.dumps(g), 'ground0 copy: only the fields the site shows')
    off = copy.deepcopy(manifest)
    off['entries'][0]['origin_repo'] = 'Foundation-0/private-thing'
    json.dump(off, open(src, 'w'))
    try:
        g0.main(out=os.path.join(tmp, 'x.json'), now='2026-12-02T03:00:00Z', source=src)
        refused = False
    except SystemExit:
        refused = True
    check(refused, 'ground0 copy: an entry outside the manifest\'s public list stops the script')
    for what, change in (('a tier this site does not know', {'novelty_tier': 'N3'}), ('a kind of check this site does not know', {'oracle_type': 'peer-review'}),
                         ('a theorem count of zero', {'theorem_count': 0}), ('a pending entry with no pull request', {'merge_status': 'pull-request-head-pending-merge'})):
        new = copy.deepcopy(manifest)
        new['entries'][0].update(change)
        json.dump(new, open(src, 'w'))
        try:
            g0.main(out=os.path.join(tmp, 'x.json'), now='2026-12-02T03:00:00Z', source=src)
            refused = False
        except SystemExit:
            refused = True
        check(refused, f'ground0 copy: {what} stops the script, so the deploy keeps the committed copy')
    kept = copy.deepcopy(manifest)
    kept['entries'][0]['pull_request_url'] = 'https://github.com/Foundation-0/alpha/pull/9'   # merged, with its old link kept
    json.dump(kept, open(src, 'w'))
    g0.main(out=os.path.join(tmp, 'kept.json'), now='2026-12-02T03:00:00Z', source=src)
    check(all(e['pull_url'] is None for e in json.load(open(os.path.join(tmp, 'kept.json')))['entries'] if e['merged']),
          'ground0 copy: a merged entry carries no pull request link, even if the manifest kept one')
    realg = json.load(open(os.path.join(ROOT, 'docs', 'data', 'ground0.json'), encoding='utf-8'))
    check(gate(g, 'ground0.json', 'check_ground0') == [], 'gate accepts the test copy')
    check(gate(realg, 'ground0.json', 'check_ground0') == [], 'gate accepts the committed docs/data/ground0.json')
    gprobes = {
        'a commit link that is not that commit': lambda x: x['entries'][0].update(commit_url='https://github.com/Sister-Org/beta/commit/' + 'f' * 40),
        'a link off GitHub': lambda x: x['entries'][0].update(commit_url='https://example.com/commit/' + sha),
        'a short commit': lambda x: x['entries'][0].update(commit='0123456', commit_url='https://github.com/Sister-Org/beta/commit/0123456'),
        'a tier the catalogue does not use': lambda x: x['entries'][0].update(tier='N3'),
        'a kind of check the catalogue does not use': lambda x: x['entries'][0].update(oracle='peer-reviewed'),
        'an entry in an unlisted topic': lambda x: x['entries'][0].update(topic='99-other'),
        'a merged entry that names a pull request': lambda x: x['entries'][1].update(pull_url='https://github.com/Foundation-0/alpha/pull/1'),
        'a pending entry with no pull request': lambda x: x['entries'][0].update(pull_url=None),
        'totals that do not match the entries': lambda x: x['totals'].update(entries=78),
        'a slug used twice': lambda x: x['entries'].append(dict(x['entries'][0])),
        'an extra field': lambda x: x['entries'][0].update(rating='verified'),
        'entries out of order': lambda x: x['entries'].reverse(),
    }
    for what, f in gprobes.items():
        bad = copy.deepcopy(g)
        f(bad)
        check(gate(bad, 'ground0.json', 'check_ground0') != [], f'gate refuses {what}')

    print(f'\n{len(fails)} failure(s)' if fails else '\norg tests: all pass')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
