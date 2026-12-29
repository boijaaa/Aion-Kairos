"""Independent proof checker. No controller, learned templates or EE enumeration.
Run python -B verify.py results to check all exported proofs from scratch.
"""
import argparse,ast,json,sys
from pathlib import Path
import distance
from solver import runner
from task import preamble,atoms,valid,physical

def check(condition,message):
    if not condition: raise ValueError(message)

def evaluate(expr):
    """Reconstruct the 256-bit truth table, an SMT expression and tree cost."""
    def visit(node,terms):
        if isinstance(node,ast.Name) and node.id in ['x'+str(i) for i in range(len(terms))]:
            idx=int(node.id[1:])
            return sum(1<<q for q in range(256) if q&(1<<idx)),0,terms[idx]
        if isinstance(node,ast.BinOp) and type(node.op) in (ast.BitAnd,ast.BitOr):
            x,g,a=visit(node.left,terms)
            y,f,b=visit(node.right,terms)
            if type(node.op)==ast.BitAnd: return x&y,g+f+1,f'(and {a} {b})'
            return x|y,g+f+1,f'(or {a} {b})'
        raise ValueError('invalid expression')
    return lambda terms:visit(ast.parse(expr,mode='eval').body,terms)

def witness(row,mode,order):
    h=tuple(row['h'])
    k,j=row['k'],row['j']
    check(len(h)==4 and min(h)>=0 and 1<=k<=sum(h)//3 and j>=1 and valid(mode,h,k),'domain')
    # Independently re-evaluate the comparison codes and truth for these witnesses.
    a,b,c=sorted(h[1:])
    vals=[3*k-a-b-c,a-k,b-k,c-k]
    q=0
    for i,feat in enumerate(order):
        if feat is None: continue
        val=vals[feat//2]
        if feat%2: val=-val
        if val>=j: q+=2**i
    d,*rests=physical(h,k)
    c=min(rests)
    check((row['code'],row['bit'],row['D'],row['C'])==(q,int(c>=d+j),d,c),'invalid observation')
    return q,int(c>=d+j)

def verify_one(run,solve):
    mode,order=run['mode'],run['order']
    check(len(order)==8 and all(i in range(8) or i is None for i in order),'alphabet')
    obs={}
    for r in run['observations']:
        q,v=witness(r,mode,order)
        check(q not in obs,'duplicated question')
        obs[q]=v
    if run['status']=='collision':
        cl=next(e for e in run['records'] if e['action']=='collision')
        q,y=witness(cl['first'],mode,order)
        p,z=witness(cl['second'],mode,order)
        check(q==p and y!=z,'false collision')
        return 'incompatible'
    def bound(evidence,seen):
        keys=set()
        for idx,(p,q) in evidence.items():
            b=int(idx)
            check(b not in keys and 0<=b<8,'bit index')
            check(p^q==1<<b and seen[p]==1 and seen[q]==0,'invalid witness')
            keys.add(b)
        return max(0,len(keys)-1)
    seen={}
    active=run['start']
    for event in run['records']:
        op=event['action']
        if op in ['split','counterexample','neighbor']:
            q=event['code']
            check(q not in seen and event['bit']==obs[q],'wrong chronology')
            seen[q]=obs[q]
        if op=='raise_from_witnesses':
            check(active==event['old']<event['new']==bound(event['witnesses'],seen),'unjustified growth')
            active=event['new']
    check(seen==obs,'missing events')
    if run['status'] not in ('proved_minimal','proved_only','unverified'):
        return 'no_claim'
    cand=run['candidate']
    col,gates,expr=evaluate(cand['expression'])(atoms(order))
    check(col==int(cand['column'],16) and gates==cand['gates']<=active,'formula')
    check(all(((col>>q)&1)==v for q,v in obs.items()),'formula contradicts data')
    result=solve(preamble(mode)+f'(assert (distinct goal {expr}))\n(check-sat)\n')
    if run['status']=='unverified': return 'unchecked_'+result
    check(result=='unsat','counterexample to selected formula')
    lower=bound(run['evidence'],obs)
    check(lower==run['lower'] and lower<=gates,'lower bound')
    if run['status']=='proved_minimal': check(lower==gates,'minimality')
    return 'minimal' if lower==gates else 'correct'

def main():
    p=argparse.ArgumentParser()
    p.add_argument('folder',nargs='?',type=Path,default=Path(__file__).resolve().parent/'results')
    o=p.parse_args().folder
    solve=runner()
    check(solve(distance.goal_query())=='unsat','goal')
    for mask in distance.MASKS:
        check(solve(distance.bellman_query(mask))=='unsat',mask)
    from collections import Counter
    data=json.loads((o/'traces.json').read_text(encoding='utf8'))
    results=Counter()
    for key,r in data.items():
        v=verify_one(r,solve)
        check(v==r['checked'],key)
        results[v]+=1
    print('Verified',len(data),'runs:',dict(results))
if __name__=='__main__': main()
