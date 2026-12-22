#!/usr/bin/env python3
"""Check every reference link and report only the ones that need a person.

    python3 tools/linkcheck.py            check all links, update the state and the report
    python3 tools/linkcheck.py --limit 50 check a sample (for testing)
    python3 tools/linkcheck.py --report-only   rewrite the report from the saved state, visiting nothing

Reads   data/refs.json
Writes  data/linkstate.json     what each link looked like on each run (the memory between runs)
        docs/link-report.md     the short list to investigate

How a link is judged
  ok        it answers, and lands where it did last time with the same page title
  moved     it now ends at a different address than the one recorded as the baseline
  changed   same address, but the page title is different from the baseline
  missing   the page says it is gone (404, 410), or lands on a "not found" page or the site's front page
  dead      the site does not answer at all (no such host, refused, timed out)
  blocked   the site refuses automated visits (401, 403, 429 and similar); this says nothing about the page

A link is only reported as missing or dead after it fails on two runs in a row, so a
site having a bad day does not raise a false alarm. The first run records the baseline.
To accept a move or a new title as correct, run with --accept KEY (or --accept-all).
A reference whose page is gone can point at its archived copy instead: in data/refs.json set
"url" to https://web.archive.org/web/<year>/<old address> and keep the old address in "url_was".
Only the Python standard library is used.
"""
import concurrent.futures as cf
import datetime, html, json, os, re, socket, ssl, sys, threading, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
STATE = os.path.join(ROOT, 'data', 'linkstate.json')
REPORT = os.path.join(ROOT, 'docs', 'link-report.md')
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36 worldhistory-linkcheck'
TIMEOUT = 15
BLOCKED = {401, 402, 403, 405, 406, 418, 429, 451, 503, 520, 521, 522, 523, 525, 526, 999}
CHALLENGE = re.compile(r'checking your browser|client challenge|just a moment|attention required|access denied|recaptcha|are you a robot|security check|verify you are human|request rejected', re.I)
GONE_WORDS = re.compile(r'\b(page not found|not found|404|no longer available|page unavailable|error 404)\b', re.I)
host_locks, host_guard = {}, threading.Lock()
host_tally = {}   # host -> [answered, refused or silent]; a site that turns away its first visits is not asked again this run
GIVE_UP = 8
SLOW = {'web.archive.org'}   # sites that refuse quick repeat visits


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def norm(u):
    """An address reduced to what matters when asking 'is this the same page?'."""
    p = urllib.parse.urlsplit(u)
    host = p.netloc.lower()
    host = host[4:] if host.startswith('www.') else host
    return host + (p.path.rstrip('/') or '/')


def title_of(body):
    m = re.search(r'<title[^>]*>(.*?)</title>', body, re.I | re.S)
    return re.sub(r'\s+', ' ', html.unescape(m.group(1))).strip()[:200] if m else ''


def words(t):
    return set(re.findall(r'[a-z0-9]{3,}', t.lower()))


def fetch(url):
    """One visit, unless the site has already turned away every visit so far in this run."""
    host = urllib.parse.urlsplit(url).netloc.lower()
    with host_guard:
        good, bad = host_tally.setdefault(host, [0, 0])
    if not good and bad >= GIVE_UP:
        return dict(code=-1, final=url, title='', err='')
    got = visit(url)
    with host_guard:
        host_tally[host][0 if 200 <= got['code'] < 400 or got['code'] in (404, 410) else 1] += 1
    return got


