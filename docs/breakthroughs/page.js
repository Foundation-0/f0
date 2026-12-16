/* Foundation0 · Breakthroughs page.
   Renders the index from data/breakthroughs.json (a copy of the tracker issue Foundation-0/f0#82): the counts in the
   hero, the overview bars by domain and organisation, every entry as a card, a sortable table, and one entry at a time
   in a dialog. Search, the filters, the view and the sort live in the address (?q=&domain=&org=&status=&check=&view=
   &sort=), and an open entry in the hash (#b-<id>), so any view can be shared as a link.
   Every string from the data goes through F0.esc before it reaches innerHTML; links are used only when they point at
   the entry's own repository on GitHub. The marked parts of the HTML (<!--prerender:NAME-->) carry a copy baked by
   scripts/prerender.mjs from this same code, so the page reads without JavaScript; the filters, the table and the
   dialog need JavaScript and are never baked. */
(function () {
  'use strict';
  var F0 = window.F0;
  var esc = F0.esc;
  var TRACKER = 'https://github.com/Foundation-0/f0/issues/82';
  var DOMAINS = [
    { v: 'Mathematics', s: 'mathematics' },
    { v: 'Physics & Geometry', s: 'physics-geometry' },
    { v: 'Efficient Computing', s: 'efficient-computing' },
    { v: 'Systems & Control', s: 'systems-control' },
    { v: 'Materials & Physical', s: 'materials-physical' },
    { v: 'Historical Science & Method', s: 'historical-science-method' }
  ];
  var ORGS = [
    { v: 'Foundation-0', s: 'foundation-0' },
    { v: 'Moissanite-Labs', s: 'moissanite-labs' },
    { v: 'aska-physical', s: 'aska-physical' }
  ];
  var STATUSES = [
    { v: 'Merged', s: 'merged' },
    { v: 'Open PR', s: 'open-pr' },
    { v: 'Not on main', s: 'not-on-main' },
    { v: 'Published', s: 'published' }
  ];
  var CHECKS = [
    { v: 'Has Lean 4', s: 'lean' },
    { v: 'Has exact C11 oracle', s: 'c11' }
  ];
  var FACETS = [
    { key: 'domain', label: 'Domain', opts: DOMAINS },
    { key: 'org', label: 'Organisation', opts: ORGS },
    { key: 'status', label: 'Status', opts: STATUSES },
    { key: 'check', label: 'Checks', opts: CHECKS }
  ];
  var SORTS = [
    ['date-desc', 'Newest first'], ['date-asc', 'Oldest first'],
    ['lean-desc', 'Most Lean theorems'], ['lean-asc', 'Fewest Lean theorems'],
    ['title-asc', 'Title, A to Z'], ['title-desc', 'Title, Z to A'],
    ['domain-asc', 'Domain, tracker order'], ['domain-desc', 'Domain, reversed'],
    ['org-asc', 'Organisation, A to Z'], ['org-desc', 'Organisation, Z to A'],
    ['repo-asc', 'Repository, A to Z'], ['repo-desc', 'Repository, Z to A'],
    ['status-asc', 'Status, merged first'], ['status-desc', 'Status, open first']
  ];
  var DEFAULT_SORT = 'date-desc';
  var OWNER = '(?:Foundation-0|Moissanite-Labs|aska-physical)';
  var REPO_RE = new RegExp('^' + OWNER + '/[A-Za-z0-9._-]+$');
  var URL_RE = new RegExp('^https://github\\.com/' + OWNER + '/[A-Za-z0-9._-]+(?:/pull/[0-9]+)?$');
  var ID_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;

  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return [].slice.call((r || document).querySelectorAll(s)); }
  function num(x) { x = Math.floor(Number(x)); return x > 0 ? x : 0; }
  function str(x) { return typeof x === 'string' ? x : ''; }
  function fmt(n) { return Number(n).toLocaleString('en-US'); }
  function plural(n, one, many) { return fmt(n) + ' ' + (n === 1 ? one : (many || one + 's')); }
  function pct(n, of) { return of ? Math.round(1000 * n / of) / 10 : 0; }
  function setText(sel, t) { var el = $(sel); if (el) el.textContent = t; }

  /* ---------- the data, made safe to use ---------- */
  function norm(raw, i) {
    var v = raw.verification || {};
    var repo = REPO_RE.test(raw.repo) ? raw.repo : '';
    var url = str(raw.pr_or_url);
    if (!URL_RE.test(url) || !repo || url.indexOf('https://github.com/' + repo) !== 0) url = repo ? 'https://github.com/' + repo : TRACKER;
    var m = /\/pull\/([0-9]+)$/.exec(url);
    var lean = num(v.lean_theorems);
    var oracle = str(v.oracle_type);
    var c11 = str(v.c11_throughput);
    var it = {
      i: i,
      id: ID_RE.test(raw.id) ? raw.id : 'entry-' + i,
      date: /^\d{4}-\d\d-\d\d$/.test(raw.date) ? raw.date : '',
      title: str(raw.title), org: str(raw.org), repo: repo, url: url,
      repoUrl: repo ? 'https://github.com/' + repo : TRACKER,
      label: repo ? repo + (m ? '#' + m[1] : '') : 'tracker',
      pr: !!m,
      status: str(raw.status), domain: str(raw.domain),
      summary: str(raw.summary), inv: str(raw.key_invariant), why: str(raw.why_it_matters),
      lean: lean, init: v.lean_pure_init === true && lean > 0,
      c11: c11, mut: /^\d+\/\d+$/.test(str(v.mutants_killed)) ? v.mutants_killed : '',
      oracle: oracle,
      tags: (Array.isArray(raw.tags) ? raw.tags : []).filter(function (t) { return typeof t === 'string'; })
    };
    it.hasLean = lean > 0;
    it.hasC11 = !!c11 || /\bC11\b/.test(oracle);
    it.slug = {
      domain: slugOf(DOMAINS, it.domain), org: slugOf(ORGS, it.org), status: slugOf(STATUSES, it.status)
    };
    it.hay = [it.title, it.repo, it.label, it.org, it.domain, it.summary, it.inv, it.why, it.oracle, it.c11, it.status, it.id,
      it.tags.join(' '), it.tags.join(' ').replace(/-/g, ' ')].join(' \u0001 ').toLowerCase();
    return it;
  }
  function slugOf(list, v) { for (var k = 0; k < list.length; k++) if (list[k].v === v) return list[k].s; return ''; }
  function nameOf(list, s) { for (var k = 0; k < list.length; k++) if (list[k].s === s) return list[k].v; return ''; }

  /* ---------- small pieces of markup ---------- */
  function statusHTML(it) {
    if (it.status === 'Open PR') return '<span class="badge sealed bt-st" title="A proposal: the pull request is open and waiting for review">Open PR &middot; waiting for review</span>';
    if (it.status === 'Merged') return '<span class="badge n bt-st" title="A maintainer accepted the pull request into the repository&rsquo;s main branch; this is not an evidence label">Merged</span>';
    if (it.status === 'Not on main') return '<span class="badge sealed bt-st" title="The pull request merged into another pull request&rsquo;s branch, and that work has not reached the repository&rsquo;s main branch">Not on main &middot; merged into a side branch</span>';
    return '<span class="badge n bt-st">' + esc(it.status || 'Unknown') + '</span>';
  }
  function pillsHTML(it) {
    var p = [];
    if (it.hasLean) p.push('<li class="bt-pill l"><b>' + fmt(it.lean) + '</b> Lean 4 ' + (it.lean === 1 ? 'theorem' : 'theorems') + (it.init ? ' &middot; <code>Init</code> only' : '') + '</li>');
    if (it.c11) p.push('<li class="bt-pill"><b>C11</b> ' + esc(it.c11) + '</li>');
    if (it.mut) p.push('<li class="bt-pill"><b>' + esc(it.mut) + '</b> mutants killed</li>');
    if (!it.hasLean && !it.c11) p.push('<li class="bt-pill"><b>Oracle</b> ' + esc(it.oracle) + '</li>');
    return '<ul class="bt-pills" aria-label="Checks">' + p.join('') + '</ul>';
  }
  function checksKV(it) {
    return '<dl class="kv bt-kv">' +
      '<dt>Lean 4</dt><dd>' + (it.hasLean ? plural(it.lean, 'theorem') + (it.init ? ', importing only <code>Init</code> (Lean&rsquo;s core library)' : '') : 'none in this entry') + '</dd>' +
      '<dt>C11 replay</dt><dd>' + (it.c11 ? esc(it.c11) : (it.hasC11 ? 'yes; throughput not stated' : 'none in this entry')) + '</dd>' +
      '<dt>Mutation audit</dt><dd>' + (it.mut ? esc(it.mut) + ' mutants killed' : 'not stated') + '</dd>' +
      '<dt>Oracle</dt><dd>' + esc(it.oracle) + '</dd>' +
      '</dl>';
  }
  function tagsHTML(it) {
    if (!it.tags.length) return '';
    return '<ul class="bt-tags" aria-label="Tags">' + it.tags.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>';
  }
  function cardHTML(it) {
    return '<li class="bt-card" id="b-' + esc(it.id) + '" data-id="' + esc(it.id) + '">' +
      '<p class="kick"><span>' + esc(it.domain) + '</span><span>' + esc(it.org) + '</span></p>' +
      '<h3 class="bt-title"><a href="#b-' + esc(it.id) + '" data-open="' + esc(it.id) + '">' + esc(it.title) + '</a></h3>' +
      '<p class="bt-meta"><time datetime="' + esc(it.date) + '">' + esc(F0.fmtDate(it.date)) + '</time><a href="' + esc(it.url) + '">' + esc(it.label) + '</a>' + statusHTML(it) + '</p>' +
      '<p class="bt-sum">' + esc(it.summary) + '</p>' +
      '<div class="bt-inv"><p class="bt-inv-k">Key invariant</p><p class="bt-inv-v">' + esc(it.inv) + '</p></div>' +
      pillsHTML(it) +
      '<details class="bt-more"><summary>Why it matters, and the checks</summary>' +
        '<p class="bt-why">' + esc(it.why) + '</p>' + checksKV(it) + tagsHTML(it) + '</details>' +
      '<p class="bt-links"><a href="' + esc(it.url) + '">' + (it.pr ? 'Pull request' : 'On GitHub') + '</a><a href="' + esc(it.repoUrl) + '">Repository</a>' +
        '<button type="button" class="linkbtn bt-js" data-open="' + esc(it.id) + '">Open the full entry</button></p>' +
      '</li>';
  }

  /* ---------- state: filters, view and sort, mirrored in the address ---------- */
  var state = { q: '', domain: '', org: '', status: '', check: '', view: 'cards', sort: DEFAULT_SORT };
  function readURL() {
    var p;
    try { p = new URLSearchParams(location.search); } catch (e) { return; }
    state.q = (p.get('q') || '').slice(0, 200);
    FACETS.forEach(function (f) { var v = p.get(f.key) || ''; state[f.key] = nameOf(f.opts, v) ? v : ''; });
    state.view = p.get('view') === 'table' ? 'table' : 'cards';
    var s = p.get('sort') || DEFAULT_SORT;
    state.sort = SORTS.some(function (x) { return x[0] === s; }) ? s : DEFAULT_SORT;
  }
  function writeURL() {
    if (F0.prerendering) return;
    var p;
    try { p = new URLSearchParams(location.search); } catch (e) { return; }
    ['q', 'domain', 'org', 'status', 'check', 'view', 'sort'].forEach(function (k) { p.delete(k); });
    if (state.q.trim()) p.set('q', state.q.trim());
    FACETS.forEach(function (f) { if (state[f.key]) p.set(f.key, state[f.key]); });
    if (state.view !== 'cards') p.set('view', state.view);
    if (state.sort !== DEFAULT_SORT) p.set('sort', state.sort);
    var qs = p.toString();
    try { history.replaceState(history.state, '', location.pathname + (qs ? '?' + qs : '') + location.hash); } catch (e) { /* file:// */ }
  }

  function terms() { return state.q.toLowerCase().split(/\s+/).filter(Boolean); }
  function matches(it, skip) {
    if (skip !== 'domain' && state.domain && it.slug.domain !== state.domain) return false;
    if (skip !== 'org' && state.org && it.slug.org !== state.org) return false;
    if (skip !== 'status' && state.status && it.slug.status !== state.status) return false;
    if (skip !== 'check' && state.check === 'lean' && !it.hasLean) return false;
    if (skip !== 'check' && state.check === 'c11' && !it.hasC11) return false;
    var t = terms();
    for (var k = 0; k < t.length; k++) if (it.hay.indexOf(t[k]) < 0) return false;
    return true;
  }
  function facetValue(it, key, s) {
    if (key === 'check') return s === 'lean' ? it.hasLean : it.hasC11;
    return it.slug[key] === s;
  }

  var RANK = { domain: DOMAINS.map(function (d) { return d.v; }), status: ['Merged', 'Published', 'Not on main', 'Open PR'] };
  function sorter(spec) {
    var k = spec.split('-')[0], dir = /-desc$/.test(spec) ? -1 : 1;
    var lc = function (s) { return String(s).toLowerCase(); };
    var val = {
      date: function (it) { return it.date; },
      lean: function (it) { return it.lean; },
      title: function (it) { return lc(it.title); },
      org: function (it) { return lc(it.org); },
      repo: function (it) { return lc(it.label); },
      domain: function (it) { var r = RANK.domain.indexOf(it.domain); return r < 0 ? 99 : r; },
      status: function (it) { var r = RANK.status.indexOf(it.status); return r < 0 ? 99 : r; }
    }[k] || function (it) { return it.date; };
    return function (a, b) {
      var x = val(a), y = val(b);
      if (x < y) return -dir;
      if (x > y) return dir;
      if (a.date !== b.date) return a.date < b.date ? 1 : -1;   /* ties: newest first, then the tracker's order */
      return a.i - b.i;
    };
  }

  /* ---------- rendering ---------- */
  var ITEMS = [], BYID = {}, META = {};
  var lastShown = [];

  function totals(list) {
    var t = { n: list.length, lean: 0, repos: {}, orgs: {}, domains: {}, merged: 0, open: 0, published: 0, offMain: 0 };
    list.forEach(function (it) {
      t.lean += it.lean; t.repos[it.repo] = 1; t.orgs[it.org] = 1; t.domains[it.domain] = 1;
      if (it.status === 'Merged') t.merged++; else if (it.status === 'Open PR') t.open++; else if (it.status === 'Published') t.published++; else if (it.status === 'Not on main') t.offMain++;
    });
    t.nRepos = Object.keys(t.repos).length; t.nOrgs = Object.keys(t.orgs).length; t.nDomains = Object.keys(t.domains).length;
    return t;
  }

  function renderStats(t) {
    setText('[data-stat="total"]', fmt(t.n));
    setText('[data-stat="lean"]', fmt(t.lean));
    setText('[data-stat="repos"]', fmt(t.nRepos));
    setText('[data-stat="orgs"]', fmt(t.nOrgs));
    setText('[data-stat="domains"]', fmt(t.nDomains));
    setText('[data-stat="split"]', fmt(t.merged) + ' / ' + fmt(t.open) + (t.published ? ' / ' + fmt(t.published) : ''));
    setText('[data-split-merged]', fmt(t.merged) + ' merged');
    setText('[data-split-open]', plural(t.open, 'open pull request') + (t.offMain ? ' · ' + fmt(t.offMain) + ' not on main' : ''));
    var day = str(META.updated_utc).slice(0, 10);
    setText('[data-updated]', F0.fmtDate(day));
    setText('[data-stamp]', 'Breakthroughs updated ' + day + ' · ' + plural(t.n, 'entry', 'entries'));
  }

  function barsHTML(key, opts, t) {
    var rows = opts.map(function (o) {
      var list = ITEMS.filter(function (it) { return it.slug[key] === o.s; });
      return { o: o, n: list.length, lean: list.reduce(function (a, it) { return a + it.lean; }, 0) };
    }).filter(function (r) { return r.n > 0; });
    var maxN = Math.max.apply(null, rows.map(function (r) { return r.n; }).concat(1));
    var maxL = Math.max.apply(null, rows.map(function (r) { return r.lean; }).concat(1));
    return rows.map(function (r) {
      var sh = pct(r.lean, t.lean);
      return '<li><a class="bt-brow" href="?' + key + '=' + esc(r.o.s) + '#index" data-f="' + key + '" data-v="' + esc(r.o.s) + '">' +
        '<span class="nm">' + esc(r.o.v) + '</span>' +
        '<span class="bt-track" aria-hidden="true"><span class="bt-b n" style="--w:' + pct(r.n, maxN) + '%"></span><span class="bt-b l" style="--w:' + pct(r.lean, maxL) + '%"></span></span>' +
        '<span class="nums"><span>' + plural(r.n, 'entry', 'entries') + '</span><span>' + plural(r.lean, 'theorem') + (r.lean ? ' &middot; ' + sh + '%' : '') + '</span></span>' +
        '</a></li>';
    }).join('');
  }

  function insightText(t) {
    var by = DOMAINS.map(function (d) {
      var list = ITEMS.filter(function (it) { return it.domain === d.v; });
      return { d: d.v, n: list.length, lean: list.reduce(function (a, it) { return a + it.lean; }, 0) };
    }).filter(function (r) { return r.n; });
    if (!by.length || !t.lean) return 'Every entry, by domain and by organisation.';
    var ns = by.map(function (r) { return r.n; });
    var top = by.slice().sort(function (a, b) { return b.lean - a.lean; })[0];
    var big = ITEMS.slice().sort(function (a, b) { return b.lean - a.lean || a.i - b.i; })[0];
    var s = 'The ' + plural(t.n, 'entry', 'entries') + ' spread across ' + by.length + ' domains, from ' + Math.min.apply(null, ns) + ' to ' + Math.max.apply(null, ns) + ' each. ' +
      'The Lean theorems are concentrated: ' + top.d + ' holds ' + fmt(top.lean) + ' of the ' + fmt(t.lean) + ' (' + Math.round(100 * top.lean / t.lean) + '%)';
    if (big && big.lean && big.domain === top.d) s += ', ' + fmt(big.lean) + ' of them from a single entry, ' + big.label + '.';
    else if (big && big.lean) s += '; the largest single entry, ' + big.label + ', carries ' + fmt(big.lean) + '.';
    else s += '.';
    return s;
  }

  function facetsHTML() {
    return FACETS.map(function (f) {
      var id = 'bt-f-' + f.key;
      return '<div class="bt-facet"><span class="ctrl-label" id="' + id + '-l">' + esc(f.label) + ' //</span>' +
        '<div class="seg bt-seg" role="group" aria-labelledby="' + id + '-l">' +
        '<button type="button" data-f="' + f.key + '" data-v="" aria-pressed="true">All <span class="n"></span></button>' +
        f.opts.map(function (o) {
          return '<button type="button" data-f="' + f.key + '" data-v="' + esc(o.s) + '" aria-pressed="false">' + esc(o.v) + ' <span class="n"></span></button>';
        }).join('') + '</div></div>';
    }).join('');
  }

  function tableHTML(list) {
    var cur = state.sort.split('-')[0], dir = /-desc$/.test(state.sort) ? 'descending' : 'ascending';
    var col = function (k, label, cls) {
      var sort = cur === k ? ' aria-sort="' + dir + '"' : '';
      return '<th scope="col"' + (cls ? ' class="' + cls + '"' : '') + sort + '><button type="button" class="bt-th" data-sort="' + k + '">' + label +
        '<span class="bt-arr" aria-hidden="true">' + (cur === k ? (dir === 'descending' ? '&darr;' : '&uarr;') : '&harr;') + '</span></button></th>';
    };
    return '<table class="tbl bt-tbl"><caption class="sr-only">Breakthroughs, ' + plural(list.length, 'entry', 'entries') + '; choose a column heading to sort</caption><thead><tr>' +
      col('date', 'Date') + col('title', 'Result') + col('domain', 'Domain') + col('org', 'Organisation') + col('repo', 'Pull request') + col('lean', 'Lean', 'n') + col('status', 'Status') +
      '</tr></thead><tbody>' + list.map(function (it) {
        return '<tr data-id="' + esc(it.id) + '"><td class="c-date"><time datetime="' + esc(it.date) + '">' + esc(F0.fmtDate(it.date)) + '</time></td>' +
          '<td class="c-title"><a href="#b-' + esc(it.id) + '" data-open="' + esc(it.id) + '">' + esc(it.title) + '</a><span class="t-inv">' + esc(it.inv) + '</span></td>' +
          '<td class="c-dom">' + esc(it.domain) + '</td><td>' + esc(it.org) + '</td>' +
          '<td class="c-repo"><a href="' + esc(it.url) + '">' + esc(it.label) + '</a></td>' +
          '<td class="n">' + (it.hasLean ? fmt(it.lean) : '&ndash;') + '</td>' +
          '<td>' + (it.status === 'Open PR' ? 'Open PR' : esc(it.status)) + '</td></tr>';
      }).join('') + '</tbody></table>';
  }

  function update(opts) {
    opts = opts || {};
    var shown = ITEMS.filter(function (it) { return matches(it); }).sort(sorter(state.sort));
    lastShown = shown;
    /* cards: hide what does not match, and put the rest in sort order */
    var ol = $('#bt-cards'), byId = {};
    $$('.bt-card', ol).forEach(function (li) { byId[li.getAttribute('data-id')] = li; });
    var on = {};
    shown.forEach(function (it) { on[it.id] = 1; if (byId[it.id]) ol.appendChild(byId[it.id]); });
    ITEMS.forEach(function (it) { if (byId[it.id]) byId[it.id].hidden = !on[it.id]; });
    /* view */
    var table = $('#bt-table');
    ol.hidden = state.view !== 'cards' || !shown.length;
    table.hidden = state.view !== 'table' || !shown.length;
    if (state.view === 'table') table.innerHTML = tableHTML(shown);
    $('#bt-empty').hidden = !!shown.length;
    $$('[data-view]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-view') === state.view)); });
    $('#bt-sort').value = state.sort;
    /* facet buttons: pressed state and the count each choice would give with the other filters as they are */
    FACETS.forEach(function (f) {
      var pool = ITEMS.filter(function (it) { return matches(it, f.key); });
      $$('#bt-facets button[data-f="' + f.key + '"]').forEach(function (b) {
        var v = b.getAttribute('data-v');
        var n = v ? pool.filter(function (it) { return facetValue(it, f.key, v); }).length : pool.length;
        b.setAttribute('aria-pressed', String(state[f.key] === v));
        b.querySelector('.n').textContent = n;
        b.classList.toggle('zero', !n);
      });
    });
    $$('.bt-brow').forEach(function (a) {
      var cur = state[a.getAttribute('data-f')] === a.getAttribute('data-v');
      if (cur) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
    });
    /* status line */
    var parts = [];
    FACETS.forEach(function (f) { if (state[f.key]) parts.push(nameOf(f.opts, state[f.key])); });
    if (state.q.trim()) parts.push('“' + state.q.trim() + '”');
    var filtered = parts.length > 0;
    $('#bt-status').textContent = !filtered ? 'Showing all ' + plural(ITEMS.length, 'entry', 'entries') + '.'
      : 'Showing ' + fmt(shown.length) + ' of ' + plural(ITEMS.length, 'entry', 'entries') + ': ' + parts.join(' · ') + '.';
    $('#bt-reset').hidden = !filtered;
    $('#bt-clear').hidden = !state.q;
    if (!opts.keepURL) writeURL();
  }

  /* ---------- the entry dialog ---------- */
  var dlg, opener = null, openId = null;
  function dialogBody(it) {
    return '<h2 class="bt-dlg-t" id="bt-dlg-t">' + esc(it.title) + '</h2>' +
      '<p class="bt-meta"><time datetime="' + esc(it.date) + '">' + esc(F0.fmtDate(it.date)) + '</time><a href="' + esc(it.url) + '">' + esc(it.label) + '</a>' + statusHTML(it) + '</p>' +
      '<p class="bt-dlg-sum">' + esc(it.summary) + '</p>' +
      '<div class="bt-inv"><p class="bt-inv-k">Key invariant</p><p class="bt-inv-v">' + esc(it.inv) + '</p></div>' +
      '<h3 class="bt-dlg-h">Why it matters</h3><p class="bt-why">' + esc(it.why) + '</p>' +
      '<h3 class="bt-dlg-h">The checks</h3>' + pillsHTML(it) + checksKV(it) +
      (it.tags.length ? '<h3 class="bt-dlg-h">Tags</h3>' + tagsHTML(it) : '') +
      '<ul class="src-list bt-dlg-links">' +
        '<li><a href="' + esc(it.url) + '">' + (it.pr ? 'Pull request ' : '') + esc(it.label) + ' <span aria-hidden="true">&rarr;</span></a></li>' +
        '<li><a href="' + esc(it.repoUrl) + '">Repository ' + esc(it.repo) + ' <span aria-hidden="true">&rarr;</span></a></li>' +
        '<li><a href="' + TRACKER + '">Tracker f0#82 <span aria-hidden="true">&rarr;</span></a></li>' +
      '</ul>';
  }
  function setHash(id) {
    if (F0.prerendering) return;
    try { history.replaceState(history.state, '', location.pathname + location.search + (id ? '#b-' + id : '')); } catch (e) { /* file:// */ }
  }
  function openEntry(id, from) {
    var it = BYID[id];
    if (!it) return;
    if (!dlg || typeof dlg.showModal !== 'function') {   /* no <dialog>: go to the card and open its details */
      var li = document.getElementById('b-' + id);
      if (li) { var d = $('details', li); if (d) d.open = true; li.scrollIntoView(); }
      return;
    }
    openId = id;
    if (from) opener = from;
    $('#bt-dlg-k').textContent = it.domain + ' · ' + it.org;
    $('#bt-dlg-body').innerHTML = dialogBody(it);
    $('#bt-dlg-body').scrollTop = 0;
    var list = lastShown.some(function (x) { return x.id === id; }) ? lastShown : ITEMS.slice().sort(sorter(state.sort));
    var k = list.indexOf(it);
    $('#bt-dlg-pos').textContent = (k + 1) + ' of ' + list.length;
    $('#bt-dlg-prev').disabled = k <= 0;
    $('#bt-dlg-next').disabled = k >= list.length - 1;
    $('#bt-dlg-prev').setAttribute('data-to', k > 0 ? list[k - 1].id : '');
    $('#bt-dlg-next').setAttribute('data-to', k < list.length - 1 ? list[k + 1].id : '');
    if (!dlg.open) dlg.showModal();
    setHash(id);
  }
  function step(dir) {
    var b = $(dir < 0 ? '#bt-dlg-prev' : '#bt-dlg-next');
    var to = b.getAttribute('data-to');
    if (to) { openEntry(to); (b.disabled ? $(dir < 0 ? '#bt-dlg-next' : '#bt-dlg-prev') : b).focus(); }
  }
  function wireDialog() {
    dlg = $('#bt-dlg');
    if (!dlg || typeof dlg.showModal !== 'function') return;
    $('#bt-dlg-close').addEventListener('click', function () { dlg.close(); });
    $('#bt-dlg-prev').addEventListener('click', function () { step(-1); });
    $('#bt-dlg-next').addEventListener('click', function () { step(1); });
    dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });   /* the backdrop */
    dlg.addEventListener('keydown', function (e) {
      if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
      if (e.key === 'ArrowLeft') { e.preventDefault(); step(-1); }
      if (e.key === 'ArrowRight') { e.preventDefault(); step(1); }
    });
    dlg.addEventListener('close', function () {
      openId = null;
      setHash('');
      var back = opener;
      opener = null;
      if (back && document.contains(back) && back.offsetParent !== null) back.focus();
    });
  }
  function hashId() {
    var m = /^#b-([a-z0-9]+(?:-[a-z0-9]+)*)$/.exec(location.hash || '');
    return m && BYID[m[1]] ? m[1] : null;
  }

  /* ---------- controls ---------- */
  function wire() {
    var q = $('#bt-q');
    q.value = state.q;
    $('#bt-bar').addEventListener('submit', function (e) { e.preventDefault(); });
    q.addEventListener('input', function () { state.q = q.value.slice(0, 200); update(); });
    q.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && q.value) { e.preventDefault(); q.value = ''; state.q = ''; update(); }
    });
    $('#bt-clear').addEventListener('click', function () { q.value = ''; state.q = ''; update(); q.focus(); });
    $('#bt-facets').addEventListener('click', function (e) {
      var b = e.target.closest('button[data-f]');
      if (!b) return;
      state[b.getAttribute('data-f')] = b.getAttribute('data-v');
      update();
    });
    $$('[data-view]').forEach(function (b) {
      b.addEventListener('click', function () { state.view = b.getAttribute('data-view'); update(); });
    });
    $('#bt-sort').addEventListener('change', function (e) { state.sort = e.target.value; update(); });
    $('#bt-table').addEventListener('click', function (e) {
      var b = e.target.closest('button[data-sort]');
      if (!b) return;
      var k = b.getAttribute('data-sort'), cur = state.sort.split('-')[0];
      var first = (k === 'date' || k === 'lean') ? 'desc' : 'asc';
      state.sort = k + '-' + (cur === k ? (/-desc$/.test(state.sort) ? 'asc' : 'desc') : first);
      update();
      var nb = $('#bt-table button[data-sort="' + k + '"]');
      if (nb) nb.focus();
    });
    function reset() {
      FACETS.forEach(function (f) { state[f.key] = ''; });
      state.q = ''; q.value = '';
      update();
    }
    $('#bt-reset').addEventListener('click', reset);
    $$('[data-reset]').forEach(function (b) { b.addEventListener('click', reset); });
    /* the overview rows: filter the index and go to it (a second choice of the same row clears it) */
    $$('.bt-bars').forEach(function (ul) {
      ul.addEventListener('click', function (e) {
        var a = e.target.closest('a[data-f]');
        if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.button > 0) return;
        e.preventDefault();
        var f = a.getAttribute('data-f'), v = a.getAttribute('data-v');
        state[f] = state[f] === v ? '' : v;
        update();
        var target = $('#index');
        if (target) target.scrollIntoView({ behavior: F0.motion() ? 'smooth' : 'auto', block: 'start' });
      });
    });
    /* open an entry from a card or a table row */
    document.addEventListener('click', function (e) {
      var a = e.target.closest('[data-open]');
      if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.button > 0) return;
      if (!dlg || typeof dlg.showModal !== 'function') return;   /* the link to #b-<id> still works */
      e.preventDefault();
      openEntry(a.getAttribute('data-open'), a);
    });
    /* "/" goes to the search box from anywhere on the page */
    document.addEventListener('keydown', function (e) {
      if (e.key !== '/' || e.ctrlKey || e.metaKey || e.altKey || (dlg && dlg.open)) return;
      var t = e.target;
      if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
      e.preventDefault();
      q.focus();
      q.select();
    });
    window.addEventListener('hashchange', function () {
      var id = hashId();
      if (id && id !== openId) openEntry(id);
    });
  }

  function render(d) {
    META = d && d.meta || {};
    var raw = d && Array.isArray(d.items) ? d.items : [];
    ITEMS = raw.filter(function (x) { return x && typeof x === 'object'; }).map(norm);
    BYID = {};
    ITEMS.forEach(function (it) { BYID[it.id] = it; });
    var t = totals(ITEMS);
    renderStats(t);
    $('#dist-insight').textContent = insightText(t);
    $('#dist-domain').innerHTML = barsHTML('domain', DOMAINS, t);
    $('#dist-org').innerHTML = barsHTML('org', ORGS, t);
    /* the baked copy is in the default order, newest first */
    $('#bt-cards').innerHTML = ITEMS.slice().sort(sorter(DEFAULT_SORT)).map(cardHTML).join('');
    if (F0.prerendering) return;   /* the controls are never baked */
    readURL();
    var sel = $('#bt-sort');
    sel.innerHTML = SORTS.map(function (s) { return '<option value="' + s[0] + '">' + esc(s[1]) + '</option>'; }).join('');
    $('#bt-facets').innerHTML = facetsHTML();
    wireDialog();
    wire();
    update({ keepURL: true });
    var id = hashId();
    if (id) openEntry(id);
  }

  F0.json(F0.root + 'data/breakthroughs.json').then(render).catch(function (e) {
    var s = $('#bt-status');
    if (s) s.textContent = 'The index could not be loaded (' + e.message + '). The tracker issue, f0#82, lists every entry.';
    if (window.console) console.error(e);
  });
})();
