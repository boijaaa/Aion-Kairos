"""Run on Python 3.10+ with only the standard library. No model calls."""
import json
from collections import Counter,defaultdict
import itertools
from design import home,write
from score import score,read
from follow import make
from rate3 import finish
from grid import grid
from adaptive import run

def verify():
    # Independent finite check via sets of all possible triggering points.
    pts=set(itertools.product(range(11),repeat=2))
    X={a:{(x,y) for x,y in pts if x>=a} for a in range(3,8)}
    Y={b:{(x,y) for x,y in pts if y>=b} for b in range(3,8)}
    worlds={**{str(('X',a,None)):p for a,p in X.items()},**{str(('Y',None,b)):p for b,p in Y.items()}}
    for a,u in X.items():
        for b,v in Y.items():
            worlds[str(('AND',a,b))]=u&v
            worlds[str(('OR',a,b))]=u|v
    assert len(worlds)==len(set(map(frozenset,worlds.values())))==60
    def split(points):
        points=tuple(points)
        return Counter(tuple(p in trigger for p in points) for trigger in worlds.values())
    assert sorted(split([(0,10),(10,0)]).values())==[5,5,25,25]
    assert sorted(split(itertools.product([0,1,9,10],repeat=2)).values())==[5,5,25,25]
    assert len(split(itertools.product(range(2,8),repeat=2)))==60
    # If m∈{3,...,6} is missing in either coordinate then adjacent thresholds collide.
    for m in range(2,8):
        for j in (0,1):
            assert len(split([p for p in itertools.product(range(2,8),repeat=2) if p[j]!=m]))<60
    history=defaultdict(list);policy_map={};first_unique={};queries=defaultdict(set)
    for row in read('adaptive_detail.csv'):
        w=row['target'];policy=row['policy']; step=int(row['t'])
        x,y=map(int,row['point'].strip('()').split(','))
        p=x,y;reply=int(row['response']);queries[policy].add(p)
        prev=history[(policy,w)]
        assert len(prev)==step-1 and p not in [q for q,_ in prev]
        key=policy,tuple(prev)
        assert policy_map.setdefault(key,p)==p  # no decisions using the hidden target
        assert int(p in worlds[w])==reply
        prev.append((p,reply))
        left=[u for u,trigger in worlds.items() if all(int(q in trigger)==a for q,a in prev)]
        assert len(left)==int(row['left']) and w in left
        assert int(len(left)==1)==int(row['unique'])
        assert int(len({u.split(',')[0] for u in left})==1)==int(row['family'])
        if len(left)==1:first_unique.setdefault((policy,w),step)
    assert len(history)==360 and all(len(t)==8 for t in history.values())
    cert={}
    for policy in sorted(queries):
        d=Counter(first_unique.get((policy,w),9) for w in worlds)
        cert[policy]={'counts_by_first_unique_step':{str(t) if t!=9 else 'not_by_8':d[t] for t in sorted(d)}}
    for p,m in [('inner',6),('outer_then_inner',7),('inner_ordered',7)]:
        assert max(first_unique[p,w] for w in worlds)==m
    # 60 worlds need ≥6 yes/no answers. After the prescribed first two queries,
    # a class of size 25 still needs ≥5 answers. These witnesses attain both bounds.
    assert 2**5<60 and 2**4<25
    assert all(2<=z<=7 for (p,w),arr in history.items() if p=='inner' for point,_ in arr[:6] for z in point)
    (home/'certificate.json').write_text(json.dumps(cert,indent=2)+'\n',encoding='utf8')
    return cert

def main():
    write();make()
    for n in range(1,4):
        for a in 'ABC':
            stem=home/f'round{n}'
            inp=json.loads((stem/f'{a}.json').read_text(encoding='utf8'))
            out=json.loads((stem/f'{a}_out.json').read_text(encoding='utf8'))
            assert set(inp)==set(out) and all(isinstance(v,str) and v for v in out.values())
    _,s,p=score();cases,f=finish();g=grid();a=run();cert=verify()
    assert [r['K'] for r in s]==[4,12,11]
    assert [r['D'] for r in s]==[18,18,18]
    assert [r['B'] for r in s]==[1,4,0]
    assert [r['K3'] for r in f]==[2,3,1] and [r['R'] for r in f]==[1,3,0]
    assert len(cases)==54 and sum(r['cases'] for r in g)==79520
    assert [r['family_count'] for r in g if r['lo']==3]==[30,844,0,4080]
    assert [r['unique_count'] for r in g if r['lo']==3]==[30,50,0,0]
    print('All checks passed. K, B, D, K3, R')
    for u,v in zip(s,f):print(u['arm'],u['K'],u['B'],u['D'],v['K3'],v['R'])
    print('Grid worlds x question-sets:',sum(r['cases'] for r in g))
    print(json.dumps(cert, indent=2))
if __name__=='__main__':main()
