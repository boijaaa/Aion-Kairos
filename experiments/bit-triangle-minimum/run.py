"""Recreate the experiments with Python 3.10+ standard library. No network required."""
import argparse
import csv
import json
from collections import Counter, defaultdict, deque
from itertools import combinations
from math import comb
from pathlib import Path

from minimum import TYPES, cost, opt, count, describe, goal, restricted, construct, distances
import oracle
import predecessor
import locks

MASKS=('A','B','C','AB','AC','BC','ABC')


def save(out,name,rows):
    with (out/name).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def restricted_bfs(n,allow):
    """Create transitions directly from toggling a physical bit. No minimization formula."""
    reps=['000','100','010','001']
    moves=[]
    for i,col in enumerate(reps):
        for r in allow:
            j="ABC".index(r)
            y=col[:j]+str(1-int(col[j]))+col[j+1:]
            moves.append((i,TYPES[y]))
    todo=deque((n-3*k,k,k,k) for k in range(1,n//3+1))
    d={h:0 for h in todo}
    while todo:
        h=todo.popleft()
        for i,j in moves:
            if not h[i]:
                continue
            succ=list(h)
            succ[i]-=1
            succ[j]+=1
            t=tuple(succ)
            if t not in d:
                d[t]=d[h]+1
                todo.append(t)
    return d


def verify_all(out):
    """Check 1,805 input histograms by 3 methods. Check every nonempty row subset."""
    audits=[]
    records=[]
    for n in range(3,13):
        dist,roots=oracle.bfs(n)
        ref={m:restricted_bfs(n,m) for m in MASKS}
        by=defaultdict(lambda:[0,0])
        classes=0
        for h in oracle.histograms(n):
            u,p,b,q=h
            d,ks=opt(h)
            ways=sum(count(h,k) for k in ks)
            assert dist[h]==d and {goal(n,k) for k in ks}==roots[h]
            assert (d,ways)==oracle.direct_dp(h)
            assert ways==sum(oracle.endpoint_count(h,g,d) for g in roots[h])
            assert all(restricted(h,m)==ref[m].get(h) for m in MASKS)
            classes+=1
            perm=oracle.permutations_of_multiset(h)
            for scope,w in [('all',perm*2**n),('chain',perm*2**u if b==0 and p*q>0 else 0)]:
                if w:
                    by[scope,d][0]+=w
                    by[scope,d][1]+=w*ways
        rows=[(n,key[0],key[1],*values) for key,values in sorted(by.items())]
        assert rows==list(oracle.summarize(n))
        audits.append(dict(n=n,histograms=classes,mask_comparisons=7*classes,
                           labeled_matrices=8**n,strict_chains=4**n-2*3**n+2**n,
                           mismatches=0))
        records.extend(rows)
    with (out/'oracle.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(('width','scope','minimum','inputs','targets'))
        w.writerows(records)
    save(out,'checks.csv',audits)
    return {k:sum(r[k] for r in audits) for k in audits[0] if k!='n'}


def chain(p,q,u):
    return ('0'*(p+q+u),'1'*p+'0'*(q+u),'1'*(p+q)+'0'*u)


def gain_rule(p,q,u):
    t,r=divmod(p+q,3)
    return int(u==0 and r==2 and min(p,q)>=t+1)


def row_penalty_rule(p,q,u):
    a=min(p,q)
    t,r=divmod(p+q,3)
    if r==0:
        return 0
    if r==1:
        return int(a<t)
    if u==0:
        return min(2,max(0,t-a))
    return int(a>t+1)


def trial(p,q,u):
    n=p+q+u
    h=(u,p,0,q)
    d,ks=opt(h)
    v={m:restricted(h,m) for m in MASKS}
    d2=min(v[m] for m in ('AB','AC','BC'))
    d1=min((v[m] for m in 'ABC' if v[m] is not None),default=None)
    touched=1 if d1==d else 2 if d2==d else 3
    plus=opt((u+1,p,0,q))[0]
    assert d-plus==gain_rule(p,q,u)
    assert d2-d==row_penalty_rule(p,q,u)
    assert cost(h,max(1,min(n//3,(p+q+1)//3)))==d
    return dict(n=n,p=p,q=q,u=u,**v,best_one=d1,best_two=d2,extra_two=d2-d,
                min_rows_at_optimum=touched,one_more_common=plus,saved=d-plus,
                best_side_lengths='|'.join(str(2*k) for k in ks))


def family(out):
    data=[]
    summary=[]
    for n in range(3,33):
        agg=Counter()
        for p in range(1,n):
            for q in range(1,n-p+1):
                u=n-p-q
                row=trial(p,q,u)
                mult=comb(n,p)*comb(n-p,q)*2**u
                data.append(dict(**row,weight=mult))
                agg['total']+=mult
                agg['min_rows_'+str(row['min_rows_at_optimum'])]+=mult
                agg['penalty_'+str(row['extra_two'])]+=mult
                agg['padding_improves']+=mult*row['saved']
                agg['one_row_impossible']+=mult*(row['best_one'] is None)
                agg['tied_sides']+=mult*('|' in row['best_side_lengths'])
                agg['one_flip']+=mult*(row['ABC']==1)
        assert agg['total']==4**n-2*3**n+2**n
        assert agg['one_flip']==n*n*(n-1)*2**(n-3)
        assert sum(agg['min_rows_'+str(i)] for i in (1,2,3))==agg['total']
        keys='total one_flip padding_improves min_rows_1 min_rows_2 min_rows_3 one_row_impossible penalty_0 penalty_1 penalty_2 tied_sides'.split()
        summary.append(dict(n=n,**{k:agg[k] for k in keys}))
    save(out,'chains.csv',data)
    save(out,'by_width.csv',summary)
    return dict(cases=len(data),first_all_three=min(r['n'] for r in data if r['min_rows_at_optimum']==3),
                first_gain=min(r['n'] for r in data if r['saved']),
                first_penalty_two=min(r['n'] for r in data if r['extra_two']==2),
                three_rows_n3_to_12=sum(r['min_rows_3'] for r in summary if r['n']<=12),
                gains_n3_to_12=sum(r['padding_improves'] for r in summary if r['n']<=12))


def examples(out):
    examples={'original':('00110','01111','11111')}
    for p,q in [(2,3),(4,4),(1,6),(1,10)]:
        for u in (0,1):
            examples[f'p{p}q{q}u{u}']=chain(p,q,u)
    (out/'examples.json').write_text(json.dumps({key:describe(t) for key,t in examples.items()},indent=2)+'\n',encoding='utf-8')
    return examples


def physical(rows,allowed,locked=()):
    """Brute force: subsets of labeled positions by increasing cardinality, no column types."""
    n=len(rows[0])
    words=list(map(lambda s:int(s,2),rows))
    cells=[(r,1<<(n-j-1),j+1) for r in range(3) for j in range(n) if 'ABC'[r] in allowed and j+1 not in locked]
    trials=0
    for k in range(len(cells)+1):
        hits=[]
        for mask in combinations(cells,k):
            y=words.copy()
            for r,m,j in mask:
                y[r]^=m
            a,b,c=y
            trials+=1
            if (a^b).bit_count()==(b^c).bit_count()==(c^a).bit_count()>0:
                hits.append(' '.join('ABC'[r]+str(j) for r,m,j in mask))
        if hits:
            return k,hits,trials
    return None,[],trials


def controls(out,examples):
    brute=[]
    solutions=[]
    for key,rows in examples.items():
        if 'q10' in key:
            continue
        for locked in (False,True) if key.endswith('u1') else (False,):
            ref=describe([s[:-1] if locked else s for s in rows])
            for allowed in MASKS:
                k,hits,t=physical(rows,allowed,[len(rows[0])] if locked else [])
                assert k==ref['minimum_by_allowed_rows'][allowed]
                if allowed=='ABC':
                    assert len(hits)==ref['nearest_outputs']
                    solutions.extend(dict(case=key,last_locked=int(locked),minimum=k,cells=s) for s in hits)
                brute.append(dict(case=key,last_locked=int(locked),allowed_rows=allowed,
                                  minimum=k,nearest_outputs=len(hits),subsets_tested=t))
    save(out,'literal_search.csv',brute)
    save(out,'optimal_sets.csv',solutions)
    return sum(row['subsets_tested'] for row in brute)


def scale(out):
    wide=[]
    for p,q,u in [(2,1,9997),(4000,2000,4000),(4999,4999,0),(4999,4999,1),
                  (4999,4999,2),(1,9997,0),(1,9997,1),(1,9997,2),(1,9999,0)]:
        row=trial(p,q,u)
        y,moves=construct(chain(p,q,u))
        assert len(moves)==row['ABC']
        wide.append(dict(**row,verified_output_distance=distances(y)[0]))
    save(out,'wide.csv',wide)
    return len(wide)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=Path('results'))
    args=parser.parse_args()
    if not __debug__:
        parser.error("Run without -O to enable assertions.")
    out=args.out
    out.mkdir(parents=True,exist_ok=True)
    predecessor.brute(out,10)
    with (out/'exhaustive.csv').open(encoding='utf8') as f:
        past=list(csv.DictReader(f))
    audit={'replicated':{k:sum(int(r[k]) for r in past) for k in ['chains','cells_checked']}}
    audit['independent']=verify_all(out)
    audit['chain_classes']=family(out)
    samples=examples(out)
    audit['literal_subsets']=controls(out,samples)
    audit['large_examples']=scale(out)
    audit["locks"]=locks.check(out)
    text=json.dumps(audit,indent=2)
    (out/'audit.json').write_text(text+'\n',encoding='utf-8')
    print(text)

if __name__=='__main__':
    main()
