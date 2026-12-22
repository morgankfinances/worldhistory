# Synchronized World Timeline

A synchronized chart of world history from 10,000 BCE to the present. Twelve regional lanes and a band for worldwide shocks share one time axis. Every event has a date range, a statement of how the date is known, a certainty grade and numbered references. Themed threads link events across regions, and each link is graded as documented, proposed, speculative or a parallel. A small set of very well-known people appear as lifelines.

Accuracy comes first: less information is better than misinformation. Disputed figures are given as ranges with their sources, and contested arguments are credited to the historians who make them.

## What's in the repo

```
data/                 Everything the site says. Edit here.
  events.json         Events and people, one per line (people have type "person")
  links.json          Connections between events, with a grade and references
  threads.json        Named paths through the events
  refs.json           Every source, with what was read from it
  lore.json           Stories, legends and quotes attached to events
  periods.json        Period ribbons for each lane
  places.json         Map coordinates, each with where they came from
  trails.json         The research log for each entry
  start.json          The "Start here" threads on the opening panel
  linkstate.json      What each reference link looked like on each check (written by the link checker)
src/                  Page templates
  index.html          The timeline page: layout, styles and code, with markers where the data goes
  sources.html        The source ledger page
site/                 The website. This folder is what gets deployed.
  index.html          The timeline (built; don't edit by hand)
  sources.html        Source ledger: every reference and what it supports (built)
  places.json, kinds.json   For the map (built)
  references.html     Full numbered reference list (reads the list from index.html)
  map.html            Atlas view. Also shown beside the chart as the optional map panel
  countries-*.json    World outlines for the map (Natural Earth, public domain)
  fonts/, lib/        Self-hosted fonts and the two map libraries
tools/
  build.py            Checks the data and builds site/
  add.py              Merges a batch of new research into data/
  show.py             Prints events and the links between them
  linkcheck.py        Checks every reference link and reports only what changed
  checks/             Browser checks (Node and Playwright)
docs/
  PROGRESS.md         Project log, round by round
  link-report.md      The latest link report (written by the link checker)
  research-notes.md   Working notes on formats and conventions
.github/workflows/links.yml   Runs the link checker on the first of each month
vercel.json           Vercel config: serves site/ as a static site, no build step
```

## Changing the content

Edit the files in `data/`, or write a batch file and merge it, then rebuild:

```
python3 tools/add.py my_batch.py --dry   # check a batch without writing
python3 tools/add.py my_batch.py         # merge it into data/
python3 tools/build.py --check           # check the data only
python3 tools/build.py                   # check, then write site/
```

`build.py` refuses to write anything if a title is duplicated, a reference is missing, a thread has two steps with no link between them, or a place belongs to no event. The batch format is described at the top of `tools/add.py`. To change the layout or behaviour of the timeline, edit `src/index.html` and rebuild. `site/map.html` and `site/references.html` are edited directly.

## Checking links

`tools/linkcheck.py` visits every reference link and compares it with what it saw last time, which it keeps in `data/linkstate.json`. It writes `docs/link-report.md`, which lists only the links that need a person: pages that are gone, that now land somewhere else, or whose title has changed. A link is reported as gone only after it fails on two runs in a row. Many sites refuse automated visits (Britannica is the largest); those are counted separately and say nothing about the page.

GitHub runs it on the first of each month and saves the results to the repo. If any link needs a look, it opens an issue with the report. To run it at another time, go to Actions, choose "Check reference links" and press "Run workflow".

When a page is gone and has an archived copy, set the reference's `url` to `https://web.archive.org/web/<year>/<old address>` and keep the old address in `url_was`.

## Browser checks

These need Node, Python 3 and Playwright (`pip install playwright && playwright install chromium`), and a local server on port 8765:

```
cd site && python3 -m http.server 8765 &
cd ../tools/checks
node check3.js ../../site/index.html      # data integrity: expect "bad 0"
python3 err.py "$(cd ../../site && pwd)/index.html"   # page errors: expect []
python3 walk.py | grep threads            # every thread walks: expect "bad []"
python3 feat.py                           # start-here list, lane order, compare, map panel
python3 testmap.py                        # map page
python3 src_chk.py                        # sources page
python3 down_test.py                      # phone and low-spec behaviour
python3 fontchk.py                        # fonts load, no requests to other servers
python3 zoomchk.py                        # zoom keeps its anchor year, sticky bar labels, threads
python3 wide.py                           # full-width layout and the references page
```

Screenshots are written to `tools/checks/out/`, which git ignores.

## Deploying

The site is plain static files. Fonts and scripts are served from the site itself, so a visit makes no requests to other servers (only links to sources lead elsewhere). On Vercel, import the repository and keep the defaults; `vercel.json` sets the output directory to `site`. Pushing to the main branch redeploys the site. Remember to run `tools/build.py` before committing a change to `data/` or `src/`, because Vercel serves `site/` as it is.

## Sources and reuse

Event texts are original summaries. Quotations are short and attributed. Each reference links to its source, and `sources.html` records what each one was used for. Map outlines come from Natural Earth (public domain). The fonts are under the SIL Open Font License and d3 and topojson-client under the ISC licence; their licence texts are in `site/fonts/` and `site/lib/`. The project's own code and content are under the MIT licence (see `LICENSE`).
