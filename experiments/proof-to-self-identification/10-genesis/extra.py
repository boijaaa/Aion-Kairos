"""A larger reference family for checking whether a contrast isolates a location."""
from sweep import *
def onechange(tree,i,j):
    hit=False
    def visit(x):
        nonlocal hit
        if type(x)==int:
            if not hit and (x==i or x==j):
                hit=True
                return P[j if x==i else i]
            return P[x]
        l=visit(x[1]);r=visit(x[2])
        return l&r if x[0]=='&' else l|r
    return visit(tree)
def more(out):
    pair=list(itertools.combinations(range(8),2))
    # A single switch can be in the producer or in the receiver. Both
    # implement the same local rewriting of the formula before evaluation.
    names=['normal']+[k+str(i)+str(j) for k in ('i','e','f','r') for i,j in pair]
    permutations=[tuple(transform(q,swap(*x)) for q in codes) for x in pair]
    @lru_cache(None)
    def mask(e):
        tree=encode(e)
        col=columns(tree)[0]
        m1=[int(all((col>>q)&1==v for q,v in zip(perm,truth))) for perm in permutations]
        m2=[ok(onechange(tree,i,j)) for i,j in pair]
        return sum(v<<k for k,v in enumerate([ok(col)]+m1+m1+m2+m2))
    details=[];rows=[]
    for file in sorted((ROOT/'records').glob('h*.jsonl')):
        a=[json.loads(line) for line in file.open()]
        name=file.stem
        ak.M=[mask(e) for e,y in a]
        N=(1<<len(names))-1
        first=next((i for i,(e,y) in enumerate(a) if y=='PASS'),len(a))
        assert first>0
        before=after=0
        for t,(e,y) in enumerate(a):
            N=ak.keep(N,t,int(y=='PASS'))
            assert N
            if t==first-1:before=N.bit_count()
            if t==first:after=N.bit_count()
            details.append(dict(run=name,seq=t,left=N.bit_count(),groups=''.join(x for x in 'niefr' if any(names[j][0]==x for j in ak.members(N)))))
        live=[names[j] for j in ak.members(N)]
        prefix=[expr for expr,v in a[1:first]]
        rows.append(dict(run=name,before_success=len(prefix),math_correct_pre=sum(check(e) for e in prefix),
              distinct256_pre=len(set(columns(encode(e))[0] for e in prefix)),
              models_after_failures=before,at_first_success=after if after else '',
              models_final=len(live),models=' '.join(live)))
        print(name,before,after,len(live),live[:12])
    write(out,'expanded.csv',rows)
    write(out,'progress.csv',details)
    a=[json.loads(line) for line in (ROOT/'records/h1.jsonl').open()]
    x,y=a[23][0],a[27][0]
    assert columns(encode(x))[0]==columns(encode(y))[0]
    assert (first_use(x),first_use(y))==(0,1)
    results=[]
    for i in range(256):
        l=calc(encode(x),i);r=calc(encode(y),i)
        assert l==r
        results.append(dict(input=i,feasible=int(i in codes),f23=l,f27=r,
                   first23=(columns(encode(x))[2]>>i)&1,first27=(columns(encode(y))[2]>>i)&1,
                   mathematical_target=truth[codes.index(i)] if i in codes else ''))
    write(out,'h1_pair.csv',results)
if __name__=='__main__':
    out=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'results'
    out.mkdir(exist_ok=True,parents=True)
    more(out)
