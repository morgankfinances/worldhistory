# New threads research (2026-12-09) — batch files bNN_*.py, each defines B={refs,events,links,threads}
Done: b01 Phoenicians & Carthage (3 new), b02 Ottomans (3), b03 Al-Andalus (5), b04 Arctic (3), b05 Medicine (6 incl. Lister).
Done also: b06 Written law (4), b07 Mapping the world (5), b08 Keeping time (6), b09 Taming water (3), b10 African diaspora (2), b11 Bantu expansion (2).
Done also: b12 Indenture (1), b13 Tibet (4), b14 Southern Cone (4).
Next: apply script.
Then: apply script (index.html REFS/EV/SRC/LINKS/THREADS; sources.html sources+entries; kinds.json; places.json with coordinates looked up per place), run check3/thcheck(walk)/err/map tests, publish.
Place dicts: q = Wikipedia title to look up coordinates; coords given directly where known; area radius km.

## Accuracy fixes (fx*.py)
apply.py loads fx[0-9][0-9]_*.py after the bNN batches. Each defines FIX = [dict(t=title, rep=[(old,new)], refs=[...], newrefs={...}, src=[[key,verdict,note]], upd=[[key,verdict,note]], note=...)]. Replacements assert exactly one match. Always re-run apply.py (never hand-edit timeline/index.html), or edits are lost.
