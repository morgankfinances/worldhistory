"""Apply research batches b01..b14 to the timeline files.
Usage: python3 apply.py [--dry]
Backs up originals to tools/research/backup_pre_apply/ on first run."""
import json, re, os, sys, glob, shutil, unicodedata

T = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'site'))
R = os.path.dirname(os.path.abspath(__file__))
TODAY = '2026-12-09'
DRY = '--dry' in sys.argv

bk = R + '/backup_pre_apply'
if not os.path.exists(bk):
    os.makedirs(bk)
    for f in ['index.html', 'sources.html', 'places.json', 'kinds.json']:
        shutil.copy(f'{T}/{f}', bk)
# always start from the backup so the script is re-runnable
idx = open(f'{bk}/index.html').read()
srcs = open(f'{bk}/sources.html').read()
places = json.load(open(f'{bk}/places.json'))
kinds = json.load(open(f'{bk}/kinds.json'))

# coordinates for places in b01-b05 that were left for lookup (all from the Wikipedia article named)
W = 'https://en.wikipedia.org/wiki/'
COORDS = {
 'Byblos': ([34.12361, 35.65194], W + 'Byblos'),
 'Sicily': ([37.5, 14.0], W + 'Sicily'),
 'Mohács': ([45.99593, 18.67985], W + 'Moh%C3%A1cs'),
 'Sremski Karlovci': ([45.20278, 19.93361], W + 'Sremski_Karlovci'),
 'Gülhane Park': ([41.0127, 28.9805], W + 'G%C3%BClhane_Park'),
 'Córdoba, Spain': ([37.89, -4.78], W + 'C%C3%B3rdoba,_Spain'),
 'Toledo, Spain': ([39.85667, -4.02444], W + 'Toledo,_Spain'),
 'Alhambra': ([37.1775, -3.59], W + 'Alhambra'),
 'Valencia': ([39.47, -0.37639], W + 'Valencia'),
 'Nuuk': ([64.17667, -51.73611], W + 'Nuuk'),
 'Iqaluit': ([63.74944, -68.52167], W + 'Iqaluit'),
 'Kos': ([36.85, 27.233], W + 'Kos'),
 'Rome': ([41.89333, 12.48278], W + 'Rome'),
 'University of Padua': ([45.40667, 11.8775], W + 'University_of_Padua'),
 "St Bartholomew's Hospital": ([51.50722, -0.1275], W + 'London'),
 'Glasgow Royal Infirmary': ([55.8644611, -4.2341778], W + 'Glasgow_Royal_Infirmary'),
}

def slug(t):
    t = unicodedata.normalize('NFD', t)
    t = ''.join(c for c in t if unicodedata.category(c) != 'Mn').lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')

def block(name, end):
    a = idx.index(name); b = idx.index(end, a)
    return a, b

# ---- load batches
batches = []
for f in sorted(glob.glob(R + '/b[0-9][0-9]_*.py')):
    ns = {}; exec(open(f).read(), ns); batches.append((os.path.basename(f), ns['B']))

a, b = block('const REFS=', '\n};')
existing_refs = set(re.findall(r'^([A-Za-z0-9_]+):\[', idx[a:b], re.M))
a, b = block('const EV=', '\n];')
existing_titles = set()
for line in idx[a:b].split('\n')[1:]:
    line = line.rstrip(',')
    if line.startswith('['):
        existing_titles.add(json.loads(line)[5])
a, b = block('const LINKS=', '\n];')
existing_links = set()
for line in idx[a:b].split('\n')[1:]:
    line = line.rstrip(',')
    if line.startswith('['):
        l = json.loads(line); existing_links.add((l[0], l[1]))
a, b = block('const THREADS=', ']];')
existing_threads = set(re.findall(r'^\s*\["([^"]+)", \[', idx[a:b], re.M))

