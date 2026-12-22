import json,re
import os
P=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','site','index.html'))
def load():
    s=open(P).read()
    i=s.index('const EV=')+9;ev=json.loads(s[i:s.index('\n];',i)+2])
    return s,ev
def show(*titles):
    s,ev=load();E={e[5]:e for e in ev}
    for t in titles:
        e=E.get(t)
        if not e: print('MISSING',t);continue
        print(f'[{e[0]} {e[1]} {e[2]}..{e[3]} {e[4]}] {t} | {e[6]}\n   {e[7]}\n   basis: {e[8]} refs {e[9]}')
def links(*titles):
    s,ev=load();a=s.index('const LINKS=');b=s.index('\n];',a)
    T=set(titles)
    for line in s[a:b].split('\n'):
        m=re.match(r'\["((?:[^"\\]|\\.)*)",\s*"((?:[^"\\]|\\.)*)"',line)
        if m and (m.group(1) in T and m.group(2) in T): print(line[:400])
if __name__=='__main__':
    import sys
    show(*sys.argv[1:]);print('--links--');links(*sys.argv[1:])
