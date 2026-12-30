import sys, csv
from pathlib import Path
sys.dont_write_bytecode = True
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'start'))
from hypotheses import T, C, X, UP, SAFE, KEYS, F, generate
from experiment import read_public
from collections import defaultdict, Counter
from functools import cache

def save(name, header, rows):
    with (ROOT/(name+'.csv')).open('w',newline='') as f:
        wr=csv.writer(f)
        wr.writerow(header.split())
        wr.writerows(rows)

def trials():
    with (ROOT/'start'/'trials.csv').open() as f:
        for r in csv.DictReader(f):
            if r['scenario']=='main' and r['model']=='search':
                w,x=map(int,(r['table'],r['start']))
                assert int(r['copies'])==C[w]
                yield w,x,int(r['key']),int(r['bird']),int(r['target'])

def can(w,x):
    return int(max(SAFE[w,y] for y in UP[x]))

@cache
def groups():
    # Experiment 02 checked equality to the simulated policy for every cell.
    policy=read_public()
    out=defaultdict(list)
    for w, row in enumerate(policy):
        for x,k in enumerate(row):
            out[x,int(k)].append(w)
    return {key:tuple(ws) for key,ws in out.items()}

def weight(ws):
    return sum(C[w] for w in ws)

def wins(x,ws):
    return tuple(sum(C[w]*int(SAFE[w,y]) for w in ws) for y in UP[x])

def best(x,ws):
    return max(wins(x,ws))

def ideal(x,ws):
    return sum(C[w]*can(w,x) for w in ws)

def show(xs):
    return ' '.join(map(str,xs))

def conflicts():
    return {key:ws for key,ws in groups().items() if best(key[0],ws)<ideal(key[0],ws)}

def part(ws,i):
    return tuple(tuple(w for w in ws if T[w][i]==v) for v in (0,1))

def value(x,ws,i):
    return sum(best(x,h) for h in part(ws,i))

def pieces(ws,qs):
    h=defaultdict(list)
    for w in ws:
        h[tuple(T[w][i] for i in qs)].append(w)
    return {k:tuple(v) for k,v in h.items()}

def joint(x,ws,qs):
    return sum(best(x,h) for h in pieces(ws,qs).values())

def noisy(x,ws,i,percent):
    # Expected weighted wins multiplied by 100, handling observation errors exactly.
    return sum(max(sum(C[w]*int(SAFE[w,y])*(100-percent if T[w][i]==r else percent)
                       for w in ws) for y in UP[x]) for r in (0,1))

menus=((5,6),(5,10),(6,9),(9,10),tuple(X))