new_refs, new_events, new_links, new_threads = {}, [], [], []
for fn, B in batches:
    for k, r in B['refs'].items():
        assert k not in existing_refs, (fn, 'ref exists', k)
        assert k not in new_refs, (fn, 'dup ref', k)
        new_refs[k] = r
    for e in B['events']:
        assert e['title'] not in existing_titles, (fn, 'title exists', e['title'])
        assert e['title'] not in [x['title'] for x in new_events], (fn, 'dup title', e['title'])
        e['_batch'] = fn; new_events.append(e)
    new_links += [(fn, l) for l in B['links']]
    new_threads += [(fn, t) for t in B['threads']]

all_titles = existing_titles | {e['title'] for e in new_events}
all_refs = existing_refs | set(new_refs)
for e in new_events:
    for k in e['refs']:
        assert k in all_refs, (e['title'], 'missing ref', k)
    for k, v, n in e['src']:
        assert k in e['refs'] and v in 'spuf', (e['title'], k, v)
    assert e['kind'] in {'eruption','quake','flood','drought','famine','disease','climate','ecology','realm','city','war','collapse','revolution','law','atrocity','displacement','slavery','migration','voyage','trade','farming','invention','writing','monument','art','food','religion','learning'}, (e['title'], e['kind'])
    assert e['c'] in 'ABC' and e['type'] in ('state','tech','ideas','env'), e['title']
link_pairs = set(existing_links)
keep = []
for fn, l in new_links:
    if (l[0], l[1]) in link_pairs or (l[1], l[0]) in link_pairs:
        print('skip existing link', fn, l[:2]); continue
    keep.append((fn, l))
    assert l[0] in all_titles and l[1] in all_titles, (fn, 'link endpoint', l[:2])
    assert l[3] in 'DPSX', (fn, l)
    for k in l[4]: assert k in all_refs, (fn, 'link ref', k)
    link_pairs.add((l[0], l[1]))
new_links = keep
used = {k for e in new_events for k in e['refs']} | {k for _, l in new_links for k in l[4]}
for k in list(new_refs):
    if k not in used:
        print('drop unused ref', k); del new_refs[k]
for fn, t in new_threads:
    assert t[0] not in existing_threads, (fn, 'thread exists', t[0])
    for s_ in t[1]: assert s_ in all_titles, (fn, t[0], 'step missing', s_)
    for x, y in zip(t[1], t[1][1:]):
        assert (x, y) in link_pairs or (y, x) in link_pairs, (fn, t[0], 'no link', x, y)

# ---- index.html
def js(x): return json.dumps(x, ensure_ascii=False)
def insert_before(name, end, text):
    global idx
    a, b = block(name, end)
    idx = idx[:b] + text + idx[b:]

insert_before('const REFS=', '\n};', ''.join(',\n%s:%s' % (k, js([r['cit'], r['url'], 1])) for k, r in new_refs.items()))
ev_lines = []
for e in new_events:
    arr = [e['lane'], e['type'], e['s'], e['e'], e['c'], e['title'], e['date'], e['d'], e['b'], e['refs']]
    if e.get('art'): arr.append(e['art'])
    ev_lines.append(js(arr))
insert_before('const EV=', '\n];', ''.join(',\n' + l for l in ev_lines))
insert_before('const SRC=', '\n};', ''.join(',\n%s:%s' % (js(e['title']), js([[k, v, n] for k, v, n in e['src']])) for e in new_events))
insert_before('const LINKS=', '\n];', ''.join(',\n' + js(l) for _, l in new_links))
a, b = block('const THREADS=', ']];')
idx = idx[:b] + ']' + ''.join(',\n ' + js(t) for _, t in new_threads)[0:] + ']' + idx[b+2:]


# ---- accuracy fixes to existing entries (fx*.py files, each defining FIX = [...])
fixes = []
for f in sorted(glob.glob(R + '/fx[0-9][0-9]_*.py')):
    ns = {}; exec(open(f).read(), ns); fixes += ns['FIX']
fix_refs = {}
for fx in fixes:
    for k, r in fx.get('newrefs', {}).items():
        assert k not in existing_refs and k not in new_refs and k not in fix_refs, ('dup fix ref', k)
        fix_refs[k] = r
