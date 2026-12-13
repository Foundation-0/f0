/* Foundation0 · The Workbench (research/workbench/).
   Draws the organisation's work in progress from three data files:
     data/org.json       every public Foundation-0 repository, its branches, its open pull requests and the pull
                         requests merged in the last 30 days (scripts/org_map.py, built from GitHub)
     data/projects.json  each repository's field, question and status as its README states them (curated)
     data/ground0.json   a copy of the ground0 catalogue: results pinned to commits (scripts/ground0_index.py)
   Everything in org.json and ground0.json was written by other people and their agents. The site gate checks
   both files, and this script does not rely on that alone: strings go through F0.esc, numbers are coerced,
   and a link is used only if it points where it should.
   The HTML ships a prerendered copy of the marked parts for readers without JavaScript. The figure and the
   filters need JavaScript; the figure's numbers are in its table. */
(function () {
  'use strict';
  var F0 = window.F0, esc = F0.esc;
  var ORG = 'https://github.com/Foundation-0';
  var STAMP = /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/;
  var DAY = 86400000;

  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return [].slice.call((r || document).querySelectorAll(s)); }
  function num(x) { x = Math.floor(Number(x)); return x > 0 ? x : 0; }
  function plural(n, one, many) { return n + ' ' + (n === 1 ? one : (many || one + 's')); }
  function fmt(n) { return String(num(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  function day(ts) { return typeof ts === 'string' && /^\d{4}-\d\d-\d\d/.test(ts) ? F0.fmtDate(ts.slice(0, 10)) : ''; }
  function shortDay(ts) { return day(ts).replace(/ \d{4}$/, ''); }
  function stamp(ts) { return STAMP.test(ts) ? day(ts) + ', ' + ts.slice(11, 16) + ' UTC' : 'at an unknown time'; }
  function utc(ts) { return Date.UTC(+ts.slice(0, 4), +ts.slice(5, 7) - 1, +ts.slice(8, 10)); }
  function slugId(name) { return 'repo-' + String(name).replace(/[^A-Za-z0-9_-]/g, '-'); }
  function repoUrl(r) { return /^[A-Za-z0-9._-]+$/.test(r.name) && !/^\.+$/.test(r.name) ? ORG + '/' + r.name : ORG; }
  function pullUrl(r, p) { var u = repoUrl(r) + '/pull/' + num(p.number); return p.url === u ? u : repoUrl(r); }
  /* the element the address's #fragment names, or null (a malformed fragment names nothing) */
  function target() { try { return location.hash.length > 1 ? document.getElementById(decodeURIComponent(location.hash.slice(1))) : null; } catch (e) { return null; } }
  function gh(u) { return typeof u === 'string' && /^https:\/\/github\.com\/[A-Za-z0-9][A-Za-z0-9-]*\/[A-Za-z0-9._-]+(\/[^\s"'<>]*)?$/.test(u) ? u : null; }
  function login(a) { return typeof a === 'string' && /^[A-Za-z0-9][A-Za-z0-9-]*(\[bot\])?$/.test(a) ? a : null; }

  var ORACLE = {
    'Lean4': 'the Lean proof checker', 'exact-Q': 'exact arithmetic', 'empirical': 'measurement',
    'methodology': 'a written method', 'CUDA': 'a GPU measurement', 'C11': 'a C reference run'
  };
  var ORACLE_ORDER = ['Lean4', 'exact-Q', 'empirical', 'methodology', 'CUDA', 'C11'];
  var ROLE = { project: 'Open project', hub: 'Field hub', catalogue: 'Catalogue', tools: 'Tools', standards: 'Standards', site: 'This site',
    forum: 'Forum', early: 'Early: no question stated yet', fork: 'Fork', anthology: 'Anthology', coordination: 'Coordination',
    counts: 'Shown by counts only', game: 'Game, not research', moved: 'Archived: moved into a field hub' };
  var SHARED = 'Shared ground';
  var UNFILED = 'Not yet filed under a field';
  /* a status line as badges, the way the Research page draws an open project's: a segment that says what has
     not happened ("Not started", "Lean files not yet compiled") is a plain label and gets no evidence rung */
  function segClass(seg) { return /^(no|not)\b|\bnot yet\b/i.test(seg) ? { cls: 'n', rung: 0 } : F0.classifyStatus(seg); }
  function badges(status) {
    var groups = [];
    String(status || '').split(/\s+·\s+/).filter(Boolean).forEach(function (seg) {
      var c = segClass(seg), g = groups[groups.length - 1];
      if (g && g.cls === c.cls && g.rung === c.rung) g.text.push(seg); else groups.push({ cls: c.cls, rung: c.rung, text: [seg] });
    });
    return groups.map(function (g) {
      var t = g.text.join(' · ');
      return '<span class="badge ' + g.cls + '">' + (g.rung ? F0.ladderHTML(g.rung) : '') + esc(t.charAt(0).toUpperCase() + t.slice(1)) + '</span>';
    }).join('');
  }

  /* ---------- the model: join the three files ---------- */
  function build(O, PJ, G0) {
    var info = {};
    (PJ.projects || []).forEach(function (p) {
      if (p.kind === 'repository') info[p.slug] = { role: 'project', field: p.field, question: p.question, status: p.status, source: p.source, page: p.page };
      /* a project that moved into a folder of a field hub: its old, archived repository keeps its row and says where the work went */
      else if (p.kind === 'folder' && p.moved_from) info[p.moved_from] = { role: 'moved', field: p.field, question: p.question, status: p.status, source: p.hub + ', ' + p.source, page: p.page, hub: p.hub, path: p.path };
    });
    (PJ.shared || []).forEach(function (p) { if (!info[p.slug]) info[p.slug] = { role: p.role, field: p.field, line: p.line, source: p.source }; });
    var from = utc(O.window.from), days = num(O.window.days), toDay = days;
    var g0by = {};
    (G0.entries || []).forEach(function (e) { (g0by[e.repository] = g0by[e.repository] || []).push(e); });
    /* an archived repository with no entry of its own and no pull request in the window was moved into a field hub with its
       history; it is listed by name at the end, not drawn as an empty row */
    var archived = [];
    var repos = (O.repositories || []).filter(function (r) {
      var quiet = r.archived === true && !info[r.name] && !num(r.open_count) && !num(r.merged_count);
      if (quiet) archived.push(r);
      return !quiet;
    }).map(function (r) {
      var i = info[r.name] || { role: null, field: UNFILED };
      var di = function (ts) { return Math.floor((utc(ts) - from) / DAY); };
      var open = (r.open || []).map(function (p) { return { p: p, c: di(p.created), m: Infinity }; });
      var merged = (r.merged || []).map(function (p) { return { p: p, c: di(p.created), m: Math.min(toDay, Math.max(0, di(p.merged))) }; });
      var byDay = [];
      for (var d = 0; d <= days; d++) byDay.push([]);
      merged.forEach(function (x) { byDay[x.m].push(x.p); });
      var all = open.concat(merged).sort(function (a, b) { return a.c - b.c || a.p.number - b.p.number; });
      /* pull requests that are counted but not listed (a repository shown by counts only, or a single one
         left out) have no dates here: they join every count on the last day, so the totals match the data file */
      var xo = Math.max(0, num(r.open_count) - open.length), xm = Math.max(0, num(r.merged_count) - merged.length);
      var queueAt = function (D) { return all.filter(function (x) { return x.c <= D && x.m > D; }); };
      return { r: r, info: i, field: i.field || UNFILED, byDay: byDay, all: all, g0: g0by['Foundation-0/' + r.name] || [],
        queueAt: queueAt, unlisted: xo + xm,
        waitingAt: function (D) { return queueAt(D).length + (D >= days ? xo : 0); },
        mergedAt: function (D) { var n = 0; for (var k = 0; k <= Math.min(D, days); k++) n += byDay[k].length; return n + (D >= days ? xm : 0); } };
    });
    var names = (PJ.fields || []).map(function (f) { return f.name; });
    repos.forEach(function (x) { if (names.indexOf(x.field) < 0) names.push(x.field); });
    var hubs = {};
    (PJ.fields || []).forEach(function (f) { hubs[f.name] = f.hub; });
    var fields = names.map(function (n) {
      var rs = repos.filter(function (x) { return x.field === n; });
      rs.sort(function (a, b) { return (num(b.r.merged_count) + num(b.r.open_count)) - (num(a.r.merged_count) + num(a.r.open_count)) || (a.r.name < b.r.name ? -1 : 1); });
      return { name: n, hub: hubs[n] || null, repos: rs };
    }).filter(function (f) { return f.repos.length; });
    var maxQ = 1, maxDay = 1;
    repos.forEach(function (x) {
      for (var d = 0; d <= days; d++) { maxQ = Math.max(maxQ, x.queueAt(d).length); maxDay = Math.max(maxDay, x.byDay[d].length); }
    });
    archived.sort(function (a, b) { return a.name < b.name ? -1 : 1; });
    return { O: O, G0: G0, repos: repos, fields: fields, archived: archived, from: from, days: days, maxQ: maxQ, maxDay: maxDay };
  }
  function dateOf(M, d) { return new Date(M.from + d * DAY).toISOString().slice(0, 10); }
  function totalsAt(M, D) {
    var merged = 0, waiting = 0;
    M.repos.forEach(function (x) { merged += x.mergedAt(D); waiting += x.waitingAt(D); });
    return { merged: merged, waiting: waiting };
  }

  /* ---------- hero numbers, stamps ---------- */
  function statsHTML(M) {
    var t = M.O.totals, g = M.G0.totals || {}, src = '<span class="src"><a href="' + F0.root + 'data/org.json">data/org.json</a></span>';
    var cell = function (v, k, s) { return '<li><p class="v">' + v + '</p><p class="k">' + k + '</p>' + s + '</li>'; };
    var arch = (M.O.repositories || []).filter(function (r) { return r.archived === true; }).length, nf = plural(M.fields.filter(function (f) { return f.name !== SHARED && f.name !== UNFILED; }).length, 'field');
    return (arch ? cell(fmt(num(t.repositories) - arch), 'public repositories in use, in ' + nf + ' and shared ground, plus ' + fmt(arch) + ' archived', src)
      : cell(fmt(t.repositories), 'public repositories, in ' + nf + ' and shared ground', src)) +
      cell(fmt(t.open), 'pull requests waiting for review' + (num(t.drafts) ? ', ' + fmt(t.drafts) + ' of them drafts' : ''), src) +
      cell(fmt(t.merged), 'pull requests merged since ' + day(M.O.window.from), src) +
      cell(fmt(t.branches), 'branches besides each main branch', src) +
      (M.G0.missing ? '' : cell(fmt(g.entries), 'results pinned in the ground0 catalogue', '<span class="src"><a href="' + F0.root + 'data/ground0.json">data/ground0.json</a></span>'));
  }
  function g0StatsHTML(M) {
    var g = M.G0.totals || {}, src = '<span class="src"><a href="' + F0.root + 'data/ground0.json">data/ground0.json</a></span>';
    var cell = function (v, k) { return '<li><p class="v">' + v + '</p><p class="k">' + k + '</p>' + src + '</li>'; };
    var lean = (M.G0.entries || []).filter(function (e) { return e.oracle === 'Lean4'; }).length;
    return cell(fmt(g.entries), 'entries, each pinned to one commit' + (num(g.pending) ? '; ' + fmt(g.pending) + ' still in an open pull request' : '')) +
      cell(fmt(g.repositories), 'repositories they come from, in ' + plural(num(g.organisations), 'organisation')) +
      cell(fmt(lean), 'entries the catalogue marks as checked by the Lean proof checker') +
      cell(fmt(g.theorems), 'Lean theorems, by the catalogue&rsquo;s own count, in ' + plural((M.G0.entries || []).filter(function (e) { return num(e.theorems); }).length, 'package'));
  }
  function leftHTML(M) {
    var lo = M.O.left_out || {}, parts = ['The lists come from GitHub and cover public repositories only; private repositories are not listed.'];
    if (num(lo.counts_only)) parts.push(plural(num(lo.counts_only), 'public repository is', 'public repositories are') + ' shown by name and counts only, with none of ' + (num(lo.counts_only) === 1 ? 'its' : 'their') + ' text.');
    if (num(lo.pulls)) parts.push(plural(num(lo.pulls), 'pull request is', 'pull requests are') + ' counted but not listed.');
    if (num(lo.repositories)) parts.push(plural(num(lo.repositories), 'public repository is', 'public repositories are') + ' left out.');
    parts.push('Merged work covers ' + day(M.O.window.from) + ' to ' + day(M.O.window.to) + '. A pull request closed without merging is not shown.');
    return parts.map(esc).join(' ');
  }

  /* ---------- 01 the figure ---------- */
  function Figure(M) {
    var stage = $('#wb-stage'), range = $('#wb-day'), out = $('#wb-out'), play = $('#wb-play');
    if (!stage || !range) return;
    var D = M.days, sweep = M.days, W = 0, timer = null, rows = [];
    range.max = String(M.days); range.value = String(M.days);

    function outText() {
      var t = totalsAt(M, D);
      return day(dateOf(M, D)) + ': ' + fmt(t.merged) + ' merged since ' + shortDay(M.O.window.from) + ', ' + fmt(t.waiting) + ' waiting';
    }
    function dotR(n, cap) { return Math.min(cap, 1.5 + Math.sqrt(n) * 1.25); }

    function draw() {
      W = Math.floor(stage.clientWidth);
      if (W < 200) return;
      var compact = W < 700, padL = compact ? 12 : 16, padR = compact ? 10 : 16;
      var labelW = compact ? 0 : 188, pitch = 8, cap = Math.min(M.maxQ, 36);
      var qW = compact ? Math.min(Math.round(W * 0.3), 104) : cap * pitch + 30;
      var x0 = padL + labelW, x1 = W - padR - qW - (compact ? 10 : 18), nd = M.days + 1, dw = (x1 - x0) / nd;
      var rowH = compact ? 38 : 21, headH = 30, top = 44, y = top, s = [], d, i;
      var xq = x1 + (compact ? 10 : 18);
      var Ds = Math.floor(sweep);
      rows = [];
      /* axis */
      for (d = 0; d <= M.days; d += compact ? 14 : 7) {
        var gx = x0 + (d + .5) * dw;
        if (Math.abs(d - Ds) * dw < 46 && d !== Ds) continue;   /* the day label takes this place */
        s.push('<text class="t-axis' + (d === Ds ? ' now' : '') + '" x="' + gx.toFixed(1) + '" y="20">' + esc(shortDay(dateOf(M, d))) + '</text>');
      }
      s.push('<text class="t-head" x="' + xq + '" y="20">Waiting</text>');
      var body = [];
      M.fields.forEach(function (f) {
        var fm = 0, fw = 0;
        f.repos.forEach(function (x) { fm += x.mergedAt(Ds); fw += x.waitingAt(Ds); });
        body.push('<text class="t-field" x="' + padL + '" y="' + (y + 19) + '">' + esc(f.name) + '</text>' +
          '<text class="t-field-n" x="' + (W - padR) + '" y="' + (y + 19) + '">' + fm + ' merged &#183; ' + fw + ' waiting</text>' +
          '<line class="rule" x1="' + padL + '" x2="' + (W - padR) + '" y1="' + (y + headH - 4) + '" y2="' + (y + headH - 4) + '"/>');
        y += headH;
        f.repos.forEach(function (x) {
          var ri = M.repos.indexOf(x), cy = compact ? y + 27 : y + rowH / 2, g = [];
          rows.push({ x: x, y0: y, y1: y + rowH });
          g.push('<rect class="band" x="0" y="' + y + '" width="' + W + '" height="' + rowH + '"/>');
          g.push('<a href="#' + slugId(x.r.name) + '"><text class="t-name" x="' + padL + '" y="' + (compact ? y + 14 : cy + 4) + '">' + esc(x.r.name) + '</text></a>');
          g.push('<line class="thread" x1="' + x0 + '" x2="' + x1.toFixed(1) + '" y1="' + cy + '" y2="' + cy + '"/>');
          for (var k = 0; k <= M.days; k++) {
            var n = x.byDay[k].length;
            if (!n || k > sweep) continue;
            var grow = Math.min(1, sweep - k + .35);
            g.push('<circle class="m" data-r="' + ri + '" data-d="' + k + '" cx="' + (x0 + (k + .5) * dw).toFixed(1) + '" cy="' + cy + '" r="' + (dotR(n, Math.max(2.4, Math.min(dw, rowH) / 2 - .5)) * grow).toFixed(2) + '"/>');
          }
          var q = x.r.counts_only ? [] : x.queueAt(Ds), qn = x.waitingAt(Ds);
          if (compact || x.r.counts_only) {
            if (qn) {
              var bw = Math.max(4, (qW - 26) * qn / M.maxQ);
              g.push('<rect class="qbar" data-r="' + ri + '" data-q="all" x="' + xq + '" y="' + (cy - 3.5) + '" width="' + bw.toFixed(1) + '" height="7" rx="3.5"/>' +
                '<text class="t-q" x="' + (xq + bw + 5).toFixed(1) + '" y="' + (cy + 4) + '">' + qn + '</text>');
            }
          } else {
            var show = Math.min(q.length, cap);
            for (i = 0; i < show; i++) {
              var it = q[i], open = it.m === Infinity;
              g.push('<a href="' + esc(pullUrl(x.r, it.p)) + '" tabindex="-1"><circle class="o' + (open && it.p.draft ? ' d' : '') + '" data-r="' + ri + '" data-q="' + i + '" cx="' + (xq + 3.5 + i * pitch) + '" cy="' + cy + '" r="2.9"/></a>');
            }
            if (qn) g.push('<text class="t-q" x="' + (xq + show * pitch + 5) + '" y="' + (cy + 4) + '">' + qn + '</text>');
          }
          body.push('<g class="row" data-row="' + ri + '">' + g.join('') + '</g>');
          y += rowH;
        });
        y += 6;
      });
      var H = y + 10;
      for (d = 0; d <= M.days; d += 7) {
        var vx = (x0 + (d + .5) * dw).toFixed(1);
        s.push('<line class="grid" x1="' + vx + '" x2="' + vx + '" y1="28" y2="' + (H - 8) + '"/>');
      }
      var nx = (x0 + (Math.min(sweep, M.days) + .5) * dw).toFixed(1);
      s.push('<line class="now" x1="' + nx + '" x2="' + nx + '" y1="28" y2="' + (H - 8) + '"/>');
      if (Ds % (compact ? 14 : 7)) s.push('<text class="t-axis now" x="' + Math.min(+nx, x1 - 18) + '" y="20">' + esc(shortDay(dateOf(M, Ds))) + '</text>');
      stage.innerHTML = '<svg class="wb-svg" role="img" aria-label="' + esc('One row per repository over ' + M.days + ' days: a dot for each day pull requests were merged, and a ring for each pull request waiting for review. ' + outText() + '. The table below gives the numbers.') +
        '" width="' + W + '" height="' + H + '">' + s.join('') + body.join('') + '</svg>';
    }

    function setDay(v, quiet) {
      D = Math.max(0, Math.min(M.days, v)); sweep = D;
      range.value = String(D);
      range.setAttribute('aria-valuetext', outText());
      if (out) out.textContent = outText();
      if (!quiet) draw();
    }
    function stop() {
      if (timer) { clearInterval(timer); timer = null; }
      play.setAttribute('aria-pressed', 'false');
    }
    play.addEventListener('click', function () {
      if (timer) { stop(); return; }
      if (entrance && entrance.running) entrance.finish();
      if (D >= M.days) setDay(0);
      play.setAttribute('aria-pressed', 'true');
      var step = F0.motion() ? 1 : 5;
      timer = setInterval(function () {
        if (document.hidden) return;   /* a hidden tab waits */
        setDay(D + step);
        if (D >= M.days) stop();
      }, F0.motion() ? 170 : 520);
    });
    range.addEventListener('input', function () { if (entrance && entrance.running) entrance.finish(); stop(); setDay(+range.value); });

    /* tooltip: marks first, then the row */
    function tipFor(el, row) {
      var x = row.x, r = x.r, d, list, h;
      if (el && el.hasAttribute('data-d')) {
        d = +el.getAttribute('data-d'); list = x.byDay[d];
        h = '<p class="tip-k">' + esc(r.name) + ' &#183; ' + esc(day(dateOf(M, d))) + '</p><p class="tip-t">' + plural(list.length, 'pull request') + ' merged</p><div class="tip-rows">' +
          list.slice(0, 4).map(function (p) { return '<p class="tip-row">#' + num(p.number) + ' ' + esc(p.title) + '</p>'; }).join('') + '</div>' +
          (list.length > 4 ? '<p class="tip-note">and ' + (list.length - 4) + ' more</p>' : '');
        return h;
      }
      if (el && el.hasAttribute('data-q') && el.getAttribute('data-q') !== 'all') {
        var it = x.queueAt(Math.floor(sweep))[+el.getAttribute('data-q')];
        if (it) {
          var p = it.p, open = it.m === Infinity, waited = Math.max(0, Math.floor(sweep) - it.c);
          return '<p class="tip-k">' + esc(r.name) + ' #' + num(p.number) + (open && p.draft ? ' &#183; draft' : '') + '</p><p class="tip-t">' + esc(p.title) + '</p>' +
            '<p class="tip-note">' + (login(p.author) ? 'by ' + esc(p.author) + ' &#183; ' : '') + 'opened ' + esc(day(p.created)) + ' &#183; waiting ' + plural(waited, 'day') + ' on ' + esc(shortDay(dateOf(M, Math.floor(sweep)))) +
            (open ? '' : ' &#183; merged ' + esc(day(p.merged))) + '</p><p class="tip-foot">The title is the author&rsquo;s own. Not checked by this site.</p>';
        }
      }
      var m = x.mergedAt(Math.floor(sweep)), w = x.waitingAt(Math.floor(sweep));
      return '<p class="tip-k">' + esc(x.field) + '</p><p class="tip-t">' + esc(r.name) + '</p><div class="tip-rows">' +
        '<p class="tip-row"><span class="tip-v">' + m + '</span> merged since ' + esc(shortDay(M.O.window.from)) + '</p>' +
        '<p class="tip-row"><span class="tip-v">' + w + '</span> waiting for review</p>' +
        '<p class="tip-row"><span class="tip-v">' + num(r.branches) + '</span> other branches</p></div>' +
        (r.counts_only ? '<p class="tip-foot">Shown by counts only; its counts join on the last day.</p>'
          : x.unlisted ? '<p class="tip-foot">' + x.unlisted + ' counted but not listed; ' + (x.unlisted === 1 ? 'it joins' : 'they join') + ' on the last day.</p>' : '');
    }
    stage.addEventListener('pointermove', function (e) {
      var g = e.target.closest ? e.target.closest('.row') : null;
      if (!g) { F0.tip.hide(); return; }
      var row = { x: M.repos[+g.getAttribute('data-row')] };
      F0.tip.show(tipFor(e.target, row), e.clientX, e.clientY);
    });
    stage.addEventListener('pointerleave', function () { F0.tip.hide(); });

    var entrance = null;
    setDay(M.days, true);
    draw();
    if (window.ResizeObserver) new ResizeObserver(function () { if (Math.floor(stage.clientWidth) !== W) draw(); }).observe(stage);
    /* the replay stops when the figure leaves the screen */
    if (window.IntersectionObserver) new IntersectionObserver(function (es) { if (timer && !es[es.length - 1].isIntersecting) stop(); }).observe(stage);
    if (!F0.prerendering && F0.enter) {
      entrance = F0.enter(stage, function (t) { sweep = t >= 1 ? D : t * M.days; draw(); }, { duration: 1100, threshold: .15 });
    }
  }

  function twinHTML(M) {
    var rows = [];
    M.fields.forEach(function (f) {
      f.repos.forEach(function (x) {
        var r = x.r;
        rows.push('<tr><th scope="row"><a href="#' + slugId(r.name) + '">' + esc(r.name) + '</a></th><td>' + esc(f.name) + '</td><td class="num">' + num(r.merged_count) + '</td><td class="num">' + num(r.open_count) +
          '</td><td class="num">' + (r.open || []).filter(function (p) { return p.draft === true; }).length + '</td><td class="num">' + num(r.branches) + '</td></tr>');
      });
    });
    return rows.join('');
  }

  /* ---------- 02 every repository ---------- */
  function sparkSVG(M, x) {
    var w = 250, h = 22, dw = w / (M.days + 1), s = '<line class="thread" x1="0" x2="' + w + '" y1="11" y2="11"/>';
    x.byDay.forEach(function (list, d) { if (list.length) s += '<circle class="m" cx="' + ((d + .5) * dw).toFixed(1) + '" cy="11" r="' + Math.min(9, 1.4 + Math.sqrt(list.length) * 1.15).toFixed(2) + '"/>'; });
    return '<svg class="wb-spark" viewBox="0 0 ' + w + ' ' + h + '" preserveAspectRatio="none" aria-hidden="true">' + s + '</svg>';
  }
  function prHTML(r, p, merged) {
    var who = login(p.author);
    return '<li><span class="no">#' + num(p.number) + '</span><span class="t"><a href="' + esc(pullUrl(r, p)) + '">' + esc(p.title) + '</a></span>' +
      '<span class="meta">' + (who ? esc(who) + ' &#183; ' : '') + (merged ? 'merged ' + esc(day(p.merged)) : 'opened ' + esc(day(p.created))) +
      (!merged && p.draft === true ? '<span class="dr">Draft</span>' : '') + '</span></li>';
  }
  function repoHTML(M, x) {
    var r = x.r, i = x.info, home = repoUrl(r);
    var role = ROLE[i.role] || (r.fork ? ROLE.fork : 'Repository');
    var li = function (n, label) { return '<li' + (n ? '' : ' class="zero"') + '><b>' + n + '</b> ' + label + '</li>'; };
    var side = '<div class="wb-side"><h4 class="wb-name"><a href="' + esc(home) + '">' + esc(r.name) + '</a></h4><p class="wb-role">' + esc(role) + (r.fork && i.role !== 'fork' ? ' &#183; fork' : '') + '</p>' +
      '<ul class="wb-nums">' + li(num(r.open_count), 'waiting for review') + li(num(r.merged_count), 'merged in ' + M.days + ' days') + li(num(r.branches), 'other ' + (num(r.branches) === 1 ? 'branch' : 'branches')) + '</ul>' + sparkSVG(M, x) + '</div>';
    var main = '';
    if (i.role === 'moved' && /^[a-z0-9][a-z0-9-]*$/.test(i.hub) && /^[A-Za-z0-9._\/-]+$/.test(i.path)) {
      main += '<p class="wb-moved">Archived. Its work, with its history, now lives in <a href="' + ORG + '/' + esc(i.hub) + '/tree/main/' + esc(i.path) + '">' + esc(i.hub) + '/' + esc(i.path) + '</a>.</p>';
    }
    if (i.question) {
      main += '<p class="wb-q">' + esc(i.question) + '</p>';
      main += '<div class="wb-status">' + badges(i.status) + '<span class="src">Status: ' + esc(i.source || 'its README') +
        (i.page ? ' &#183; <a href="' + F0.root + esc(i.page) + '">on Foundation0</a>' : '') + '</span></div>';
    } else if (i.line) {
      main += '<p class="wb-q">' + esc(i.line) + '</p>' + (i.source ? '<div class="wb-status"><span class="src">From ' + esc(i.source) + '</span></div>' : '');
    } else if (r.counts_only) {
      main += '<p class="wb-q desc">Shown by name and counts only. Its pull requests and its results are on GitHub.</p>';
    } else if (r.description) {
      main += '<p class="wb-q desc">' + esc(r.description) + '<span class="by">its own description</span></p>';
    } else {
      main += '<p class="wb-q desc">No description on GitHub yet.</p>';
    }
    if (x.g0.length) {
      main += '<p class="wb-g0-k">On the record &#183; ' + plural(x.g0.length, 'entry', 'entries') + ' in ground0</p><ul class="wb-g0">' + x.g0.map(function (e) {
        return '<li' + (e.merged === false ? ' class="pending"' : '') + '><a href="#g0-' + esc(e.slug) + '">' + esc(e.title) + '</a><span class="how">' + esc(ORACLE[e.oracle] || e.oracle) + ' &#183; ' + esc(e.tier) + (e.merged === false ? ' &#183; in a pull request' : '') + '</span></li>';
      }).join('') + '</ul>';
    }
    if (!r.counts_only) {
      var open = r.open || [], merged = r.merged || [], oldest = open.reduce(function (a, p) { return !a || p.created < a ? p.created : a; }, '');
      if (open.length) {
        main += '<details class="wb-list"><summary><span class="ring" aria-hidden="true"></span><span><b>' + open.length + '</b> waiting for review</span><span class="tail">oldest opened ' + esc(day(oldest)) + '</span></summary><ol class="wb-prs">' +
          open.map(function (p) { return prHTML(r, p, false); }).join('') + '</ol>' +
          (num(r.open_count) > open.length ? '<p class="wb-more">' + plural(num(r.open_count) - open.length, 'more is', 'more are') + ' counted but not listed here.</p>' : '') + '</details>';
      }
      if (merged.length) {
        main += '<details class="wb-list"><summary><span class="ring full" aria-hidden="true"></span><span><b>' + num(r.merged_count) + '</b> merged since ' + esc(shortDay(M.O.window.from)) + '</span><span class="tail">latest ' + esc(day(merged[0].merged)) + '</span></summary><ol class="wb-prs">' +
          merged.slice(0, 5).map(function (p) { return prHTML(r, p, true); }).join('') + '</ol>' +
          (num(r.merged_count) > 5 ? '<p class="wb-more">The latest 5 of ' + num(r.merged_count) + '. <a href="' + esc(home) + '/pulls?q=is%3Apr+is%3Amerged">All merged pull requests on GitHub</a></p>' : '') + '</details>';
      }
      if (!open.length && !merged.length) main += '<p class="wb-quiet">No pull request open, and none merged in the last ' + M.days + ' days.</p>';
    }
    return '<article class="wb-repo" id="' + slugId(r.name) + '" data-repo="' + esc(r.name) + '">' + side + '<div class="wb-main">' + main + '</div></article>';
  }
  function fieldsHTML(M) {
    return M.fields.map(function (f) {
      var open = 0, merged = 0;
      f.repos.forEach(function (x) { open += num(x.r.open_count); merged += num(x.r.merged_count); });
      var id = 'wb-field-' + String(f.name).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
      return '<section class="wb-field" aria-labelledby="' + id + '"><div class="wb-field-head"><h3 id="' + id + '">' + esc(f.name) + '</h3><p>' +
        plural(f.repos.length, 'repository', 'repositories') + ' &#183; ' + open + ' waiting &#183; ' + merged + ' merged' +
        (f.hub ? ' &#183; <a href="#' + slugId(f.hub) + '">hub: ' + esc(f.hub) + '</a>' : '') + '</p></div>' +
        f.repos.map(function (x) { return repoHTML(M, x); }).join('') + '</section>';
    }).join('') + archivedHTML(M);
  }
  function archivedHTML(M) {
    if (!M.archived.length) return '';
    return '<section class="wb-arch" id="wb-archived" aria-labelledby="wb-arch-h"><div class="wb-field-head"><h3 id="wb-arch-h">Archived</h3><p>' +
      plural(M.archived.length, 'repository', 'repositories') + ' &#183; none waiting &#183; none merged</p></div>' +
      '<p class="wb-arch-lede">Moved into field hubs in December 2026, each with its full history; the repositories stay readable on GitHub. Most are certificate suites. ' +
      'See <a href="https://github.com/Foundation-0/f0/issues/79">f0 issue 79</a> for the folder-first policy.</p>' +
      '<details class="wb-list"><summary><span><b>' + M.archived.length + '</b> names</span><span class="tail">each links to its archived repository</span></summary><ul class="wb-arch-list">' +
      M.archived.map(function (r) { return '<li id="' + slugId(r.name) + '"><a href="' + esc(repoUrl(r)) + '">' + esc(r.name) + '</a></li>'; }).join('') + '</ul></details></section>';
  }
  function Filter(M) {
    var host = $('#wb-filter'), count = $('#wb-count');
    if (!host) return;
    var kinds = [
      ['all', 'All', function () { return true; }],
      ['open', 'Waiting for review', function (x) { return num(x.r.open_count) > 0; }],
      ['merged', 'Merged this month', function (x) { return num(x.r.merged_count) > 0; }],
      ['record', 'On the record', function (x) { return x.g0.length > 0; }]
    ];
    host.innerHTML = '<span class="ctrl-label" id="wb-f-l">Show //</span><div class="seg" role="group" aria-labelledby="wb-f-l">' + kinds.map(function (k, n) {
      return '<button type="button" data-k="' + k[0] + '" aria-pressed="' + (n === 0) + '">' + k[1] + ' <span class="n">' + M.repos.filter(k[2]).length + '</span></button>';
    }).join('') + '</div><label class="wb-search"><span class="ctrl-label">Find //</span><input type="search" id="wb-q" placeholder="a repository, a word in a title, a login" autocomplete="off" spellcheck="false"></label>';
    host.hidden = false;
    var kind = kinds[0], q = '';
    function hay(x) {
      return (x.r.name + ' ' + (x.info.question || '') + ' ' + (x.info.line || '') + ' ' + (x.r.description || '') + ' ' + x.field + ' ' +
        (x.r.open || []).concat(x.r.merged || []).map(function (p) { return p.title + ' ' + (p.author || ''); }).join(' ') + ' ' +
        x.g0.map(function (e) { return e.title; }).join(' ')).toLowerCase();
    }
    var hays = M.repos.map(hay);
    function apply() {
      var shown = 0;
      M.repos.forEach(function (x, n) {
        var ok = kind[2](x) && (!q || hays[n].indexOf(q) >= 0);
        var el = document.getElementById(slugId(x.r.name));
        if (el) el.hidden = !ok;
        shown += ok;
      });
      $$('.wb-field').forEach(function (s) { s.hidden = !$$('.wb-repo', s).some(function (a) { return !a.hidden; }); });
      /* the archived list: shown under "All"; a search shows only the names that match */
      var arch = $('#wb-archived'), hit = 0;
      if (arch) {
        $$('.wb-arch-list li', arch).forEach(function (li) { var ok = !q || li.textContent.toLowerCase().indexOf(q) >= 0; li.hidden = !ok; hit += ok; });
        arch.hidden = kind !== kinds[0] || !hit;
        if (q && hit) $('details', arch).open = true;
      }
      count.textContent = shown === M.repos.length ? '' : 'Showing ' + shown + ' of ' + plural(M.repos.length, 'repository', 'repositories');
      if (arch && q && hit && !arch.hidden) count.textContent += ', and ' + plural(hit, 'archived repository', 'archived repositories') + ' at the end';
    }
    host.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-k]'); if (!b) return;
      kind = kinds.filter(function (k) { return k[0] === b.getAttribute('data-k'); })[0] || kinds[0];
      $$('button[data-k]', host).forEach(function (o) { o.setAttribute('aria-pressed', String(o === b)); });
      apply();
    });
    $('#wb-q').addEventListener('input', function (e) { q = e.target.value.trim().toLowerCase(); apply(); });
    /* a link to a repository this filter has hidden shows every repository again */
    RESETS.push(function (el) {
      if (!el.classList.contains('wb-repo')) return;
      kind = kinds[0]; q = ''; $('#wb-q').value = '';
      $$('button[data-k]', host).forEach(function (o, n) { o.setAttribute('aria-pressed', String(n === 0)); });
      apply();
    });
  }
  /* a link to something a filter has hidden clears that filter, then goes there */
  var RESETS = [];
  function reveal() {
    var el = target(); if (!el) return;
    if (el.hidden) RESETS.forEach(function (f) { f(el); });
    el.scrollIntoView();
  }

  /* ---------- 03 on the record ---------- */
  function entryHTML(e) {
    var repo = gh('https://github.com/' + e.repository), commit = gh(e.commit_url), entry = gh(e.entry_url);
    return '<li class="wb-entry' + (e.merged === false ? ' pending' : '') + '" id="g0-' + esc(e.slug) + '" data-oracle="' + esc(e.oracle) + '"><h4>' +
      (entry ? '<a href="' + esc(entry) + '">' + esc(e.title) + '</a>' : esc(e.title)) + '</h4><p class="sum">' + esc(e.summary) + '</p><p class="meta">' +
      '<span class="how">Checked by ' + esc(ORACLE[e.oracle] || e.oracle) + '</span><span>tier ' + esc(e.tier) + '</span>' +
      (num(e.theorems) ? '<span>' + fmt(e.theorems) + ' Lean theorems</span>' : '') +
      '<span>' + (repo ? '<a href="' + esc(repo) + '">' + esc(e.repository) + '</a>' : esc(e.repository)) + '</span>' +
      '<span>' + esc(day(e.published)) + (commit ? ' &#183; <a href="' + esc(commit) + '">' + esc(String(e.commit).slice(0, 7)) + '</a>' : '') + '</span>' +
      (e.merged === false ? '<span>still in a pull request</span>' : '') + '</p></li>';
  }
  function recordHTML(M) {
    var G = M.G0;
    return (G.topics || []).map(function (t) {
      var es = (G.entries || []).filter(function (e) { return e.topic === t.folder; });
      if (!es.length) return '';
      es.sort(function (a, b) { return a.published < b.published ? -1 : 1; });
      var id = 'wb-topic-' + esc(t.folder), u = gh(t.url);
      return '<section class="wb-topic" aria-labelledby="' + id + '"><div class="wb-topic-head"><h3 id="' + id + '">' + (u ? '<a href="' + esc(u) + '">' + esc(t.title) + '</a>' : esc(t.title)) +
        '</h3><p>' + plural(es.length, 'entry', 'entries') + '</p></div><ol class="wb-entries">' + es.map(entryHTML).join('') + '</ol></section>';
    }).join('');
  }
  function RecordFilter(M) {
    var host = $('#wb-g0-filter'); if (!host) return;
    var es = M.G0.entries || [];
    var b = function (k, label, n, on) { return '<button type="button" data-o="' + k + '" aria-pressed="' + on + '">' + esc(label) + ' <span class="n">' + n + '</span></button>'; };
    host.innerHTML = '<span class="ctrl-label" id="wb-o-l">Checked by //</span><div class="seg" role="group" aria-labelledby="wb-o-l">' + b('all', 'Any', es.length, true) +
      ORACLE_ORDER.map(function (k) { var n = es.filter(function (e) { return e.oracle === k; }).length; return n ? b(k, ORACLE[k], n, false) : ''; }).join('') + '</div>';
    host.hidden = false;
    host.addEventListener('click', function (e) {
      var btn = e.target.closest('button[data-o]'); if (!btn) return;
      var k = btn.getAttribute('data-o');
      $$('button[data-o]', host).forEach(function (o) { o.setAttribute('aria-pressed', String(o === btn)); });
      $$('.wb-entry').forEach(function (li) { li.hidden = k !== 'all' && li.getAttribute('data-oracle') !== k; });
      $$('.wb-topic').forEach(function (s) { s.hidden = !$$('.wb-entry', s).some(function (li) { return !li.hidden; }); });
    });
    /* a link to an entry this filter has hidden shows every entry again */
    RESETS.push(function (el) {
      if (!el.classList.contains('wb-entry')) return;
      $$('button[data-o]', host).forEach(function (o, n) { o.setAttribute('aria-pressed', String(n === 0)); });
      $$('.wb-entry, .wb-topic').forEach(function (x) { x.hidden = false; });
    });
  }

  /* ---------- go ---------- */
  function set(id, html) { var el = document.getElementById(id); if (el) el.innerHTML = html; }
  /* org.json is the page; the other two only add to it, so the page still draws if one of them cannot be read */
  var soft = function (p, empty) { return p.catch(function (e) { console.warn('workbench data:', e); return empty; }); };
  Promise.all([F0.json(F0.root + 'data/org.json'), soft(F0.json(F0.root + 'data/projects.json'), {}),
    soft(F0.json(F0.root + 'data/ground0.json'), { entries: [], topics: [], totals: {}, missing: true })]).then(function (d) {
    var M = build(d[0], d[1], d[2]), t = M.O.totals;
    set('wb-stats', statsHTML(M));
    set('wb-asof', 'Snapshot of ' + esc(stamp(M.O.updated)));
    set('wb-twin', twinHTML(M));
    set('wb-fields', fieldsHTML(M));
    if (M.G0.missing) {
      set('wb-g0-stats', '');
      set('wb-record', '<p class="wb-quiet">The copy of the catalogue could not be loaded. Read it on <a href="https://github.com/Foundation-0/ground0">GitHub</a>.</p>');
    } else {
      set('wb-g0-stats', g0StatsHTML(M));
      set('wb-record', recordHTML(M));
    }
    set('wb-left', leftHTML(M));
    set('wb-stamp', 'Workbench snapshot ' + esc(String(M.O.updated).slice(0, 10)) + ' &#183; ' + fmt(t.repositories) + ' repositories &#183; ' + fmt(t.open) + ' waiting');
    if (F0.prerendering) return;
    Figure(M);
    Filter(M);
    RecordFilter(M);
    window.addEventListener('hashchange', reveal);
    if (target()) target().scrollIntoView();
  }).catch(function (e) {
    console.warn('workbench data:', e);
    var st = $('#wb-stage');
    if (st) st.innerHTML = '<p class="wb-nojs wb-fail">The data for this figure could not be loaded. The table below holds the numbers as last published.</p>';
    $$('#wb-fig .fig-ctrl').forEach(function (c) { c.hidden = true; });
  });
})();
