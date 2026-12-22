#!/usr/bin/env python3
"""Merge a research batch into data/.

    python3 tools/add.py batch.py [--dry]

A batch is a Python file that defines B, a dict with any of:
  refs    {key: dict(cit, url, kind, src, abstract)}
  events  [dict(lane, type, s, e, c, title, date, d, b, refs, art?, kind,
                src=[[refkey, verdict, note]], place?, queries?)]
          place = dict(coords=[lat, lon], src=url, label=..., area=km?)
  links   [[from, to, note, grade, [refs]]]
  threads [[name, [titles], category]]
  people  [dict(lane, name, born, died, born_text, died_text, text, refs,
                src=[[refkey, verdict, note]], events=[titles], queries?)]
  fixes   [dict(t=title, rep=[(old, new)], refs=[...], src=[[k, v, n]], note=...)]
Nothing is written unless the whole batch is consistent. Run tools/build.py afterwards.
"""
import json, os, sys, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import ROOT, load, slug, validate

def dump_lines(name, items, obj=False):
    p = os.path.join(ROOT, 'data', name)
    d = lambda v: json.dumps(v, ensure_ascii=False)
    with open(p, 'w', encoding='utf-8') as f:
        if obj:
            f.write('{\n' + ',\n'.join(d(k) + ': ' + d(v) for k, v in items.items()) + '\n}\n')
        else:
            f.write('[\n' + ',\n'.join(d(v) for v in items) + '\n]\n')

def main():
    path = [a for a in sys.argv[1:] if not a.startswith('--')][0]
    dry = '--dry' in sys.argv
    ns = {}; exec(open(path, encoding='utf-8').read(), ns); B = ns['B']
    today = datetime.date.today().isoformat()
    refs, events, links = load('refs.json'), load('events.json'), load('links.json')
    threads, lore, periods = load('threads.json'), load('lore.json'), load('periods.json')
    places, trails, people = load('places.json'), load('trails.json'), load('people.json', [])
    T = {e['title'] for e in events}
    for k, r in B.get('refs', {}).items():
        assert k not in refs, ('ref exists', k)
        d = dict(cit=r['cit'], url=r['url'], status='checked', kind=r['kind'], checked=today[:7])
        if r.get('src'): d['abstract_source'] = r['src']
        if r.get('abstract'): d['abstract'] = r['abstract']
        refs[k] = d
    for e in B.get('events', []):
        assert e['title'] not in T, ('title exists', e['title'])
        for k, v, n in e['src']:
            assert k in e['refs'], (e['title'], 'check row for a ref the event does not cite', k)
        d = dict(title=e['title'], lane=e['lane'], type=e['type'], kind=e['kind'], start=e['s'], end=e['e'],
                 certainty=e['c'], date=e['date'], text=e['d'], basis=e['b'], refs=e['refs'])
        if e.get('art'): d['art'] = e['art']
        d['checks'] = [list(r) for r in e['src']]
        events.append(d); T.add(e['title'])
        p = e.get('place')
        if p:
            area = p.get('area', 0) or 0
            places[slug(e['title'])] = [p['coords'][0], p['coords'][1], 'area' if area else 'site', area, p.get('label', p.get('name')), p['src']]
        trails[e['title']] = [
            dict(date=today, kind='search', text='Researched and added as a step in a new thread; sources found and read for each statement.', queries=e.get('queries', []), refs=e['refs']),
            dict(date=today, kind='source', text='Each source checked against the wording; the notes say what it supports.' + (' Place: ' + p.get('label', '') + '.' if p else ' No single place is mapped.'))]
    pairs = {(l['from'], l['to']) for l in links}
    for l in B.get('links', []):
        if (l[0], l[1]) in pairs or (l[1], l[0]) in pairs:
            print('skip existing link', l[:2]); continue
        links.append({'from': l[0], 'to': l[1], 'note': l[2], 'grade': l[3], 'refs': l[4]}); pairs.add((l[0], l[1]))
    for t in B.get('threads', []):
        threads.append(dict(name=t[0], category=t[2], steps=t[1]))
    names = {p['name'] for p in people}
    for p in B.get('people', []):
        assert p['name'] not in names and p['name'] not in T, ('person exists', p['name'])
        for t in p.get('events', []): assert t in T, (p['name'], 'unknown event', t)
        people.append(dict(name=p['name'], lane=p['lane'], born=p['born'], died=p['died'], born_text=p['born_text'],
                           died_text=p['died_text'], text=p['text'], refs=p['refs'], checks=[list(r) for r in p['src']], events=p.get('events', [])))
        trails[p['name']] = [dict(date=today, kind='search', text='Researched and added as a lifeline; dates and each statement read in the sources listed.', queries=p.get('queries', []), refs=p['refs'])]
    E = {e['title']: e for e in events}
    for fx in B.get('fixes', []):
        e = E[fx['t']]
        for old, new in fx.get('rep', []):
            assert e['text'].count(old) == 1, ('text not found once', fx['t'], old)
            e['text'] = e['text'].replace(old, new)
        for k in fx.get('refs', []):
            if k not in e['refs']: e['refs'].append(k)
        for row in fx.get('src', []):
            e['checks'] = [r for r in e['checks'] if r[0] != row[0]] + [list(row)]
        trails.setdefault(fx['t'], []).append(dict(date=today, kind='source', text='Accuracy pass: ' + fx['note']))
    errs, unused = validate(refs, events, links, threads, lore, periods, places, people)
    for k in unused:
        if k in B.get('refs', {}): errs.append('new reference is never cited: ' + k)
    if errs:
        print('\n'.join('ERROR ' + x for x in errs)); sys.exit(1)
    print('batch ok:', {k: len(v) for k, v in B.items()})
    if dry: return
    dump_lines('refs.json', refs, True); dump_lines('events.json', events); dump_lines('links.json', links)
    dump_lines('threads.json', threads); dump_lines('trails.json', trails, True)
    if people: dump_lines('people.json', people)
    json.dump(places, open(os.path.join(ROOT, 'data', 'places.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    meta = load('meta.json', {}); meta['ledger_date'] = today
    json.dump(meta, open(os.path.join(ROOT, 'data', 'meta.json'), 'w'))
    print('merged into data/')

if __name__ == '__main__':
    main()
