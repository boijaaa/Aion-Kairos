"""Capacity bound for a deterministic bird. No new observations during play."""
from recover import *
@cache
def weights(h):
    return sum(c for j,c in C.items() if h>>j&1)
@cache
def choose(h,x,equal=False):
    wt=int.bit_count if equal else weights
    # SIE scores a target by the mass of hypotheses safe against all replies.
    engine=Explorer(Model(State({'coverage':0.}),horizon=1))
    actions=[Action(str(j),deltas={'coverage':wt(h&SAFE[y])/wt(h)},cost=0.)
             for j,y in enumerate(UP[x])]
    ranking,_=engine.rank(actions)
    return UP[x][int(ranking[0].action.name)] if ranking else x

def enhanced():
    old={(int(a['type']),int(a['start'])):int(a['professor']) for a in read('previous.csv')}
    detail=[]; groups=defaultdict(list)
    for w in range(68):
        f,l,_,_=offers(w)
        for x in X:
            groups[(x,f[x])].append(w)
            for label,key,kind in [('facts',f[x],'facts'),('optimal',f[x],'optimal'),
                                   ('exact',f[x],'exact'),('switched',l[x],'exact'),
                                   ('known_last',l[x],'last')]:
                p,q,*pool=key
                if kind=='last':
                    h=sum(1<<j for j in range(68) if offers(j)[1][x]==key)
                else:
                    h=decode(x,key,(),kind) or decode(x,key,(),'facts')
                a=choose(h,x,True); b=choose(h,x)
                detail.append([label,w,C[w],x,*key,h,a,b,old[w,x],
                               (SAFE[a]>>w)&1,(SAFE[b]>>w)&1])
    with (D/'targets.csv').open('w',newline='') as f:
        wr=writer(f);wr.writerow('mode table copies start p q c1 c2 c3 mask equal_target target old equal_win win'.split())
        wr.writerows(detail)
    with (D/'limits.csv').open('w',newline='') as f:
        wr=writer(f);wr.writerow('mode equal_win bird regained lost professor'.split())
        for label in dict.fromkeys(r[0] for r in detail):
            rows=[r for r in detail if r[0]==label]
            def n(fn):return sum(r[2]*fn(r) for r in rows)
            win=n(lambda r:r[-1])
            row=[label,n(lambda r:r[-2]),win,n(lambda r:r[-1]>r[-3]),n(lambda r:r[-1]<r[-3]),7680-win]
            print(row);wr.writerow(row)
    with (D/'ambiguity.csv').open('w',newline='') as f:
        wr=writer(f);wr.writerow('start p q c1 c2 c3 types all oracle best gap'.split())
        for (x,key),ws in groups.items():
            h=sum(1<<w for w in ws)
            assert h==decode(x,key,(),'exact')
            upper=max(weights(h&SAFE[y]) for y in UP[x])
            oracle=sum(C[w] for w in ws if any(SAFE[y]>>w&1 for y in UP[x]))
            assert upper==weights(h&SAFE[choose(h,x)])
            wr.writerow([x,*key,' '.join(map(str,ws)),weights(h),oracle,upper,oracle-upper])

if __name__=='__main__': enhanced()