if fix_refs:
    insert_before('const REFS=', '\n};', ''.join(',\n%s:%s' % (k, js([r['cit'], r['url'], 1])) for k, r in fix_refs.items()))
for fx in fixes:
    t = fx['t']
    a, b = block('const EV=', '\n];')
    seg = idx[a:b]
    lines = seg.split('\n')
    hit = [i for i, L in enumerate(lines) if L.startswith('[') and (', %s, ' % js(t) in L or ',%s,' % js(t) in L)]
    assert len(hit) == 1, ('fix: event not found once', t, len(hit))
    L = lines[hit[0]]; comma = L.endswith(',')
    arr = json.loads(L.rstrip(','))
    for old, new in fx.get('rep', []):
        assert arr[7].count(old) == 1, ('fix: text not found once', t, old)
        arr[7] = arr[7].replace(old, new)
    for k in fx.get('refs', []):
        assert k in existing_refs or k in fix_refs, ('fix: unknown ref', k)
        if k not in arr[9]: arr[9].append(k)
    lines[hit[0]] = json.dumps(arr, ensure_ascii=False, separators=(', ', ': ')) + (',' if comma else '')
    idx = idx[:a] + '\n'.join(lines) + idx[b:]
    # SRC
    a, b = block('const SRC=', '\n};')
    seg = idx[a:b]; key = js(t) + ':'
    i = seg.index('\n' + key) + 1; j = seg.index('\n', i)
    L = seg[i:j]; comma = L.endswith(',')
    lst = json.loads(L[len(key):].rstrip(','))
    for k, v, n in fx.get('upd', []):
        m = [x for x in lst if x[0] == k]; assert m, ('fix: no SRC row', t, k)
        m[0][1], m[0][2] = v, n
    for row in fx.get('src', []):
        lst.append(row)
    L = key + json.dumps(lst, ensure_ascii=False) + (',' if comma else '')
    idx = idx[:a] + seg[:i] + L + seg[j:] + idx[b:]
# ---- link fixes (FIXL lists in the same fx files)
fixl = []
for f in sorted(glob.glob(R + '/fx[0-9][0-9]_*.py')):
    ns = {}; exec(open(f).read(), ns); fixl += ns.get('FIXL', [])
fixl_refs = {}
for fx in fixl:
    for k, r in fx.get('newrefs', {}).items():
        assert k not in existing_refs and k not in new_refs and k not in fix_refs and k not in fixl_refs, ('dup fixl ref', k)
        fixl_refs[k] = r
if fixl_refs:
    insert_before('const REFS=', '\n};', ''.join(',\n%s:%s' % (k, js([r['cit'], r['url'], 1])) for k, r in fixl_refs.items()))
    fix_refs.update(fixl_refs)
for fx in fixl:
    a, b = block('const LINKS=', '\n];')
    lines = idx[a:b].split('\n')
    hit = [i for i, L in enumerate(lines) if L.startswith('[') and L.rstrip(',').startswith(('[%s, %s,' % (js(fx['a']), js(fx['b'])), '[%s,%s,' % (js(fx['a']), js(fx['b']))))]
    assert len(hit) == 1, ('fixl: link not found once', fx['a'], fx['b'], len(hit))
    L = lines[hit[0]]; comma = L.endswith(',')
    arr = json.loads(L.rstrip(','))
    for old, new in fx.get('rep', []):
        assert arr[2].count(old) == 1, ('fixl: text not found once', fx['a'], old)
        arr[2] = arr[2].replace(old, new)
    for k in fx.get('refs', []):
        if k not in arr[4]: arr[4].append(k)
    if fx.get('grade'): arr[3] = fx['grade']
    lines[hit[0]] = json.dumps(arr, ensure_ascii=False, separators=(', ', ': ')) + (',' if comma else '')
    idx = idx[:a] + '\n'.join(lines) + idx[b:]
print('fixes', len(fixes), 'link fixes', len(fixl), 'fix refs', len(fix_refs))

