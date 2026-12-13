#!/usr/bin/env python3
"""Site gate corruption tests: each corrupted copy of the tree must make
scripts/check_site.py exit nonzero; the uncorrupted copy must pass.
The -O case proves the gate still fails closed when Python drops
assert statements, because the gate raises errors instead.

Corruptions (applied to a temp copy of the whole tree):
  1 bad evidence tier   (ledger entry carries an unknown evidence word)
  2 dead internal link  (home page links to a file that does not exist)
  3 third-party script  (home page loads a script from another origin)
  4 bad tier under -O   (case 1 rerun with python -O)
  5 breakthrough id twice      (two entries of data/breakthroughs.json share an id)
  6 breakthrough totals        (meta.total_lean_theorems no longer matches the items)
  7 breakthrough host path     (an entry's summary names a path on someone's machine)
  8 stale home count           (the home page's Breakthroughs count disagrees with the data)
  9 finding class              (a project's finding carries a word that is not an Aletheia claim class)
 10 finding not pinned         (a finding's evidence points at a branch, not a commit)
 11 finding elsewhere          (a finding's evidence sits in another project's repository)
 12 folder project home        (a project in a hub folder links to its archived repository instead of the folder)
 13 finding class under -O     (case 9 rerun with python -O)

Usage: python3 tests/run_site_corruptions.py   (exit 0 = gate behaves)
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def corrupt_bad_tier(root):
    path = os.path.join(root, 'docs', 'data', 'ledger.json')
    data = json.load(open(path))
    data['milestones'][0]['evidence'] = 'bogus-tier'
    with open(path, 'w') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write('\n')
    return 'ledger schema: evidence enum'


def corrupt_dead_link(root):
    path = os.path.join(root, 'docs', 'index.html')
    text = open(path).read()
    text = text.replace('</body>',
                        '<a href="no-such-page-xyz.html">x</a></body>', 1)
    with open(path, 'w') as f:
        f.write(text)
    return 'links: relative href must resolve'


def corrupt_third_party_script(root):
    path = os.path.join(root, 'docs', 'index.html')
    text = open(path).read()
    text = text.replace('</body>',
                        '<script src="https://example.com/x.js"></script></body>', 1)
    with open(path, 'w') as f:
        f.write(text)
    return 'scripts: no third-party origins'


def _breakthroughs(root, change):
    path = os.path.join(root, 'docs', 'data', 'breakthroughs.json')
    data = json.load(open(path))
    change(data)
    with open(path, 'w') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write('\n')


def corrupt_breakthrough_dup_id(root):
    def change(d):
        d['items'][1]['id'] = d['items'][0]['id']
    _breakthroughs(root, change)
    return 'breakthroughs: unique ids'


def corrupt_breakthrough_totals(root):
    def change(d):
        d['meta']['total_lean_theorems'] += 1
    _breakthroughs(root, change)
    return 'breakthroughs: totals match the items'


def corrupt_breakthrough_host_path(root):
    def change(d):
        d['items'][0]['summary'] += ' Replayed from /mnt/scratch/run.log.'
    _breakthroughs(root, change)
    return 'breakthroughs: public copy only'


def corrupt_home_breakthrough_count(root):
    path = os.path.join(root, 'docs', 'index.html')
    text = open(path).read()
    new = re.sub(r'(data-bt="total">)(\d+)', lambda m: m.group(1) + str(int(m.group(2)) + 1), text, count=1)
    if new == text:
        raise SystemExit('FAIL: docs/index.html has no data-bt="total" count to corrupt')
    with open(path, 'w') as f:
        f.write(new)
    return 'breakthroughs: home counts match the data'


def _projects(root, change):
    path = os.path.join(root, 'docs', 'data', 'projects.json')
    data = json.load(open(path))
    change(data)
    with open(path, 'w') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write('\n')


def _first_repo(d):
    for r in d['projects']:
        if r.get('kind') == 'repository':
            return r
    raise SystemExit('FAIL: docs/data/projects.json has no repository entry to corrupt')


def _finding(slug, **over):
    f = {'claim': 'A test claim.', 'class': 'exact', 'checks': 'A test check.',
         'evidence': f'https://github.com/Foundation-0/{slug}/blob/{"a" * 40}/README.md'}
    f.update(over)
    return f


def corrupt_finding_class(root):
    def change(d):
        r = _first_repo(d)
        r.setdefault('findings', []).append(_finding(r['slug'], **{'class': 'proved'}))
    _projects(root, change)
    return 'projects: finding class is an Aletheia claim class'


def corrupt_finding_unpinned(root):
    def change(d):
        r = _first_repo(d)
        r.setdefault('findings', []).append(_finding(r['slug'], evidence=f'https://github.com/Foundation-0/{r["slug"]}/blob/main/README.md'))
    _projects(root, change)
    return 'projects: finding evidence pinned to a commit'


def corrupt_finding_elsewhere(root):
    def change(d):
        r = _first_repo(d)
        r.setdefault('findings', []).append(_finding(r['slug'] + '-elsewhere'))
    _projects(root, change)
    return 'projects: finding evidence in the project\'s own repository'


def corrupt_folder_home(root):
    def change(d):
        d['projects'].append({
            'slug': 'corrupt-folder-probe', 'kind': 'folder', 'title': 'probe', 'field': d['fields'][0]['name'],
            'question': 'A test question?', 'status': 'Not started', 'hub': 'math0', 'path': 'projects/probe',
            'source': 'projects/probe/README.md at ' + 'a' * 7, 'moved_from': 'probe',
            'links': [{'label': 'Repository', 'url': 'https://github.com/Foundation-0/probe'},
                      {'label': 'Good first issues', 'url': 'https://github.com/Foundation-0/math0/issues?q=is%3Aopen+label%3A%22good+first+issue%22'}]})
    _projects(root, change)
    return 'projects: a hub-folder project links to its folder first'


CASES = [
    ('bad_evidence_tier', corrupt_bad_tier, []),
    ('dead_internal_link', corrupt_dead_link, []),
    ('third_party_script', corrupt_third_party_script, []),
    ('bad_tier_under_O', corrupt_bad_tier, ['-O']),
    ('breakthrough_dup_id', corrupt_breakthrough_dup_id, []),
    ('breakthrough_totals', corrupt_breakthrough_totals, []),
    ('breakthrough_host_path', corrupt_breakthrough_host_path, []),
    ('home_breakthrough_count', corrupt_home_breakthrough_count, []),
    ('finding_class', corrupt_finding_class, []),
    ('finding_unpinned', corrupt_finding_unpinned, []),
    ('finding_elsewhere', corrupt_finding_elsewhere, []),
    ('folder_home', corrupt_folder_home, []),
    ('finding_class_under_O', corrupt_finding_class, ['-O']),
]


def run_check(root, flags):
    return subprocess.run(
        [sys.executable, *flags, os.path.join(root, 'scripts', 'check_site.py')],
        capture_output=True, text=True)


def fresh_copy(td, name):
    root = os.path.join(td, name)
    shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns('.git'))
    return root


def main():
    ok = True
    with tempfile.TemporaryDirectory() as td:
        good = fresh_copy(td, 'good')
        p = run_check(good, [])
        if p.returncode != 0:
            print('FAIL: site gate rejects GOOD data:\n' + p.stdout + p.stderr)
            ok = False
        else:
            print('PASS: site gate accepts good data')

    for name, fn, flags in CASES:
        with tempfile.TemporaryDirectory() as td:
            root = fresh_copy(td, 'repo')
            note = fn(root)
            p = run_check(root, flags)
            if p.returncode == 0:
                print(f'FAIL: corruption {name} ({note}) NOT caught by site gate')
                ok = False
            else:
                print(f'PASS: corruption {name} blocked ({note})')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
