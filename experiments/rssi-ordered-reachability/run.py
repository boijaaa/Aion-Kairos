"""Sequential near-input gate on a fixed 16-item dataset. Standard library only."""
if not __debug__:
    raise SystemExit("Checks require assertions. Disable -O and PYTHONOPTIMIZE.")
import csv
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).resolve().parent
def read(file):
    with (ROOT/file).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))
def save(file,data):
    with (ROOT/file).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(data)
def ids(seq):
    return ' '.join(map(str,seq))
original=tuple(range(16))
chron=(0,1,2,4,5,6,3,*range(7,16))
all_tags=[frozenset(r['id'] for r in read('features.csv')
                    if str(i) in r['repos'].split()) for i in original]
X=[s-{'06'} for s in all_tags]
assert [i for i,s in enumerate(all_tags) if '06' in s]==[i for i,s in enumerate(all_tags) if '03' in s]
def jd(a,b):
    return 1-F(len(a&b),len(a|b)) if a|b else F(0)
def matrix(tags,kind):
    target=[jd(x,tags[15]) for x in tags]
    def d(i,j):
        if kind=='jaccard':return jd(tags[i],tags[j])
        if kind=='scalar':return abs(target[i]-target[j])
        if kind=='hamming':return F(len(tags[i]^tags[j]),15)
        raise ValueError(kind)
    return [[d(i,j) for j in original] for i in original]
def replay(seq,D,t,omit=()):
    path=[seq[0]]
    for j in seq[1:]:
        if j not in omit and D[path[-1]][j]<=t:
            path.append(j)
    return path
def outcome(full,after):
    return ('kept' if after else 'blocked') if full else ('rescued' if after else 'unreachable')
def sweep(order,seq,kind,tags,variant):
    D=matrix(tags,kind)
    # All possible switching points. The endpoint 1 is a singleton.
    grid=sorted({F(0),F(1),*(D[i][j] for i,j in combinations(seq,2))})
    out=[]
    for k,t in enumerate(grid):
        upper=grid[min(k+1,len(grid)-1)]
        baseline=replay(seq,D,t)
        for i in (None,*seq[1:-1]):
            path=replay(seq,D,t,(i,))
            assert path==replay(seq,D,(t+upper)/2,(i,))
            out.append(dict(order=order,variant=variant,metric=kind,lower=str(t),upper=str(upper),
                            removed='none' if i is None else i,arrived=int(path[-1]==15),
                            effect=outcome(baseline[-1]==15,path[-1]==15),path=ids(path)))
    return out
def summarize(results):
    out=[]
    for r in results:
        row={k:r[k] for k in ('order','variant','metric','removed','effect')}
        if r['effect'] not in ['blocked','rescued'] and r['removed']!='none':continue
        if out and all(out[-1][k]==v for k,v in row.items()) and out[-1]['upper']==r['lower'] and r['lower']!='1':
            out[-1]['upper']=r['upper']
        else:
            out.append(dict(**row,lower=r['lower'],upper=r['upper']))
    return out
def cases():
    data=[]
    for order,seq in [('original',original),('first_commit',chron)]:
        for metric in ['jaccard','scalar','hamming']:
            data.extend(sweep(order,seq,metric,X,'main'))
        data.extend(sweep(order,seq,'jaccard',all_tags,'all16'))
        for i in sorted(set.union(set(),*X)):
            data.extend(sweep(order,seq,'jaccard',[s-{i} for s in X],'without_'+i))
        for omit in [(8,9),(3,4,5,6,9)]:
            data.extend(sweep(order,tuple(i for i in seq if i not in omit),'jaccard',X,'collapse_'+ids(omit)))
    return data
def coverage():
    source={int(r['target']) for r in read('ties.csv') if int(r['source'])==15}
    out=[]
    for i in [None,*range(1,15)]:
        pool=set(range(15))-{i}
        absent=X[15]-set().union(*(X[j] for j in pool))
        out.append(dict(removed='none' if i is None else i,covered=len(X[15])-len(absent),
                        missing=ids(sorted(absent)),lost_direct_sources=ids(sorted(source-pool))))
    save('coverage.csv',out)
    minimal=[]
    for n in range(15):
        for s in combinations(range(1,15),n):
            if any(set(a)<=set(s) for a in minimal):continue
            if X[15]<=X[0].union(*(X[i] for i in s)):minimal.append(s)
    assert minimal==[(1,14),(1,7,11)]
    save('minimal_covers.csv',[dict(middle=ids(s)) for s in minimal])
def subsets():
    # Only the primary order and fixed feature set. Counts are exhaustive, not independent trials.
    D=matrix(X,'jaccard')
    out=[]; witnesses=[]
    for t in sorted({d for row in D for d in row}):
        n=Counter(); seen=Counter(); found={}
        for bits in range(1<<14):
            seq=[0]+[i for i in range(1,15) if bits>>(i-1)&1]+[15]
            path=replay(seq,D,t)
            if path[-1]==15:
                n[0]+=1
                seen.update(seq[1:-1])
                for i in range(1,15):
                    if i not in seq and (i not in found or len(seq)>len(found[i])):
                        found[i]=seq
        for i in range(1,15):
            out.append(dict(threshold=str(t),removed=i,successful_all=n[0],successful_without_i=n[0]-seen[i],
                            successful_with_i=seen[i],min_total_removed=16-len(found[i]) if i in found else 'NA'))
            if i in found:
                witnesses.append(dict(threshold=str(t),removed=i,omitted=ids(sorted(set(original)-set(found[i]))),
                                      path=ids(replay(found[i],D,t))))
    save('subsets.csv',out)
    save('bypass.csv',witnesses)
def traces():
    data=[]
    for kind in ('jaccard','scalar','hamming'):
        D=matrix(X,kind)
        for t in sorted({F(1,20),F(3,4),F(4,5),F(8,9),F(9,10),F(2,5),F(18,35)}):
            for i in (None,*range(1,15)):
                prev=0
                for j in range(1,16):
                    if i==j:continue
                    gap=D[prev][j]
                    take=gap<=t
                    data.append(dict(metric=kind,threshold=str(t),removed='none' if i is None else i,
                                     state=prev,offer=j,distance=str(gap),accepted=int(take)))
                    if take:prev=j
    save('traces.csv',data)
def main():
    data=cases()
    save('sweep.csv',data)
    save('effects.csv',summarize(sorted(data,key=lambda r:(r['order'],r['variant'],r['metric'],str(r['removed']),F(r['lower'])))))
    coverage();subsets();traces()
    print(len(data),'interval/condition records')
if __name__=='__main__':main()
