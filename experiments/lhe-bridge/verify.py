"""Independent check, standard library only. Rebuild all optional input histories."""
import csv,itertools
from pathlib import Path
from collections import Counter
from fractions import Fraction
if not __debug__: raise SystemExit('Use assertions.')
P=Path(__file__).resolve().parent
def read(name):
    with (P/name).open(encoding='utf-8') as f:return list(csv.DictReader(f))
X=[sum(1<<int(r['id']) for r in read('features.csv') if r['id']!='06' and str(i) in r['repos'].split()) for i in range(16)]
def seq(x,bits):
    return [0]+[i for i in range(1,15) if bits & (1<<(i-1))]+[15]
def test(allowed,order):
    pos=0
    result=[0]
    for i in order[1:]:
        if allowed[pos][i]:
            pos=i
            result.append(pos)
    return result
def fmt(x):return ' '.join(map(str,x))
rows=[]
for r in read('features_16.csv'):
    mask=int(r['mask'])
    x=X.copy()
    x[12]=sum(1<<n for i,n in enumerate((1,4,8,16)) if mask>>i&1)
    assert x[12]==sum(1<<int(a) for a in r['retained'].split())
    d=[[4*(a&b).bit_count()>=(a|b).bit_count() for b in x] for a in x]
    path=test(d,list(range(16)))
    assert fmt(path)==r['path']
    for j in (8,14,15):
        assert Fraction((x[j]&x[12]).bit_count(),(x[j]|x[12]).bit_count())==Fraction(r['sim%02d'%j])
    common=[[(a&b).bit_count()>=2 for b in x] for a in x]
    direct=0
    hits=0;best=None;bestpath=[]
    for bits in range(16384):
        order=seq(x,bits)
        direct+=int(test(common,order)[-1]==15)
        a=test(d,order)
        if a[-1]==15:
            hits+=1
            if best is None or len(order)>len(best):best=order;bestpath=a
    assert hits==int(r['subset_successes']) and direct==int(r['shared2_successes'])
    rows.append(dict(mask=mask,successful=hits,omitted=fmt(sorted(set(range(16))-set(best))) if best else 'NA',path=fmt(bestpath) if best else 'NA'))
with (P/'witnesses.csv').open('w',encoding='utf8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
    w.writeheader();w.writerows(rows)
assert len(rows)==16
labels=read('mapping.csv')
for r in read('modules_64.csv'):
    keys=r['kept'].split(); has=set()
    for lab in labels:
        m=lab['module']
        if m in keys:
            if r['condition']=='no_inherited_ranking' and m=='M06' and 'M05' not in keys:continue
            ids=set(lab['feature_ids'].split())
            if r['condition']=='strict_sources' and m=='M01':ids.discard('8')
            has.update(ids)
    assert has==set(r['tags'].split())
    assert int(r['target'])==int({'1','4','8'}<=has)
assert len(read('modules_64.csv'))==192
profiles=read('module_replay.csv')
assert len(profiles)==64 and sum(int(s['retested']) for s in profiles)==192

assert sum(int(r['tables_confirmed']) for r in profiles)==576
assert {int(r['mask']) for r in profiles}==set(range(64))
for r in profiles:
    mask=int(r['mask'])
    assert int(r['retested'])==mask.bit_count()
    assert int(r['tables_confirmed'])==sum(n for j,n in enumerate([3,2,3,3,4,3]) if mask>>j&1)
print('Verified 16 x 16,384 input histories, 192 mappings and replay counts.')
