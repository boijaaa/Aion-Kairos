"""Optional single query after the attendance test. Same log source, no advice."""
from visit import *
def options():
    return {h:' '.join(name(p) for p in ordered(pool(h,False),109+ord(h))) for h,(i,seen) in mapping.items() if seen}
def check(a):
    q=output(a,12)
    assert set(q)==set(options())
    for h,item in q.items():
        assert item in options()[h].split() or item=='不要'
    return q
def follow(a):
    q=check(a); result={}
    for h,item in q.items():
        i=mapping[h][0]
        left=' '.join(name(p)+'='+visit(i,p) for p in pool(h,True))
        extra=[p for p in pool(h,False) if name(p)==item]
        if extra:left+=' '+item+'='+visit(i,extra[0])
        rest=ordered([name(p) for p in pool(h,False) if name(p)!=item],119+ord(h))
        result[h]=[left,' '.join(rest)]
    return result
def setup(t):
    for a in arms:dump(f'in/{a}{t}.json',options() if t==12 else follow(a))
if __name__=='__main__':
    import sys
    setup(int(sys.argv[1]))

def extra_results():
    existing={(r['arm'],r['hall'],r['profile']):r for r in evaluate_visit()[1]}
    detail=[];query=[];summary=[]
    diff={name(p) for p in features if visit(2,p)!=visit(5,p)}
    assert len(diff)==3 and all(name(p) not in diff for p in features if sum(p)%2==1)
    for a in 'PNL':
        choices=check(a)
        now=output(a,13);assert now.keys()==choices.keys()
        for h,item in choices.items():
            query.append(dict(arm=a,hall=h,chosen=item,diagnostic=int(item in diff) if h in ('菫','葵') else ''))
            for code,ans in zip(follow(a)[h][1].split(),now[h],strict=True):
                assert code!=item and ans in '来欠'
                b=existing[a,h,code];v=b['post'];y=b['answer']
                detail.append(dict(arm=a,hall=h,profile=code,prior=v,post=ans,answer=y,before=int(v==y),after=int(ans==y),fix=int(ans==y and v!=y),breakage=int(ans!=y and v==y)))
    common=set.intersection(*[{(r['hall'],r['profile']) for r in detail if r['arm']==a} for a in arms])
    for a in 'PNL':
        for k in ['all','matched','twins','菫','葵','楓','桜','椛','芹']:
            ds=[r for r in detail if r['arm']==a and (k=='all' or (k=='matched' and (r['hall'],r['profile']) in common) or (k=='twins' and r['hall'] in ['菫','葵']) or k==r['hall'])]
            summary.append(dict(arm=a,scope=k,n=len(ds),**{f:sum(r[f] for r in ds) for f in ['before','fix','breakage','after']}))
    table('queries.csv',query);table('extra_decisions.csv',detail);table('extra_results.csv',summary)
    return summary,query,detail
