"""Internal rollouts have no access to recovery, new observations or elapsed external time."""
from study import *
from shanti.check import trajectory,CENTER,N as WIDTH,STEPS
from collections import Counter
def read(name):
    with (D/name).open() as f:return list(csv.DictReader(f))
def snapshot():
    old=read('steps.csv')
    for a in read('audit.csv'):
        i=int(a['id'])
        rows=[r for r in old if int(r['id'])==i and r['scene']=='blocked' and 0<=int(r['step'])-int(r['switch'])<7]
        g=ast.literal_eval(rows[-1]['new'])
        v=[float(r['refit'])-float(r['after']) for r in rows]
        assert len(v)==7 and abs(np.mean(v[:4])-float(a['actual_first4']))<1e-12
        yield i,g,int(rows[-1]['step'])+1,v,float(a['actual_first4']),float(a['expected_first4'])
def histories():
    freq={d:{} for d in [0,1,2,4,8,16]}
    for row in read('shanti/results/frequencies.csv'):
        if row['mode']=='varied':
            freq[int(row['dose'])][int(row['rule'])]=int(row['count'])
    H={}
    for d,c in freq.items():
        assert sum(c.values())==4096
        for rule in c:
            assert not rule&1
            H[rule]=np.array([x.bit_count() for x in trajectory(rule,1<<CENTER)])
    return H,freq
def trigger(counts,low,mark):
    # 257 equal-weight units. Propagating units retain the historical score.
    values=low+(mark-low)*(counts/WIDTH)
    assert values[0] <= COST
    crossings=np.flatnonzero(values>COST)
    return (int(crossings[0]) if len(crossings) else -1),float(values.max())
def wake():
    H,freq=histories()
    runs=[];summary=[]; times=[]
    snapshots=list(snapshot())
    for d,c in freq.items():
        for code in ('blank','mean','median','last','absolute','best','old_expectation','frozen',*[f'item{j}' for j in range(7)]):
            count=Counter();possible=0
            for i,g,t,v,low,prior in snapshots:
                mark=v[int(code[-1])] if code.startswith("item") else {'blank':low,'mean':np.mean(v),'median':np.median(v),'last':v[-1],
                      'absolute':max(v,key=abs),'best':max(v),'old_expectation':prior,'frozen':max(v)}[code]
                possible+=int(mark>COST)
                for rule,num in c.items():
                    hist=H[rule]
                    if code=='blank':hist=np.zeros_like(hist)
                    if code=='frozen':hist=np.ones_like(hist)
                    step,peak=trigger(hist,low,mark)
                    count[step]+=num
                    runs.append([i,d,code,rule,num,low,mark,peak,step])
            tt=[k for k in count if k>=0]
            ok=sum(count[t] for t in tt)
            summary.append([d,code,possible,ok,40*4096,ok/4096,ok/(40*4096),min(tt,default=''),max(tt,default='')])
            times.extend([[d,code,k,n] for k,n in sorted(count.items())])
    save('runs.csv','bird dose memory rule weight low mark peak first',runs)
    save('summary.csv','dose memory eligible wakes total expected_birds probability earliest latest',summary)
    save('times.csv','dose memory step count',times)
    save('internal.csv','rule step marks',[[r,j,v] for r,h in H.items() for j,v in enumerate(h)])
if __name__=='__main__':wake()
