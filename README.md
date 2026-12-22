# Synchronized World Timeline

A synchronized chart of world history from 10,000 BCE to the present. Twelve regional lanes and a worldwide band share one time axis. Every event has a date range, a statement of how the date is known, a certainty grade and numbered references. Themed threads link events across regions, and each link is graded as documented, proposed, speculative or a parallel.

Accuracy comes first: less information is better than misinformation. Disputed figures are given as ranges with their sources, and contested arguments are credited to the historians who make them.

Current size: 1,001 events and 152 threads.

## What's in the repo

```
site/                 The website. This folder is what gets deployed.
  index.html          The timeline (generated; don't edit by hand)
  sources.html        Source ledger: every reference and what it supports (generated)
  references.html     Full numbered reference list (reads the list from index.html)
  map.html            Atlas view (separate page; can be removed without breaking the timeline)
  places.json         Event locations, with coordinates taken from Wikipedia (generated)
  kinds.json          Event categories for the map (generated)
  countries-*.json    World outlines for the map (Natural Earth, public domain)
  fonts/              Self-hosted fonts: Cormorant Garamond, Cormorant SC, EB Garamond (SIL OFL 1.1)
  lib/                d3 7.9.0 and topojson-client 3.1.0 for the map (ISC licence)
tools/research/       How the content is built
  backup_pre_apply/   The base files the batches are applied to
  bNN_*.py            Research batches: events, references, links and threads
  fxNN_*.py           Accuracy fixes to existing events and links
  apply.py            Rebuilds site/ from the base files plus all batches and fixes
  lib.py              Shows events and the links between them
  NOTES.md            Working notes on formats and conventions
tools/checks/         Automated checks (Node and Playwright)
docs/PROGRESS.md      Full project log, round by round
vercel.json           Vercel config: serves site/ as a static site, no build step
```

## Changing the content

Never edit `site/index.html`, `sources.html`, `places.json` or `kinds.json` by hand. Add or edit a batch in `tools/research/`, then rebuild:

```
cd tools/research
python3 apply.py --dry   # check only
python3 apply.py         # rebuild site/
```

`apply.py` checks that titles are unique, every reference exists, and every pair of consecutive steps in a thread is linked. Rebuilding from the base files gives the same output every time.

## Checks

The checks need Node, Python 3 and Playwright (`pip install playwright && playwright install chromium`). Some of them load the site from a local server on port 8765:

```
cd site && python3 -m http.server 8765 &
cd ../tools/checks
node check3.js ../../site/index.html      # data integrity: expect "bad 0"
python3 err.py "$(cd ../../site && pwd)/index.html"   # page errors: expect []
python3 walk.py | grep threads            # every thread walks: expect "bad []"
python3 testmap.py                        # map page
python3 src_chk.py                        # sources page
python3 down_test.py                      # phone and low-spec behaviour
python3 fontchk.py                        # fonts load, no requests to other servers
python3 zoomchk.py                        # zoom keeps its anchor year, sticky bar labels, threads
python3 wide.py                           # full-width layout and the references page
```

Screenshots are written to `tools/checks/out/`, which git ignores.

## Deploying

The site is plain static files with no build step. Fonts and scripts are served from the site itself, so a visit makes no requests to other servers (only links to sources lead elsewhere). On Vercel, import the repository and keep the defaults; `vercel.json` sets the output directory to `site`. Pushing to the main branch redeploys the site.

## Sources and reuse

Event texts are original summaries. Quotations are short and attributed. Each reference links to its source, and `sources.html` records what each one was used for. Map outlines come from Natural Earth (public domain). The fonts are under the SIL Open Font License and d3 and topojson-client under the ISC licence; their licence texts are in `site/fonts/` and `site/lib/`. The project's own code and content are under the MIT licence (see `LICENSE`).
