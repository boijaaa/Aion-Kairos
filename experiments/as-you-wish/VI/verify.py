"""Scalar replay of both detectors and verification of the saved summary."""
from pathlib import Path
from csv import DictReader,writer
from math import log,isclose
from collections import Counter
D=Path(__file__).resolve().parent
def rows(f):
    with (D/f).open() as src:return list(DictReader(src))
def run():
    stored={(r['mode'],int(r['ratio']),int(r['past_goal']),int(r['id'])):r for r in rows('runs.csv')}
    summaries={(r['mode'],int(r['ratio'])):r for r in rows('summary.csv')}
    buckets={k:Counter() for k in summaries}
    traces=[]
    for r in rows('evidence.csv'):
        mode=r['mode'];g=int(r['past_goal']);i=int(r['id'])
        truth=g^(mode=='changed')
        mem=int(float(r['old'])>0)
        for ratio in (1,3,10):
            a=b=13
            ok=after=veto=0
            s=buckets[mode,ratio]
            flags=[]
            for j in range(1,13):
                c=int(float(r['train'+str(j)])>0)^(mode=='inverted')
                old=float(r['past']);fresh=float(r['test'+str(j)])
                left=old*mem>old*c+log(ratio)
                right=fresh*c>fresh*mem+log(ratio)
                if left:a=min(a,j)
                if right:b=min(b,j)
                out=mem if left and not right else c
                veto+=left and not right
                ok+=c==truth;after+=out==truth
                flags.append((c,int(left),int(right),out))
                if j==1:
                    s['memory_only']+=left and not right;s['bird_only']+=right and not left
                    s['both']+=left and right;s['current_correct']+=c==truth
                    s['final_correct']+=out==truth;s['rescued']+=c!=truth and out==truth
                    s['harmed']+=c==truth and out!=truth
            s['n']+=1;s['memory_first']+=a<b;s['bird_first']+=b<a
            s['simultaneous']+=a==b<13;s['silent']+=a==b==13
            s['accuracy12']+=ok/24000;s['guarded12']+=after/24000
            v=stored[mode,ratio,g,i]
            assert [int(v[k]) for k in 'memory first_memory first_bird correct guarded veto'.split()]==[mem,a,b,ok,after,veto]
            if ratio==3 and a<b:
                s['right_warning']+=flags[a-1][0]!=truth
                s['bird_later']+=b<13
                traces.extend([[mode,g,i,truth,mem,j,*f] for j,f in enumerate(flags,1)])
    for key,s in buckets.items():
        for k,v in summaries[key].items():
            if k not in ('mode','ratio'):assert isclose(float(v),s[k],abs_tol=1e-8),(key,k)
        if key[1]==3:print(key,s)
    with (D/'memory_first.csv').open('w',newline='') as out:
        w=writer(out);w.writerow('mode past_goal id truth memory step current memory_objects bird_objects guarded'.split());w.writerows(traces)
    print('all 18,000 replays OK')
if __name__=='__main__':run()
