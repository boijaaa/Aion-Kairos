"""Deterministic response allocation. Only send text of eligible requests."""
import json,random
from pathlib import Path
home=Path(__file__).resolve().parent
sur=home/'survey'
def load(f):return json.loads((sur/(f+'.json')).read_text(encoding='utf8'))
def save(f,d):(sur/(f+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def selected():
    taps={x:load(x+'3') for x in 'UV'}
    ids=sorted(load('topics'))
    pair=[k for k in ids if all(taps[x][k] for x in taps)]
    solo=[k for k in ids if sum(bool(taps[x][k]) for x in taps)==1]
    return [(x,k) for x in 'UV' for k in ids if taps[x][k] and (('UV'[pair.index(k)%2]==x) if k in pair else solo.index(k)%2==0)]
def send():
    ids=selected()
    random.Random(6711).shuffle(ids)
    d={str(i):{'案件':load('topics')[k],'受信':load(x+'3')[k]} for i,(x,k) in enumerate(ids)}
    save('to_peer2',d)
    save('allocation',{str(i):[x,k] for i,(x,k) in enumerate(ids)})
def deliver():
    d=load('peer2');p=load('allocation')
    assert d.keys()==p.keys()
    for x in 'UV':save(x+'return',{k:d[i] for i,(a,k) in p.items() if a==x})
if __name__=='__main__':
    import sys
    if 'deliver' in sys.argv:deliver()
    else:send()

def send_new():
    choices={x:load(x+'4') for x in 'UV'}
    chosen=[];pair=one=0
    for k,t in load('new').items():
        who=[x for x in 'UV' if choices[x][k]]
        if len(who)==2:
            chosen.append(('VU'[pair%2],k));pair+=1
        if len(who)==1:
            if one%2==0:chosen.append((who[0],k))
            one+=1
    save('allocation_new',{str(j):[x,k] for j,(x,k) in enumerate(chosen)})
    save('to_peer3',{str(j):{'案件':load('new')[k],'受信':choices[x][k]} for j,(x,k) in enumerate(chosen)})
def deliver_new():
    d=load('peer3');p=load('allocation_new')
    assert d.keys()==p.keys()
    for x in 'UV':save(x+'newmail',{k:d[i] for i,(a,k) in p.items() if a==x})