# ---- places / kinds
for e in new_events:
    sl = slug(e['title'])
    kinds[sl] = e['kind']
    p = e.get('place')
    if not p: continue
    if p.get('coords'):
        c, src = p['coords'], p['src']
    else:
        c, src = COORDS[p['q']]
    area = p.get('area', 0) or 0
    places[sl] = [c[0], c[1], 'area' if area else 'site', area, p.get('label', p['name']), src]

# ---- sources.html
i0 = srcs.index('<script id="data" type="application/json">') + len('<script id="data" type="application/json">')
i1 = srcs.index('</script>', i0)
D = json.loads(srcs[i0:i1])
D['generated'] = TODAY
bykey = {x['key']: x for x in D['sources']}
for k, r in new_refs.items():
    rec = dict(key=k, citation=r['cit'], url=r['url'], kind=r['kind'], exists='checked',
               abstract_source=r['src'], abstract=r['abstract'], checked='2026-12', cites=[])
    D['sources'].append(rec); bykey[k] = rec
for e in new_events:
    notes = {k: (v, n) for k, v, n in e['src']}
    for k in e['refs']:
        v, n = notes.get(k, ('', ''))
        bykey[k]['cites'].append(dict(type='event', entry=e['title'], date=e['date'], verdict=v, note=n))
    D['entries'].append(dict(title=e['title'], date=e['date'],
        refs=[dict(key=k, exists=bykey[k]['exists'], verdict=notes.get(k, ('', ''))[0], note=notes.get(k, ('', ''))[1]) for k in e['refs']],
        trail=[dict(date=TODAY, kind='search', text='Researched and added as a step in a new thread; sources found and read for each statement.', queries=e.get('queries', []), refs=e['refs']),
               dict(date=TODAY, kind='source', text='Each source checked against the wording; the notes say what it supports.' + (' Place: ' + (e['place'] or {}).get('label', '') + '.' if e.get('place') else ' No single place is mapped.'))]))
for fn, l in new_links:
    for k in l[4]:
        bykey[k]['cites'].append(dict(type='link', entry=f'{l[0]} → {l[1]}', date='', verdict='', note=''))

for k, r in fix_refs.items():
    rec = dict(key=k, citation=r['cit'], url=r['url'], kind=r['kind'], exists='checked',
               abstract_source=r['src'], abstract=r['abstract'], checked='2026-12', cites=[])
    D['sources'].append(rec); bykey[k] = rec
ent_by = {e['title']: e for e in D['entries']}
for fx in fixl:
    for k in fx.get('refs', []):
        bykey[k]['cites'].append(dict(type='link', entry=f"{fx['a']} → {fx['b']}", date='', verdict='s', note=fx.get('note', '')))
for fx in fixes:
    t = fx['t']; E = ent_by[t]
    for k, v, n in fx.get('upd', []):
        for c in bykey[k]['cites']:
            if c.get('type') == 'event' and c.get('entry') == t: c['verdict'], c['note'] = v, n
        for r in E['refs']:
            if r['key'] == k: r['verdict'], r['note'] = v, n
    for k, v, n in fx.get('src', []):
        bykey[k]['cites'].append(dict(type='event', entry=t, date=E.get('date', ''), verdict=v, note=n))
        if not any(r['key'] == k for r in E['refs']):
            E['refs'].append(dict(key=k, exists=bykey[k]['exists'], verdict=v, note=n))
    E.setdefault('trail', []).append(dict(date=TODAY, kind='source', text='Accuracy pass: ' + fx['note']))
out = json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
srcs = srcs[:i0] + out + srcs[i1:]

print('refs', len(new_refs), 'events', len(new_events), 'links', len(new_links), 'threads', len(new_threads))
if not DRY:
    open(f'{T}/index.html', 'w').write(idx)
    open(f'{T}/sources.html', 'w').write(srcs)
    json.dump(places, open(f'{T}/places.json', 'w'), ensure_ascii=False, indent=0)
    json.dump(kinds, open(f'{T}/kinds.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print('written')
