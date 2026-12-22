#!/usr/bin/env python3
"""Print events and the links between them:  python3 tools/show.py "Title one" "Title two" """
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import load
E = {e['title']: e for e in load('events.json')}
T = set(sys.argv[1:])
for t in sys.argv[1:]:
    e = E.get(t)
    if not e: print('MISSING', t); continue
    print(f"[{e['lane']} {e['type']} {e['start']}..{e['end']} {e['certainty']}] {t} | {e['date']}\n   {e['text']}\n   basis: {e['basis']} refs {e['refs']}")
print('--links--')
for l in load('links.json'):
    if l['from'] in T and l['to'] in T: print(l['from'], '->', l['to'], '|', l['grade'], '|', l['note'][:300])
