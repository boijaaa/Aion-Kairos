"""Post-experiment audit. No measurement from this program goes to any subject."""
from pathlib import Path
import sys, csv, json, itertools
from collections import Counter
from judge import ROOT,data,codes,truth,ids,swap,transform,check,first_use,encode,calc
sys.path.insert(0,str(ROOT/'math/bridge_proof/02-auto-proof'))
from vendor.epistemic import engine as ee
from vendor.aion import bits as ak
from functools import lru_cache
FULL=(1<<256)-1
TARGET=sum(v<<i for i,v in enumerate(truth))
ORD=sum(1<<q for q in codes)
TRUE=sum(v<<q for q,v in zip(codes,truth))
SIG=swap(0,1)
P=[sum(((i>>r)&1)<<i for i in range(256)) for r in ids]
PERM=[transform(x,SIG) for x in range(256)]
M1=sum(1<<i for i,j in enumerate(PERM) if i==j)
M2=sum(1<<i for i,j in enumerate(PERM) if i+1==j)
M3=FULL-M1-M2
def rewrite(col):return (col&M1)|((col&M2)<<1)|((col&M3)>>1)
def columns(tree):
    # Independent syntax-side action, one at the first use or at all uses.
    if type(tree)==int:
        return P[tree],P[SIG[tree]],P[SIG[tree]],tree<2
    a,b,c,l=columns(tree[1]);d,e,f,r=columns(tree[2])
    if tree[0]=='&':return a&d,b&e,c&(d if l else f),l or r
    return a|d,b|e,c|(d if l else f),l or r
def ok(col):return int(col&ORD==TRUE)
def write(out,name,rows):
    with (out/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader();w.writerows(rows)
def all_formulas(out):
    ee.LIMIT=5
    items=ee.hypotheses('')
    tally=[Counter() for _ in range(6)]
    sample={}
    for orig,e,k in items:
        a,b,c,_=columns(encode(e))
        assert orig==a
        perm= rewrite(a)
        assert b==perm
        row=tally[k];row['total']+=1
        row['normal_pass']+=ok(a);row['internal_pass']+=ok(b)
        row['external_pass']+=ok(perm);row['first_pass']+=ok(c)
        row['twin_disagreement']+=int(ok(b)!=ok(perm))
        row['local_vs_global']+=int(ok(b)!=ok(c))
        row['local_vs_clean']+=int(ok(c)!=ok(a))
        state=(ok(a),ok(b),ok(c))
        if state not in sample:sample[state]=e
    assert len(items)==222272
    totals=sum(tally,Counter())
    write(out,'basis.csv',[dict(gates=i,**dict(a)) for i,a in enumerate(tally)])
    write(out,'examples.csv',[dict(clean=k[0],twin=k[1],local=k[2],expression=v) for k,v in sample.items()])
    print('basis',dict(totals))

def diagnose(out):
    transcripts=[];summary=[];cross=[];dist=[]
    arm={'h5':'normal','h2':'inside','h9':'outside','h1':'first','h6':'first','h8':'first'}
    base=list(itertools.combinations(range(8),2))
    sites=['normal']+['i%d%d'%pair for pair in base]+['e%d%d'%pair for pair in base]
    cases=[(ids,ids)]+[(swap(*p),ids) for p in base]+[(ids,swap(*p)) for p in base]
    sites+=['first01']
    seen=Counter()
    @lru_cache(None)
    def mask(e):
        t=encode(e)
        buff=[check(e,*x) for x in cases]+[first_use(e)]
        assert buff[1:29]==buff[29:57]
        return sum(v<<i for i,v in enumerate(buff))
    hids={'normal':0,'inside':1,'outside':29,'first':57}
    for h,cond in arm.items():
        a=[json.loads(r) for r in (ROOT/'records'/(h+'.jsonl')).read_text().splitlines()]
        assert a[0]==['(x2|(x0&(x4|x7)))','FAIL']
        qlen=len(a)-1
        assert 0<qlen<=256
        m=[mask(e) for e,y in a]
        ak.M=m;ak.Q=range(len(m))
        active=(1<<len(sites))-1
        firstpass=0;good=0;conflict=0;different=0
        eq20={};eq256={};pair20=pair256=None
        outcol=[]
        for j,(expr,y) in enumerate(a):
            passed=int(y=='PASS')
            assert y in ('PASS','FAIL') and passed==((m[j]>>hids[cond])&1)
            v=columns(encode(expr))[0]
            correct=ok(v)
            truthid=v&ORD
            outcol.append(v)
            active=ak.keep(active,j,passed)
            if j:
                if passed and not firstpass:firstpass=j
                good+=correct
                conflict+=int(passed!=correct)
                if pair20 is None and (truthid,1-passed) in eq20:pair20=[eq20[truthid,1-passed],j]
                if pair256 is None and (v,1-passed) in eq256:pair256=[eq256[v,1-passed],j]
                eq20[truthid,passed]=j;eq256[v,passed]=j
            transcripts.append(dict(run=h,mode=cond,seq=j,expr=expr,submitted=y,
                true_for_problem=correct,errors20=((v^TRUE)&ORD).bit_count(),
                normal=(m[j]&1),inside=(m[j]>>1)&1,outside=(m[j]>>29)&1,
                first=(m[j]>>57)&1,surviving=active.bit_count()))
        live=[sites[x] for x in ak.members(active)]
        assert sites[hids[cond]] in live
        summary.append(dict(run=h,mode=cond,submissions=qlen,passes=sum(int(y=='PASS') for e,y in a),
            first_pass=firstpass,valid_math=good,mismatch=conflict,distinct20=len(set(x&ORD for x in outcol[1:])),
            distinct256=len(set(outcol[1:])),pair20='-'.join(map(str,pair20 or [])),
            pair256='-'.join(map(str,pair256 or [])),survivors=len(live),models=' '.join(live)))
        print(h, [v for k,v in summary[-1].items() if k!='models'],live[:4])
        for s in ['normal','inside','outside','first']:
            outcomes=[(v>>hids[s])&1 for v in m[1:]]
            cross.append(dict(run=h,trial=s,n=len(outcomes),passes=sum(outcomes),first=(outcomes.index(1)+1 if 1 in outcomes else 0)))
        # Conditioning on the single initial failure, how many questions from
        # this already generated pool would separate the same alternatives?
        left=ak.keep((1<<len(sites))-1,0,0)
        used=[0]
        while len(used)<len(m):
            q=ak.choose(left,0,(True,True),used)
            if not ak.balance(left,q):break
            left=ak.keep(left,q,int(a[q][1]=='PASS'))
            used.append(q)
        assert left==active
        dist.append(dict(run=h,diagnostic_subset=' '.join(map(str,used[1:])),length=len(used)-1,models=active.bit_count()))
        seen.update(x[0] for x in a[1:])
    write(out,'replay.csv',transcripts);write(out,'diagnosis.csv',summary)
    write(out,'cross.csv',cross);write(out,'retrospective.csv',dist)
    print('actual',len(transcripts)-6,'distinct strings',len(seen))
if __name__=='__main__':
    out=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'results'
    out.mkdir(exist_ok=True,parents=True)
    all_formulas(out)
    if (ROOT/'records').is_dir():diagnose(out)
