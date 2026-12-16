# Foundation0 design system: a one-page guide

Everything a page needs lives in this folder. There is no build step: plain HTML, one stylesheet, one runtime script, served by GitHub Pages from `docs/`.

| File | What it is | Who edits it |
|---|---|---|
| `f0.css` | Tokens (both themes), base, layout and every shared component | foundation builder only |
| `f0.js` | The runtime, `window.F0` (theme, motion, data, tooltip, canvas, loop, badges, live κ) | foundation builder only |
| `radiant.js` | The Radiant: the ledger drawn as one radial figure (`F0.Radiant`) | foundation builder only |
| `home.js` | Home page wiring (data rendering, card figures) | foundation builder only |
| `favicon.svg`, `og.png` | The incentre mark (the four incircles of a square's diagonal triangles, r = (√2 − 1) × half-side, and the middle circle that touches all four; the square and the diagonals are implied, from the incentre-lattice research); the 1200×630 share image | foundation builder only |
| `brand/` | The mark as standalone SVGs for dark and light grounds: `f0-mark-*` (the mark), `f0-mark-lattice-*` and `f0-mark-lattice-simple-*` (large format), plus `f0-avatar-512.png` | foundation builder only |

Your page's own CSS and JS go in your page's folder (`<page-dir>/page.css`, `<page-dir>/page.js`). If you need something shared, ask for it rather than editing these files.

## 1. Page skeleton

Copy from `docs/index.html`, verbatim, and fix every relative prefix for your depth (`../` one level down, `../../` two):

1. the whole `<head>`: fonts link, the inline theme and motion bootstrap script (it must run before paint), the theme-color metas, `<link rel="icon" href="{rel}assets/favicon.svg">`, `og:image` = `{rel}assets/og.png`, `<link rel="stylesheet" href="{rel}assets/f0.css">`, `<script defer src="{rel}assets/f0.js">`;
2. the hidden `<svg>` with the `#zero` and `#zero-sm` symbols, the incentre mark (the header and footer marks use the heavier `#zero-sm`);
3. the skip link, the header (mark `aria-current="page"` on your nav link in both `.nav` and `.menu-panel`), the HUD `<nav class="hud" data-hud>`;
4. the footer.

Give `<body>` a `data-page` key and the `<main id="main">` your sections. Sections follow one pattern, and the section index builds itself from them: a slim rail of bars at the left edge from 960px (it opens into the full list on hover or keyboard focus; the current section's number shows from 1440px), and below 960px a one-line bar under the header (`03 // Research · 5 of 8`, with a reading-progress line and a list of the sections) on pages with three or more sections:

```html
<section class="sec" id="method" data-index="Method" data-num="02" aria-labelledby="method-h">
  <div class="wrap">
    <div class="sec-head"><p class="sec-label"><b>02</b><i>//</i>Method</p><span class="chip">source chip</span></div>
    <h2 class="h2" id="method-h">One plain sentence.</h2>
    <p class="lede">Two lines of context, in the serif.</p>
  </div>
</section>
```

Alternate `.sec` and `.sec.alt` for banding. Inner pages open with a `.page-hero` (below) instead of the home hero.


### The wordmark and the mark

- **Mark** (`#zero`, `favicon.svg`): from the founding drawing of the incentre-lattice research. A square and its diagonals make four triangles; the mark keeps their four incircles (with half-side 1, radius √2 − 1) and the middle circle that touches all four (radius (√2 − 1)²), and marks every centre with a dot. The square and the diagonals are implied: each pair of neighbouring circles touches on a diagonal. Opposite pairs are gold (`--bio`) and cyan (`--dig`), so every gold circle touches both cyan ones; the middle circle and its dot are `--ink-2`.
  - **Every true circle is an ink edge, not a stroke centre.** Rings are inked inside their circle, so each contact is two edges meeting: gold and cyan touch at one point, neither on top ("without priority").
  - **Weights** (half-side 40): outer rings 2.2, middle ring 1.1, dots r 1.8. Scale them together; `radiant.js` draws the same proportions on canvas, floored so rings and dots stay at least 1px wide. At 36px and below the pages use `#zero-sm`, the same circles with heavier weights (outer rings 3.3, middle ring 1.65, dots r 2.7), so the outer rings stay at least 1px wide at 26px.
  - **Small cut** (`favicon.svg`): the same five circles with heavier lines and no dots, on the dark tile; thin lines and dots fall under a pixel at tab size.
  - **Exports** in `brand/`, each for dark and light grounds: `f0-mark-*` (the mark), `f0-mark-lattice-*` (large format only: an X out to the contact points at ±11.716 = 40(1 − 1/√2), with lines from each inner point at ±4.020 = 23.431·(√2 − 1)² to the centre and to its two contact points. These exports drop the middle ring — there is no r 6.313 ring — and the centre is a dot of r 0.7 in a hole of r 1.556: 1.1-wide strokes 45° apart stop overlapping at (w/2)/sin 22.5° = 1.437, and the hole radius 1.556 = w√2 clears it) and `f0-mark-lattice-simple-*` (the same drawing, kept as an alternative — the two now render identically, and the board picks which one to keep). `f0-avatar-512.png` is safe for a circular crop (GitHub, Discord).
- **Wordmark**: "Foundation0" in Geist 600 with a dotted zero (`.display .zero::after`): the font's own 0 with the incentre as a dot at the centre of its counter, which also tells 0 from O.
- **Ordinals**: write 0<sup>th</sup> with `<sup>` in HTML text, and "0ᵗʰ" (U+1D57, U+02B0) where markup is impossible (attributes, titles, JSON shown as text).

## 2. Tokens

Use tokens only; never hard-code a colour. Light ("Encyclopedia paper") is the default; dark ("Terminus night") applies from the OS preference or `data-theme="dark"`. Every pair below passes WCAG AA in both themes.

- **Ground and ink:** `--bg` page, `--bg-1` alt band and figure stages, `--bg-2` panels and cards, `--bg-3` wells; `--line` decorative hairline, `--line-ui` anything clickable (≥ 3:1), `--grid` chart gridlines; `--ink`, `--ink-2` body, `--ink-3` muted (keep small text off `--bg-3` in light).
- **Symbiosis:** `--bio` gold = the human strand, `--dig` cyan = the digital strand (`-hi` variants for hover). Chart marks use `--mark-bio`, `--mark-mid`, `--mark-dig`. Never add a third "joint" colour; show joint work with a split glyph.
- **Red hairline:** `--hair` marks founding members' own work (the Prime Radiant drew later additions in red). In `data/ledger.json` such items have `foundation0: true`, their credit line in `foundation0_note` and the members' GitHub logins in `foundation0_members`: render the credit from the data, never from a list in page code.
- **Evidence status:** `--st-verified`, `--st-reviewed`, `--st-preprint`, `--st-claimed`, `--st-contested`, `--st-retracted`, `--st-deployed`. Never colour alone: always with a text label and the ladder glyph.
- **Project accents** (2px card bar, figure line): `--acc-incentre`, `--acc-exoplanets`, `--acc-intmult`, `--acc-mm` (After the 722), `--acc-mobius`, `--acc-gf2m`, `--acc-rohan`, `--acc-shea`, `--acc-exo`, `--acc-nutrak`, `--acc-maxwell` (Maxwell's point charges). Set `style="--acc:var(--acc-…)"` on the component.
- **Type:** `--f-sans` Geist (headings, UI), `--f-serif` Newsreader (explanations), `--f-mono` Geist Mono (labels, data; uppercase with `--tr-label`). Each stack lists a size-matched local fallback second (`Geist Fallback` etc., defined at the top of `f0.css`), so text does not jump when the web fonts arrive. Load Newsreader without the optical-size axis: `family=Newsreader:ital,wght@0,400;0,500;1,400` (58 KB instead of 132 KB). Sizes: `--fs-label` 11.5 (never below 11px), `--fs-xs` 13, `--fs-sm` 15, `--fs-ui` 16, `--fs-base` 18, `--fs-lede`, `--fs-h3`, `--fs-h2`, `--fs-h1`, `--fs-display`, `--fs-stat`.
- **Space:** `--s-1`…`--s-10` (4, 8, 12, 16, 24, 32, 48, 64, 96, 128), `--sec-pad`, `--max` 1320, `--gutter`, `--read` 760 (text column), `--wide` 1040 (figure breakout), `--measure` 68ch.
- **Hidden:** `[hidden]` always wins (`display: none !important`), so toggling `el.hidden` works on any component without page CSS.
- **Tool buttons:** below 760px the header's `.tbtn` collapse to icons; buttons inside `.fig` / `.fig-ctrl` keep their visible text.
- **Motion:** `--t-micro` 120ms, `--t-ui` 220ms, `--t-reveal`, `--t-draw`; `--ease-out`, `--ease-io`. `html[data-motion="off"]` kills every CSS animation and transition. No CSS animation loops forever (the live dot pulses three times).
- **No JavaScript:** `html:not(.js)` hides the header toggles, every `.fig-ctrl` and every canvas in a `.fig-stage` (which then says the figure needs JavaScript). Put a pre-rendered table in each figure's twin so its numbers read without JS.
- **Grids of hairline cells** (`.statrow`, `.members`): each cell draws its own right and bottom border, so a short last row shows the page, never a solid block. Choose column counts that divide your item count where you can.

## 3. Components

Existing (home): `.site-head`, `.nav`, `.menu`, `.hud`, `.sec`/`.sec-head`/`.sec-label`, `.h2`, `.lede`, `.prose`, `.more` (arrow link), `.frame` (corner ticks: gold top-left, cyan bottom-right) with `.corner.tl|tr|bl|br`, `.chip` (with `.dot.live`), `.badge` + `.ladder`, `.btn`/`.btn.primary`, `.tbtn` (small tool button), `.stats`/`.stat`, `.chart` + `.chart-head`/`.chart-title`/`.chart-how`/`.chart-foot`, `.vlegend`, `.tbl` + `.table-wrap`, `.card`/`.cards` (+ `.card.feature`, `.glyph`), `.ccard`, `.two`, `.vault`, `.member`/`.members` (compact strip), `.posts`/`.post`, `.law`, `.aside-note`, `.principles`, `.f0-tip` (shared tooltip, use `F0.tip`).

Added for inner pages (section 19 of `f0.css`; each has a commented snippet there):

| Class | Use |
|---|---|
| `.page-hero` (+ `.has-fig`, `.ph-fig`), `.crumbs`, `.h1`, `.dek`, `.meta-row` | Inner-page hero: breadcrumb, kicker, title, dek, badges row; optional figure on the right; `--acc` sets its top bar |
| `.read`, `.wide` (alias `.breakout`) | 760px reading column; figures break out to 1040px, centred (also on a `.fig`). `.wide` is global: give page-specific variants another name (`.wide-fig`) |
| `.prose h3, ul, ol, blockquote, code` | Long-form text inside `.prose` |
| `.split` (+ `.rev`, `> .sticky`) | Prose beside a figure that sticks while you read |
| `.fig` (+ `.frame`), `.fig-head`, `.fig-title`, `.fig-how`, `.fig-stage` (`--ratio`), `.fig-out`, `.fig-ctrl`, `.ctrl-label`, `.ctrl`, `.fig-foot`, `.fig-src`, `details.twin` | The explainer frame: title, how to read, stage, controls row, source line, and the "show the numbers" twin |
| `input.range`, `.seg` (buttons with `aria-pressed`; focus shows a two-tone ring that reads on the selected, ink-filled segment too), `.tbtn.play` (`.i-play`/`.i-pause` inside) | Controls. A play button either keeps one label ("Play") and sets `aria-pressed`, or swaps its label ("Play"/"Pause") and sets `data-state="playing"`, never both: a toggle's name must not change. While a `.tbtn.play` reports playing, `f0.js` sets `aria-live="off"` on the live regions and `<output>`s of its figure (`figure` or `.fig`) and announces one summary when it stops, so never put `aria-live` on an element whose SVG is redrawn. Accessible names start with the visible words ("Back: previous step", not "Previous step" on a button that shows "← Back"). |
| `.tbtn.break` | "Break it": run the page's own checker on a deliberately damaged input (damage one gate, change one count, edit one old entry) and show it saying no. Red hairline outline; `aria-pressed` while the damage is on. |
| `.callout` (`.def`, `.note`, `.caveat`, `.c-k`), `dfn.term` | Plain-words definitions, asides, honesty caveats |
| `.fnref`, `ol.notes` (`li id="fn-1"`, `.back`), `.src-list` | Footnotes and sources |
| `.badge.d` (deployed), `.badge.rt` (retracted), `.badge .xm` (× for contested) | Extra evidence states |
| `.statrow` (`.v`, `.k`, `.src`) | Auto-fitting row of sourced numbers |
| `.mcards`/`.mcard`, `.worklist` | Full member card (no pictures, ever) with their work and status badges |
| `.doors`/`.door` | Navigation tiles for index pages |
| `.kv`, `.toc`, `.prevnext` | Key/value facts, contents list, previous/next footer |
| `.bench` (`.bench-head`, `.bench-k`, `.bench-t`, `.bench-nums` with `.v`/`.k`, `.bench-foot`) | The bench band: four counts of work in progress and the way into the Workbench. On the home page and the Research page, filled from `data/org.json` and `data/ground0.json` |
| `.live-val`, `.chip .dot.stale` | A value fetched at view time, labelled with what it is and when (`F0.kappaWhen`) |
| `.callout.agent-box` (`.ab-prompt`, `.ab-tools`, `.ab-said`, `.ab-links`, `data-copy-box`) | "Bring your AI agent": the one-line prompt a person pastes into their agent, as plain selectable text, with a copy button (`button[data-copy]`, wired by `f0.js`) and links to JOIN.md and st0a. On the home hero and the forum hero |
| `.glyph` > `.ghead` (`.gk` title left, `.gr` live meta right) | Card figure header; the two wrap instead of colliding. Figures read `st.top` (the header's bottom) to keep clear of it. `.card .gloss` is a one-line plain-words definition under a card's dek |

## 4. Runtime: `window.F0` (load `f0.js` with `defer`; it is stable, changes are additive)

- `F0.root`: relative path from this page to `docs/` (`''`, `'../'`, `'../../'`). Build data URLs with it: `F0.json(F0.root + 'data/ledger.json')`.
- `F0.json(path)` → memoised Promise of parsed JSON. `F0.esc(s)` HTML-escapes; escape every data string you put in `innerHTML` (or use `textContent`).
- `F0.theme()` → `'dark'|'light'`; `F0.onTheme(fn)`; `F0.css('--token')` reads a token (cached per theme). Canvases read colours through `F0.css` and redraw in `onTheme`.
- `F0.motion()` → is motion allowed (the header toggle, else `prefers-reduced-motion`); `F0.onMotion(fn)`; `F0.reduced`.
- `F0.loop(fn)` → `{start, stop, running}`: one shared 30 fps animation loop, paused in hidden tabs and when motion is off. `F0.whenVisible(el, onEnter, onLeave)` pauses off-screen. `F0.onIdle(fn)` / `F0.idle()` for ambient loops (pause after 60 s without input).
- `F0.canvas(el)` → `{ctx, w, h, dpr, resize(fn)}`: DPR-aware (capped at 2), resize-observed.
- `F0.tip.show(html, x, y)`, `F0.tip.hide()`: the one tooltip, clamped to the viewport. It can be hovered (WCAG 1.4.13): `hide()` waits about 200 ms and keeps the tip while the pointer is on it; `hide(true)` closes at once (use it on blur); Escape and scrolling close it. Classes for its content: `.tip-k`, `.tip-t`, `.tip-rows`, `.tip-row`, `.tip-v`, `.tip-note`, `.tip-foot`.
- `F0.enter(el, fn, {duration, threshold})`: a one-shot entrance (README §5). Paint the final frame first; when `el` first scrolls into view with motion on, `fn(t)` runs for t from 0 to 1 (default `--t-reveal`, at most 1200 ms) and ends on `fn(1)`. Returns `{finish(), running, done}`; call `finish()` on any interaction.
- `F0.rolePeriods(milestones, {nowYear})` and `F0.roleInsight(periods)`: AI's role over time in the Ledger's periods (first year to 2015, 2016–19, 2020–21, 2022–23, then single years), with one headline and sentence. Home and the Ledger must both use these so they show the same numbers.
- `F0.titleHTML(t)` / `F0.titleText(t)`: OpenAI family titles (they carry `<i>`, `<sub>`, `<sup>` and some TeX) as safe HTML or plain text.
- `F0.prerendering`: true while `scripts/prerender.mjs` bakes the no-JS copy; never bake a statement about this visit's network into it.
- `F0.canvas(el).ready` is false until the canvas is laid out: skip drawing (and never compute a negative width or radius); `resize()` fires once it has a size.
- Copy buttons: `<button class="tbtn" type="button" data-copy="ID" hidden>` copies the text of `#ID` and writes "Copied." (or, if the clipboard is refused, selects the text and says how to copy it) into the `role="status"` element of its `[data-copy-box]`. `f0.js` unhides the button; without JavaScript the text is still there to select.
- `F0.fmtDate('2026-10-13')` → `13 Oct 2026` (also `YYYY-MM`, `YYYY`); `F0.decYear(s)` → decimal year.
- `F0.statusBadges(status, {ladder})` → badge HTML from a status string such as `projects.json`'s `"Conditional · maintainer-reviewed · not peer reviewed"`. `F0.ladderHTML(rung)` draws the 5-rung evidence ladder (claimed 1, preprint 2, peer reviewed or deployed 3, replicated 4, formally verified 5). `radiant.js` adds `F0.EVID`, `F0.RUNG`, `F0.PLAIN` (field names), `F0.ROLE_TXT`, `F0.dialSVG`.
- `F0.kappa(opts)` → Promise `{decimal, kappa, pr, prs, status, source, at, url, feedAt}`: the maintainer-reviewed κ from `CrocSwap/integer-mult-bounds` `certificates/selected-result.json` (`source: 'live'`, `at` = fetch time, `status` = the file's own status field); if that cannot be reached, the newer of the local `feed.json` (`source: 'feed'`, `at` = its `generated_at`) and `F0.KAPPA_SNAPSHOT` (`source: 'snapshot'`, the record as last read by hand, 13 Oct 2026 18:45 UTC; pass `opts.snapshot` to use your page's own). The upstream file is fetched once per page. Always print which and when, with `F0.kappaWhen(k)` (it says "live file unreachable" only to a visitor whose fetch failed). The snapshot is the last reviewed record in `research/integer-multiplication/kappa-history.json`, the file the pages cite (`F0.kappaHistory()` resolves its records); read κ series from that file, not from hard-coded arrays.
- `F0.Radiant(stage, ledger, opts)`: the ledger figure. `opts.time = {range, play, output}` gives it a time slider and a play button and starts it paused on the full record; without it you get the legacy ambient sweep. `opts.list` (an `<ol>` for keyboard access), `opts.readout`, `opts.base` (link prefix), `opts.members`.

## 5. Every figure

Title, a one-line "how to read", a source line linking the data file, a text or table twin, keyboard operation (real buttons and inputs; arrow keys where natural; visible focus), colours from tokens in both themes, no horizontal scroll at 320px, and no text below 11px at its rendered size (for SVG, font-size × the viewBox scale). Anything that moves respects `F0.motion()` and pauses off-screen and when idle. A figure is drawn first on its informative frame; it may then move in three ways only: (1) on a visible ▶, or on hover/focus of its card (touch screens: while the card is at least 60% in view, one card at a time); (2) a one-shot entrance of at most 1.2 s when it first comes into view, ending on the informative frame (`F0.enter`; for example the Radiant's marks rise to their rings, a curve draws left to right); (3) ambient motion driven by the pointer (marks near the cursor brighten). Nothing loops on its own. Follow the dataviz rules: one y-axis, thin marks, fixed colour order, a legend for two or more series, text in ink tokens (never in series colour), a tooltip on every mark.

## 6. Words

First principles and plain words; define any technical term the first time. No hype words. Credit precisely, state evidence exactly as the data files and dossiers do, never show "claimed" as "verified", no pictures of people, they/them unless a person's own page says otherwise, and never link private repositories.

## 7a. The Workbench (`research/workbench/`)

The one page that shows work that is not finished. It joins three files: `data/org.json` (GitHub activity, built by `scripts/org_map.py`), `data/projects.json` (each repository's field, question and status; `shared` holds the repositories that are not open projects) and `data/ground0.json` (a copy of the ground0 catalogue). Rules for anything that draws from them:

- An open pull request is a proposal. Show its title as the author wrote it, say it is waiting for review, and never give it an evidence badge or a ladder glyph.
- "Merged" means a maintainer other than the author approved the change. It is not an evidence label.
- A ground0 entry's "checked by" and tier are the catalogue's own. Draw them in ink, never in the evidence colours.
- A repository marked `counts_only` in `org.json` is shown by name, counts and link only.
- The figure is SVG drawn at real pixels (no scaled `viewBox`), so its text keeps the 11px floor at any width; below 700px each repository's name moves above its row.

## 7. Home page notes

`index.html` carries a pre-rendered copy of the numbers, members strip, research cards and writing list so the page reads without JavaScript; `home.js` re-renders each from `data/ledger.json`, `data/members.json`, `data/projects.json`, `data/openai-math-families.json` and `data/writing.json` on load. Every pre-rendered copy, on every page, sits between `<!--prerender:NAME-->` and `<!--/prerender:NAME-->` markers inside the element its script writes into; after changing `docs/data`, run `node scripts/prerender.mjs` to refresh them (rules at the top of that script). A new research or contribution project in `projects.json` appears as a card automatically (add a glyph to `CARD` in `home.js` for a figure). An entry of kind `repository` (an open project: its Foundation-0 repository, `field`, `question`, `status` as its README states it, and `source`, the README commit) is counted on the home page and listed by field on the Research page; `fields` at the top of the file gives the order and each field's hub. The share image `og.png` (1200×630) is rendered from `data/ledger.json` by `scripts/og/` (`node scripts/og/shoot.mjs`).
