"""Construct real two-rule, two-channel Aion / Epistemic identification tasks.
The learner is not told about channels, informative questions or rule IDs.
"""
from pathlib import Path
import hashlib,json
from random import Random
from vendor.aion import bits as ak
from vendor.epistemic import engine as ee
ROOT=Path(__file__).resolve().parent
def require(cond,text):
    if not cond: raise ValueError(text)

def make():
    for row in json.loads((ROOT/'sources.json').read_text(encoding='utf8')):
        require(hashlib.sha256((ROOT/row['file']).read_bytes()).hexdigest()==row['sha256'],'upstream mismatch')
    items=ee.hypotheses('')
    r=Random(61002)
    result={}
    for split,levels in [('train',{1,2,3}),('test',{4})]:
        pool=[(i,v,e,k) for i,(v,e,k) in enumerate(items) if k in levels]
        r.shuffle(pool)
        batch=[]
        for i in range(8):
            cases=[]
            for trial in range(4):
                while True:
                    pair=(pool.pop(),pool.pop())
                    diff=pair[0][1]^pair[1][1]
                    plus=[x for x in range(256) if (diff>>x)&1]
                    minus=[x for x in range(256) if not (diff>>x)&1]
                    if len(plus)>=2 and len(minus)>=31:break
                gaps=r.sample(minus,31)
                good=[*gaps[:15],r.choice(plus)]
                r.shuffle(good)
                bad=gaps[15:]
                test=r.choice([x for x in plus if x not in good])
                cases.append(dict(ids=[p[0] for p in pair],rules=[p[2] for p in pair],
                                  gates=[p[3] for p in pair],good=good,bad=bad,held=test))
            batch.append(cases)
        result[split]=batch
    return result

def terms(expr):
    import ast
    node=ast.parse(expr,mode='eval').body
    def rec(n):
        if isinstance(n,ast.Name):
            j=int(n.id[1:]);return sum(((x>>j)&1)<<x for x in range(256))
        if isinstance(n,ast.BinOp) and isinstance(n.op,(ast.BitAnd,ast.BitOr)):
            a,b=rec(n.left),rec(n.right)
            return a&b if isinstance(n.op,ast.BitAnd) else a|b
        raise ValueError(expr)
    return rec(node)

def count_pair(case,route,available):
    # Source 0/1 has 16 probe positions. Ask one question, then predict on a
    # separate input where the two possible rules are known to differ.
    v,w=map(terms,case['rules'])
    columns=(v,w)
    trial=(case['good']+case['bad']) if available==0 else (case['bad']+case['good'])
    ak.Q=range(32)
    ak.M=[((v>>x)&1)+2*((w>>x)&1) for x in trial]
    q=ak.choose(3,route,(False,False),())
    require(q//16==route,'incorrect source')
    error=0
    for truth in range(2):
        response=(columns[truth]>>trial[q])&1
        s=ak.keep(3,q,response)
        selected=next(ak.members(s))
        error+=((columns[selected]^columns[truth])>>case['held'])&1
    return error

def compile_losses(tasks):
    # Cache exact scores, so the outer experiment need not repeat identical
    # circuit evaluations for every sequence step.
    all_ids=[]
    compact={}
    raw={}
    for split,groups in tasks.items():
        scores=[]
        for group in groups:
            for c in group:
                require(c['held'] not in c['good']+c['bad'],'leaked test')
                all_ids.extend(c['ids'])
            scores.append([[sum(count_pair(c,r,t) for c in group) for t in (0,1)] for r in (0,1)])
        raw[split]=scores
        compact[split]=[sum(scores[i][(r>>i)&1][(t>>i)&1] for i in range(8))
                        for r in range(256) for t in range(256)]
        for r in range(256):
            for t in range(256):
                require(compact[split][r*256+t]==4*(r^t).bit_count(),'lookup result')
    require(len(set(all_ids))==len(all_ids),'overlap of formulas')
    return compact,raw
