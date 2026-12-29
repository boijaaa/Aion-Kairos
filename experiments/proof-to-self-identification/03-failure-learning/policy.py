"""Policy induction. Reads only failures and denominators.
It has no target formulas, hypothesis engine, verifier, task names or
semantics for actions or predictor IDs. Candidate actions are opaque.
"""
from fractions import Fraction
from functools import lru_cache

def learn(X,rejected,actions,depth=3):
    # No labels for which action to use. Choose a test by the reduction
    # in end-to-end failures from trying two constant actions at the leaves.
    n=len(X)
    full=(1<<n)-1
    failed={a:sum(int((r>>a)&1)<<i for i,r in enumerate(rejected)) for a in actions}
    # Identical failure columns are indistinguishable. Preserve tie order.
    compact={}
    for a in actions: compact.setdefault(failed[a],a)
    failure_vectors=list(compact)
    @lru_cache(None)
    def opt(g):
        k=min(failure_vectors,key=lambda b:(g&b).bit_count())
        return (g&k).bit_count(),compact[k]
    partitions=[]
    already=set()
    for col,values in enumerate(zip(*X)):
        split={}
        for i,v in enumerate(values):
            split[v]=split.get(v,0)|(1<<i)
        keys=sorted(split)
        g=0
        for k,nextk in zip(keys,keys[1:]):
            g|=split[k]
            if g in already:continue
            already.add(g)
            cut=(k+nextk)/2
            partitions.append((g,col,cut))
    def build(g,remaining):
        score,act=opt(g)
        node={'n':g.bit_count(),'errors':score,'action':act}
        if remaining and score:
            rec=None
            for test,col,cut in partitions:
                l=g&test
                r=g^l
                if min(l.bit_count(),r.bit_count())<4:continue
                loss=opt(l)[0]+opt(r)[0]
                if loss>=score:continue
                item=(loss,abs(l.bit_count()-r.bit_count()),col,cut,l,r)
                if rec is None or item<rec: rec=item
            if rec:
                loss,_,col,cut,l,r=rec
                node.update(probe=col,num=cut.numerator,den=cut.denominator,
                            left=build(l,remaining-1),right=build(r,remaining-1))
        return node
    root=build(full,depth)
    return root

def predict(tree,x):
    while 'probe' in tree:
        tree=tree['left' if x[tree['probe']]*tree['den']<=tree['num'] else 'right']
    return tree['action']

def ranked_order(rejected,actions):
    # Constant policy for the first round, then retrain only on failures.
    # The result is frozen before transfer. No test-time adaptation of weights.
    todo=list(rejected)
    order=[]
    while todo:
        remaining=[a for a in actions if a not in order]
        best=min(remaining,key=lambda a:sum((r>>a)&1 for r in todo))
        rest=[r for r in todo if (r>>best)&1]
        if len(rest)==len(todo): break
        order.append(best)
        todo=rest
    return order

def profile(counts,size,level):
    if level=='flag':return [Fraction(int(c>0)) for c in counts]
    if level=='count':return [Fraction(c,size) for c in counts]
    raise ValueError(level)
