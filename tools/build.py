#!/usr/bin/env python3
"""Build the site from data/ and src/.

    python3 tools/build.py          validate the data and write site/
    python3 tools/build.py --check  validate only; exit 1 on any problem

Inputs
    data/events.json   one event per line
    data/links.json    connections between events
    data/threads.json  named paths through the events
    data/refs.json     every source, with what was read from it
    data/lore.json     stories, legends and quotes attached to events
    data/periods.json  period ribbons per lane
    data/places.json   map coordinates per event
    data/trails.json   the research log per event
    data/people.json   lifelines of notable people (optional)
    data/start.json    the "start here" set (optional)
    src/index.html     the timeline page, with /*@@NAME@@*/ markers
    src/sources.html   the source ledger page

Outputs (never edit these by hand)
    site/index.html, site/sources.html, site/places.json, site/kinds.json
"""
import json, os, re, sys, unicodedata

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
LANES = ['global', 'wasia', 'nile', 'eur', 'steppe', 'namer', 'sasia', 'easia', 'africa', 'meso', 'andes', 'seasia', 'oceania']
KINDS = {'eruption', 'quake', 'flood', 'drought', 'famine', 'disease', 'climate', 'ecology', 'realm', 'city', 'war',
         'collapse', 'revolution', 'law', 'atrocity', 'displacement', 'slavery', 'migration', 'voyage', 'trade',
         'farming', 'invention', 'writing', 'monument', 'art', 'food', 'religion', 'learning'}


def slug(t):
    t = unicodedata.normalize('NFD', t)
    t = ''.join(c for c in t if unicodedata.category(c) != 'Mn').lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')


def load(name, default=None):
    p = os.path.join(ROOT, 'data', name)
    if not os.path.exists(p):
        return default
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def js(x):
    return json.dumps(x, ensure_ascii=False)


def validate(refs, events, links, threads, lore, periods, places, people):
    errs = []
    def need(ok, *msg):
        if not ok:
            errs.append(' '.join(str(m) for m in msg))
    titles = [e['title'] for e in events]
    T = set(titles)
    need(len(T) == len(titles), 'duplicate event titles', [t for t in T if titles.count(t) > 1])
    slugs = {}
    for e in events:
        t = e['title']
        need(slugs.setdefault(slug(t), t) == t, 'two titles share a slug', t)
        need(e['lane'] in LANES, t, 'lane', e['lane'])
        need(e['type'] in ('state', 'tech', 'ideas', 'env'), t, 'type', e['type'])
        need(e['kind'] in KINDS, t, 'kind', e['kind'])
        need(e['certainty'] in ('A', 'B', 'C'), t, 'certainty')
        need(isinstance(e['start'], (int, float)) and (e['end'] is None or e['end'] >= e['start']), t, 'years')
        need(e['refs'], t, 'has no references')
        for k in e['refs']:
            need(k in refs, t, 'unknown ref', k)
        for row in e['checks']:
            need(len(row) == 3 and row[0] in refs and row[1] in ('s', 'p', 'u', 'f', ''), t, 'bad check row', row[:2])
    pairs = set()
    for l in links:
        a, b = l['from'], l['to']
        need(a in T and b in T, 'link endpoint missing', a, '->', b)
        need(l['grade'] in ('D', 'P', 'S', 'X'), 'link grade', a, b)
        need((a, b) not in pairs and (b, a) not in pairs, 'duplicate link', a, b)
        pairs.add((a, b))
        for k in l['refs']:
            need(k in refs, 'link ref unknown', a, b, k)
    names = set()
    for t in threads:
        need(t['name'] not in names, 'duplicate thread', t['name'])
        names.add(t['name'])
        for s in t['steps']:
            need(s in T, t['name'], 'step missing', s)
        for x, y in zip(t['steps'], t['steps'][1:]):
            need((x, y) in pairs or (y, x) in pairs, t['name'], 'no link between', x, 'and', y)
    for t, items in lore.items():
        need(t in T, 'lore for unknown event', t)
        for it in items:
            for k in it[2]:
                need(k in refs, 'lore ref unknown', t, k)
    for lane, ks in periods['sources'].items():
        for k in ks:
            need(k in refs, 'period ref unknown', lane, k)
    for k in places:
        need(k.startswith('_') or k in slugs, 'place for unknown event', k)
    for k, r in refs.items():
        need(r['status'] in ('checked', 'located'), 'ref status', k)
        need(re.match(r'^[A-Za-z0-9_]+$', k), 'ref key', k)
    for p in people or []:
        need(p['lane'] in LANES, p['name'], 'lane')
        need(p['refs'], p['name'], 'has no references')
        for k in p['refs']:
            need(k in refs, p['name'], 'unknown ref', k)
        need(p['died'] is None or p['died'] >= p['born'], p['name'], 'years')
    used = {k for e in events for k in e['refs']} | {k for l in links for k in l['refs']} | \
           {k for v in lore.values() for it in v for k in it[2]} | {k for v in periods['sources'].values() for k in v} | \
           {k for p in (people or []) for k in p['refs']}
    unused = [k for k in refs if k not in used]
    return errs, unused


