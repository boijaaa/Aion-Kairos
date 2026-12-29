"""Independent finite checks and concrete paths, standard library only."""
from __future__ import annotations
import argparse,json
from collections import Counter
from pathlib import Path
from discover import ROOT, MASKS, TRAIN, integrity, require, sheet, dump, graph, base, oracle, encode, side

def rule(h):
    u,*counts=h
    x,m,z=sorted(counts)
    s=sum(counts)
    t,r=divmod(s,3)
    if s==0: return 1
    if r==0: return 0
    if r==1: return int(m<t)
    if u==0: return min(2,max(0,t-m))
    return int(m>t+1)

def fixed(h,k):
    u,*counts=h
    e=3*k-sum(counts)
    w,p,q,r=map(abs,(e,*(v-k for v in counts)))
    d=(w+p+q+r)//2
    c=min(max(w+p,q+r),max(w+q,p+r),max(w+r,p+q))
    return d,c

def best(h,form):
    k=side(form,sum(h),h[0])
    return k,*fixed(h,k)

def example(rows):
    n=len(rows[0])
    _,h=base.inspect(rows)
    original=rows
    distances={m:graph.restricted_bfs(n,m) for m in MASKS}
    minima={m:distances[m][h] for m in MASKS}
    choices={}
    for allow in ['ABC',min(MASKS[1:],key=minima.get)]:
        rows=original
        d=distances[allow]
        current=h
        moves=[]
        while d[current]:
            found=False
            for r in allow:
                i="ABC".index(r)
                for j in range(n):
                    trial=list(rows)
                    trial[i]=trial[i][:j]+str(1-int(trial[i][j]))+trial[i][j+1:]
                    _,new=base.inspect(trial)
                    if d[new]==d[current]-1:
                        moves.append(r+str(j+1))
                        current=new
                        rows=tuple(trial)
                        found=True
                        break
                if found: break
            require(found,('path',rows))
        a,b,c=base.distances(rows)
        require(a==b==c>0 and len(moves)==minima[allow],('invalid',rows))
        choices[allow]=dict(moves=moves,after=rows,distance=a)
    return dict(before=original,h=h,minimum=minima,paths=choices)

def verify(out,last):
    integrity()
    data=json.loads((out/'search.json').read_text(encoding='utf8'))
    form=data['side']['selected']
    require(form==[3,0,1,1],form)
    opt=data['opt4']
    general=data['all5']
    require(data['all4']['audited_left']==0 and data['all4']['errors']==[106],'4-gate result')
    require(opt['audited_left']==len(opt['models']) and general['audited_left']==len(general['models']),'lists')
    # Evaluate every final function on its entire table of realized patterns.
    import csv
    for name,result in (('opt',opt),('all',general)):
        with (out/(name+'_patterns.csv')).open(encoding='utf8') as f:
            for row in csv.DictReader(f):
                require(all((int(col['column'],16)>>int(row['code']))&1==int(row['label'])
                            for col in result['models']),row)
    by_n=[]
    for n in range(3,last+1):
        bfs={m:graph.restricted_bfs(n,m) for m in MASKS}
        count=Counter()
        for h in oracle.histograms(n):
            u,a,b,c=h
            k,d,q=best(h,form)
            actual=bfs['ABC'][h],min(bfs[m][h] for m in MASKS[1:])
            require((d,q)==actual,(h,actual,k,d,q))
            require(q-d==rule(h),('rule',h))
            # Verify the boundary between yes/no predictions of the learned
            # rule. The SMT tests separately cover all j>=1, without bounds.
            for j in {max(1,q-d),q-d+1}:
                code=encode(h,k,j)
                require((int(opt['models'][0]['column'],16)>>code)&1==int(q-d>=j),('prediction',h))
            count['total']+=1
            count['p'+str(q-d)]+=1
            if b==0 and a>0 and c>0:
                count['chain']+=1
                require(graph.row_penalty_rule(a,c,u)==q-d,('original',h))
            _,d1,q1=best((u+1,a,b,c),form)
            m=sorted((a,b,c))[1]
            t,r=divmod(a+b+c,3)
            gain=q-q1
            require(0<=gain<=2 and (gain==2)==(u==0 and r==2 and m<=t-2),('padding',h))
            count['save2']+=gain==2
        by_n.append(dict(n=n,split='train' if n<=TRAIN else 'holdout',
                         **{m:count[m] for m in ['total','p0','p1','p2','chain','save2']}))
    sheet(out/'widths.csv',by_n)
    summary={s:{key:sum(row[key] for row in by_n if s=='all' or s==row['split'])
                for key in ('total','p0','p1','p2','chain','save2')} for s in ['train','holdout','all']}
    summary['last_width']=last
    dump(out/'checks.json',summary)
    initial=('0'*11,'1'+'0'*10,'1'*11)
    examples=[initial,tuple(a+'0' for a in initial),('0000','0000','1111'),('000','000','000'),
              ('00000000','11110000','11111111'),('000000000','111100000','111111110')]
    dump(out/'examples.json',[example(x) for x in examples])
    print(summary)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=ROOT/'results')
    p.add_argument('--last',type=int,default=32)
    args=p.parse_args()
    verify(args.out,args.last)
