"""Retrospective experiment only. No results are passed to any live solver."""
from sweep import *
def contrast(out):
    ee.LIMIT=5
    items=ee.hypotheses('')
    qsets=[tuple(transform(q,swap(*p)) for q in codes) for p in [(0,1),(4,5)]]
    possible=[sum(1<<q for q in s) for s in qsets]
    goals=[sum(1<<q for q,y in zip(s,truth) if y) for s in qsets]
    # x0/x1 inside, x4/x5 inside, x0/x1 outside, x4/x5 outside.
    response=[];total=Counter()
    raw=[json.loads(s) for s in (ROOT/'records/h2.jsonl').read_text().splitlines()]
    used={columns(encode(e))[0] for e,v in raw}
    for col,expr,k in items:
        a,b=[int(col&m==t) for m,t in zip(possible,goals)]
        total[a,b]+=1;response.append((a|(b<<1))*5)
    ak.Q=range(len(response));ak.M=response
    q=ak.choose(15,0,(True,True),[])
    answer=ak.M[q]
    col,e,k=items[q]
    assert col not in used and ak.balance(15,q)==2 and sum(total.values())==222272
    keep=ak.keep(15,q,check(e,swap(0,1)))
    assert keep==5
    doc=dict(h2_survivors=['i01','i45','e01','e45'],both_fail=total[0,0],both_pass=total[1,1],
         pass01only=total[1,0],pass45only=total[0,1],query=e,gates=k,
         forecast=[answer>>i&1 for i in range(4)],result=check(e,swap(0,1)),remaining=['i01','e01'])
    (out/'unseen.json').write_text(json.dumps(doc,indent=2)+'\n')
    print(doc)
if __name__=='__main__':contrast(ROOT/'results')