def visit(url):
    """One visit. Returns dict(code, final, title, err)."""
    host = urllib.parse.urlsplit(url).netloc.lower()
    with host_guard:
        lock = host_locks.setdefault(host, threading.Semaphore(1 if host in SLOW else 2))
    with lock:
        time.sleep(3 if host in SLOW else 0.4)
        if host in ('doi.org', 'dx.doi.org'):
            # A DOI is good if the resolver knows it. Publishers block robots, so do not follow it.
            op = urllib.request.build_opener(NoRedirect)
            req = urllib.request.Request(url, headers={'User-Agent': UA}, method='HEAD')
            try:
                r = op.open(req, timeout=TIMEOUT)
                return dict(code=r.status, final=url, title='', err='')
            except urllib.error.HTTPError as e:
                if e.code in (301, 302, 303, 307, 308):
                    return dict(code=200, final=url, title='', err='')
                return dict(code=e.code, final=url, title='', err='')
            except Exception as e:
                return dict(code=0, final=url, title='', err=type(e).__name__ + ': ' + str(e)[:120])
        req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
                                                   'Accept-Language': 'en'})
        try:
            r = urllib.request.urlopen(req, timeout=TIMEOUT)
            ctype = r.headers.get('Content-Type', '')
            body = r.read(200000).decode('utf-8', 'replace') if 'html' in ctype or not ctype else ''
            return dict(code=r.status, final=r.geturl(), title=title_of(body), err='')
        except urllib.error.HTTPError as e:
            return dict(code=e.code, final=e.geturl() or url, title='', err='')
        except (urllib.error.URLError, socket.timeout, ssl.SSLError, ConnectionError, OSError) as e:
            return dict(code=0, final=url, title='', err=type(e).__name__ + ': ' + str(getattr(e, 'reason', e))[:120])
        except Exception as e:
            return dict(code=0, final=url, title='', err=type(e).__name__ + ': ' + str(e)[:120])


def judge(url, got, base):
    """Compare one visit with the recorded baseline."""
    code = got['code']
    if code == -1:
        return 'blocked', 'not visited: this site turned away or ignored the first %d visits of this run' % GIVE_UP
    if code == 0:
        if 'CERTIFICATE' in got['err'] or 'SSL' in got['err']:
            return 'blocked', 'the security certificate could not be verified from here; the page may still open in a browser'
        return 'dead', got['err']
    if code in (404, 410):
        return 'missing', 'the server answers %d' % code
    if code in BLOCKED or code >= 500:
        return 'blocked', 'the server answers %d to automated visits' % code
    if code >= 400:
        return 'missing', 'the server answers %d' % code
    if got['title'] and CHALLENGE.search(got['title']):
        return 'blocked', 'the site answered with a robot check instead of the page'
    a, f = urllib.parse.urlsplit(url), urllib.parse.urlsplit(got['final'])
    if a.path.strip('/') and not f.path.strip('/') and not f.query:
        return 'missing', 'it now lands on the front page of ' + f.netloc
    if got['title'] and GONE_WORDS.search(got['title']):
        return 'missing', 'the page title reads "%s"' % got['title']
    if base:
        if norm(got['final']) != norm(base.get('final') or url) and got['final'] != url:
            return 'moved', 'it now ends at ' + got['final']
        bt, nt = base.get('title', ''), got['title']
        if bt and nt:
            wa, wb = words(bt), words(nt)
            if wa and wb and len(wa & wb) / len(wa | wb) < 0.34:
                return 'changed', 'the title was "%s" and is now "%s"' % (bt, nt)
    return 'ok', ''


