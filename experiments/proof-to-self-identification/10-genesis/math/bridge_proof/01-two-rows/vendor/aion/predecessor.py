"""Exact one-cell interventions for A proper subset B proper subset C.
Python 3.10+ standard library. CSV files are written to the requested output folder.
"""
import argparse,csv,math,random
from pathlib import Path
from itertools import product
from collections import Counter

def save(folder,name,rows):
    with (folder/name).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0], lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def theory(n,p,q):
    if (p,q)==(1,1): return n-2
    if (p,q) in ((1,2),(2,1)):return 2
    return 0

def counts(n):
    total=4**n-2*3**n+2**n
    success=0 if n<3 else n*n*(n-1)*2**(n-3)
    flips=0 if n<3 else 2*n*(n-1)*(n-2)*2**(n-2)
    return total,success,flips

def scan(a,b,c,n):
    assert 0<=a<b<c<1<<n and (a&b)==a and (b&c)==b
    ab=(a^b).bit_count(); bc=(b^c).bit_count(); ac=(a^c).bit_count()
    successes=[]
    for j in range(n):
        m=1<<j
        x=a^m
        if (x^b).bit_count()==bc==(x^c).bit_count():
            successes.append((0,j,bc))
        x=b^m
        if (a^x).bit_count()==ac==(c^x).bit_count():
            successes.append((1,j,ac))
        x=c^m
        if (a^x).bit_count()==ab==(b^x).bit_count():
            successes.append((2,j,ab))
    return successes

def brute(out,limit):
    table=[]
    for n in range(2,limit+1):
        total=ok=flips=0
        for labels in product(range(4),repeat=n):
            if 1 not in labels or 2 not in labels:continue
            a=b=c=0
            # 0 = 000, 1 = 011, 2 = 001, 3 = 111
            for i,t in enumerate(labels):
                m=1<<i
                if t==3:a|=m
                if t in (1,3):b|=m
                if t:c|=m
            moves=scan(a,b,c,n)
            assert len(moves)==theory(n,labels.count(1),labels.count(2))
            assert all(entry[2]==2 for entry in moves)
            total+=1;ok+=bool(moves);flips+=len(moves)
        assert (total,ok,flips)==counts(n)
        print('full',n,total,ok,flips,flush=True)
        table.append(dict(width=n,chains=total,allow_one_flip=ok,ratio=ok/total,cells_checked=3*n*total,successful_flips=flips))
    save(out,'exhaustive.csv',table)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=Path('results'))
    parser.add_argument('--limit',type=int,choices=range(3,11),default=10)
    opt=parser.parse_args();opt.out.mkdir(exist_ok=True,parents=True)
    brute(opt.out,opt.limit)
