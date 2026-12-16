#!/usr/bin/env python3
"""Build docs/sitemap.xml for fdn0.org. Standard library only, no network.

Lists every page under docs/: each index.html becomes its directory URL
(the root index is https://fdn0.org/) and each top-level *.html becomes
its file URL. 404.html and the archived legacy-site/ are left out.
Only fdn0.org URLs belong here; the project sites on their own
subdomains are linked from https://fdn0.org/sites/ instead.

Usage: python3 scripts/build_sitemap.py   (writes docs/sitemap.xml)
"""
import os
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')
SITE = 'https://fdn0.org/'
ARCHIVE = 'legacy-site'


def page_urls():
    urls = []
    for dirpath, dirnames, filenames in os.walk(DOCS):
        rel_dir = os.path.relpath(dirpath, DOCS)
        parts = [] if rel_dir == '.' else rel_dir.split(os.sep)
        if parts and parts[0] == ARCHIVE:
            dirnames[:] = []
            continue
        for name in filenames:
            if not name.endswith('.html'):
                continue
            if name == 'index.html':
                urls.append(SITE + ('/'.join(parts) + '/' if parts else ''))
            elif not parts and name != '404.html':
                urls.append(SITE + name)
    return sorted(set(urls))


def main():
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url in page_urls():
        lines.append(f'  <url><loc>{escape(url)}</loc></url>')
    lines.append('</urlset>')
    out = os.path.join(DOCS, 'sitemap.xml')
    with open(out, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'wrote {out}: {len(lines) - 3} urls')


if __name__ == '__main__':
    main()