def main():
    args = sys.argv[1:]
    limit = int(args[args.index('--limit') + 1]) if '--limit' in args else 0
    refs = json.load(open(os.path.join(ROOT, 'data', 'refs.json'), encoding='utf-8'))
    state = json.load(open(STATE, encoding='utf-8')) if os.path.exists(STATE) else {'runs': [], 'links': {}}
    links = state['links']
    today = datetime.date.today().isoformat()

    if '--accept-all' in args or '--accept' in args:
        keys = set(refs) if '--accept-all' in args else {args[args.index('--accept') + 1]}
        n = 0
        for k in keys:
            u = refs.get(k, {}).get('url')
            if u in links and links[u].get('last', {}).get('verdict') in ('moved', 'changed'):
                links[u]['base'] = dict(final=links[u]['last']['final'], title=links[u]['last']['title'], set=today)
                links[u]['last']['verdict'] = 'ok'; links[u]['last']['why'] = ''
                n += 1
        json.dump(state, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
        print('accepted', n)
        return

    by_url = {}
    for k, r in refs.items():
        if r.get('url'):
            by_url.setdefault(r['url'], []).append(k)
    urls = sorted(by_url)[:limit] if limit else sorted(by_url)
    if '--report-only' in args:
        # rewrite the report from what is already recorded, without visiting anything
        urls = [u for u in urls if 'last' in links.get(u, {})]
        count = {}
        for u in urls:
            count[links[u]['last']['verdict']] = count.get(links[u]['last']['verdict'], 0) + 1
        for u in list(links):
            if u not in by_url:
                del links[u]
        json.dump(state, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
        report(refs, by_url, links, urls, count, state['runs'][-1]['date'] if state['runs'] else today)
        return
    print('checking', len(urls), 'links')
    with cf.ThreadPoolExecutor(max_workers=24) as ex:
        results = dict(zip(urls, ex.map(fetch, urls)))
        # one more try for anything that failed, after a pause, so a brief hiccup is not recorded
        again = [u for u in urls if results[u]['code'] == 0 or results[u]['code'] >= 500]
        if again:
            time.sleep(0 if limit else 45)
            results.update(zip(again, ex.map(fetch, again)))

    for rec in links.values():
        if CHALLENGE.search(rec.get('base', {}).get('title', '')):
            del rec['base']   # a robot check was recorded as the page; take a fresh baseline
    for u in urls:
        got, rec = results[u], links.setdefault(u, {})
        verdict, why = judge(u, got, rec.get('base'))
        if verdict in ('ok', 'moved', 'changed') and 'base' not in rec:
            rec['base'] = dict(final=got['final'], title=got['title'], set=today)
            verdict, why = 'ok', ''
        prev = rec.get('last', {})
        fails = (prev.get('fails', 0) + 1) if verdict in ('missing', 'dead') else 0
        since = prev.get('since', today) if prev.get('verdict') == verdict else today
        rec['last'] = dict(date=today, code=got['code'], final=got['final'], title=got['title'], verdict=verdict, why=why,
                           fails=fails, since=since)
        if verdict == 'ok':
            rec['ok'] = today
    for u in list(links):
        if u not in by_url:
            del links[u]


    count = {}
    for u in urls:
        v = links[u]['last']['verdict']
        count[v] = count.get(v, 0) + 1
    state['runs'] = (state['runs'] + [dict(date=today, checked=len(urls), **count)])[-24:]
    json.dump(state, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)

    need = report(refs, by_url, links, urls, count, today)
    print('done:', count, '| need a look:', need)
    if os.environ.get('GITHUB_OUTPUT'):
        open(os.environ['GITHUB_OUTPUT'], 'a').write('need=%d\n' % need)


def report(refs, by_url, links, urls, count, today):
    """Write docs/link-report.md: only what needs a person. Returns how many links that is."""
    def rows(test):
        return [(u, links[u]['last']) for u in sorted(links) if u in by_url and 'last' in links[u] and test(links[u]['last'])]
    gone = rows(lambda l: l['verdict'] in ('missing', 'dead') and l['fails'] >= 2)
    watch = rows(lambda l: l['verdict'] in ('missing', 'dead') and l['fails'] < 2)
    moved = rows(lambda l: l['verdict'] == 'moved')
    changed = rows(lambda l: l['verdict'] == 'changed')
    blocked = rows(lambda l: l['verdict'] == 'blocked')
    nolink = sorted(k for k, r in refs.items() if not r.get('url'))
    out = ['# Link report', '',
           'Last run: %s. %d links checked: %s.' % (today, len(urls), ', '.join('%d %s' % (count[k], k) for k in sorted(count))),
           '%d references are books or articles cited without a link, and are not checked here.' % len(nolink), '',
           'This file is written by `tools/linkcheck.py`. Only the links below need a look.', '']
    def section(title, intro, items):
        out.extend(['## %s (%d)' % (title, len(items)), ''])
        if not items:
            out.extend(['None.', '']); return
        out.extend([intro, ''])
        for u, l in items:
            out.append('- `%s` %s  ' % ('`, `'.join(by_url[u]), u))
            out.append('  %s (since %s)' % (l['why'], l['since']))
        out.append('')
    section('Gone', 'These failed on two or more runs in a row. Find the new address or another source.', gone)
    section('Moved', 'These now end at a different address. Check it is the same page, then update the link or accept the move.', moved)
    section('Changed', 'Same address, different page title. Check the page still supports what it is cited for.', changed)
    section('Failed once', 'First failure; reported as gone if it fails again next run. No action needed yet.', watch)
    out.extend(['## Could not be checked (%d)' % len(blocked), '',
                'These sites turn away automated visits, so the check cannot tell whether the page is there. By site:', ''])
    hosts = {}
    for u, l in blocked:
        h = urllib.parse.urlsplit(u).netloc
        hosts[h] = hosts.get(h, 0) + 1
    out.extend('- %s: %d' % (h, n) for h, n in sorted(hosts.items(), key=lambda x: -x[1]))
    open(REPORT, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    return len(gone) + len(moved) + len(changed)


if __name__ == '__main__':
    main()