def ledger(refs, events, links, lore, trails, people, today):
    """The source ledger shown on sources.html, derived from the data."""
    S = {k: dict(key=k, citation=r['cit'], url=r['url'], kind=r['kind'], exists=r['status'],
                 abstract_source=r.get('abstract_source', ''), abstract=r.get('abstract', ''),
                 checked=r.get('checked', ''), cites=[]) for k, r in refs.items()}
    entries = []
    for e in events:
        rows = {r[0]: r for r in e['checks']}
        keys = e['refs']
        for k in e['refs']:
            v = rows.get(k, [k, '', ''])
            S[k]['cites'].append(dict(type='event', entry=e['title'], date=e['date'], verdict=v[1], note=v[2]))
        entries.append(dict(title=e['title'], date=e['date'],
                            refs=[dict(key=k, exists=S[k]['exists'], verdict=rows.get(k, [k, '', ''])[1],
                                       note=rows.get(k, [k, '', ''])[2]) for k in keys],
                            trail=trails.get(e['title'], [])))
    for p in people or []:
        rows = {r[0]: r for r in p.get('checks', [])}
        date = '%s–%s' % (p['born_text'], p['died_text'])
        for k in p['refs']:
            v = rows.get(k, [k, '', ''])
            S[k]['cites'].append(dict(type='person', entry=p['name'], date=date, verdict=v[1], note=v[2]))
        entries.append(dict(title=p['name'], date=date,
                            refs=[dict(key=k, exists=S[k]['exists'], verdict=rows.get(k, [k, '', ''])[1],
                                       note=rows.get(k, [k, '', ''])[2]) for k in p['refs']],
                            trail=trails.get(p['name'], [])))
    known = {e['title'] for e in entries}
    for t, tr in trails.items():
        if t not in known:
            entries.append(dict(title=t, date='', refs=[], trail=tr))
    for l in links:
        rows = {r[0]: r for r in l.get('checks', [])}
        for k in l['refs']:
            v = rows.get(k, [k, '', ''])
            S[k]['cites'].append(dict(type='link', entry='%s → %s' % (l['from'], l['to']), date='', verdict=v[1], note=v[2]))
    for t, items in lore.items():
        for it in items:
            for k in it[2]:
                S[k]['cites'].append(dict(type='lore', entry='%s (%s)' % (t, it[0]), date='', verdict='', note=''))
    return dict(generated=today, sources=list(S.values()), entries=entries)


def main():
    check_only = '--check' in sys.argv
    refs, events, links = load('refs.json'), load('events.json'), load('links.json')
    threads, lore, periods = load('threads.json'), load('lore.json'), load('periods.json')
    places, trails = load('places.json'), load('trails.json')
    people, start = load('people.json', []), load('start.json', [])
    meta = load('meta.json', {})
    errs, unused = validate(refs, events, links, threads, lore, periods, places, people)
    tn = {t['name'] for t in threads}
    for s in start:
        if s['thread'] not in tn:
            errs.append('start.json names an unknown thread: ' + s['thread'])
    for k in unused:
        print('note: reference is not cited anywhere:', k)
    if errs:
        print('\n'.join('ERROR ' + e for e in errs))
        print(len(errs), 'problems; nothing written')
        sys.exit(1)
    print('ok: %d events, %d links, %d threads, %d references, %d people' % (len(events), len(links), len(threads), len(refs), len(people)))
    if check_only:
        return

    def rows(items):
        return '[\n' + ',\n'.join(js(x) for x in items) + '\n];'
    def obj(items):
        return '{\n' + ',\n'.join(js(k) + ':' + js(v) for k, v in items) + '\n};'
    blocks = {
        'REFS': 'const REFS=' + obj((k, [r['cit'], r['url'], 1 if r['status'] == 'checked' else 2]) for k, r in refs.items()),
        'EV': 'const EV=' + rows([e['lane'], e['type'], e['start'], e['end'], e['certainty'], e['title'], e['date'],
                                  e['text'], e['basis'], e['refs']] + ([e['art']] if e.get('art') else []) for e in events),
        'PERIODS': 'const PERIODS=' + obj(periods['periods'].items()),
        'PSRC': 'const PSRC=' + js(periods['sources']) + ';',
        'LINKS': 'const LINKS=' + rows([l['from'], l['to'], l['note'], l['grade'], l['refs']] for l in links),
        'LORE': 'const LORE=' + obj(lore.items()),
        'SRC': 'const SRC=' + obj((e['title'], e['checks']) for e in events),
        'THREADS': 'const THREADS=[\n' + ',\n'.join(' ' + js([t['name'], t['steps'], t['category']]) for t in threads) + '];',
        'PEOPLE': 'const PEOPLE=' + rows([p['lane'], p['born'], p['died'], p['name'], p['born_text'] + '–' + p['died_text'],
                                          p['text'], p['refs'], p.get('checks', []), p.get('events', [])] for p in people),
        'START': 'const START=' + js(start) + ';',
    }
    html = open(os.path.join(ROOT, 'src', 'index.html'), encoding='utf-8').read()
    for name, text in blocks.items():
        mark = '/*@@%s@@*/' % name
        if name in ('PEOPLE', 'START') and mark not in html:
            continue
        assert html.count(mark) == 1, ('marker', name, html.count(mark))
        html = html.replace(mark, text)
    assert '/*@@' not in html
    today = meta.get('ledger_date', '')
    L = ledger(refs, events, links, lore, trails, people, today)
    src = open(os.path.join(ROOT, 'src', 'sources.html'), encoding='utf-8').read()
    assert src.count('/*@@LEDGER@@*/') == 1
    src = src.replace('/*@@LEDGER@@*/', json.dumps(L, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'))
    site = os.path.join(ROOT, 'site')
    open(os.path.join(site, 'index.html'), 'w', encoding='utf-8').write(html)
    open(os.path.join(site, 'sources.html'), 'w', encoding='utf-8').write(src)
    json.dump(places, open(os.path.join(site, 'places.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    json.dump({slug(e['title']): e['kind'] for e in events}, open(os.path.join(site, 'kinds.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    print('written to site/')


if __name__ == '__main__':
    main()
