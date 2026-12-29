"""Simulator and blinded interface. Physical information stays on this side."""
from pathlib import Path
import csv,json
from random import Random
import numpy as np
from learner import freeze
from world import environment,play
ROOT=Path(__file__).resolve().parent

def policy(rep):
    raw=json.loads((ROOT/'previous'/f'{rep}.json').read_text())
    return freeze({tuple(r[:-16]):r[-16:] for r in raw},16,0.5)

def panel(rep):
    rng=Random(450360+rep)
    # One anonymous clamp at each site, and 16 blind toggles.
    buttons=[('set',side,j,rng.randrange(2)) for side in [0,1] for j in range(16)]
    buttons += [('flip',rng.randrange(2),j,1) for j in range(16)]
    meters=list(range(8))
    rng.shuffle(buttons)
    rng.shuffle(meters)
    return buttons,meters

def build(rep,scores,n,kind):
    p=policy(rep)
    rng=Random(dict(train=223,anchor=349,test=422,stress=523,new=631)[kind]*100000+rep)
    base=[];target=[];events=[];truth=[];gauge=[];log=[]
    for i in range(n):
        seed={'train':92100000,'anchor':93900000,'test':75100000,'stress':94000000,'new':95000000}[kind]+rep*32768+i
        if kind=='test': seed=75100000+rep*4096+i
        w=environment(seed)
        if kind=='test':w=w[0],w[1],i%256,w[3],w[4]
        a=play({} if kind=='stress' else p,scores,w)
        base.append(w[1]);target.append(w[2]);events.append(a['latches'])
        truth.append(0 if kind=='anchor' else rng.randrange(2))
        gauge.append(rng.randrange(65536))
        if kind=='test':
            b=play(p,scores,w,'outside')
            assert all(a[k]==b[k] for k in ('loss','actions','signals','latches'))
            log.append([rep,i,w[1],w[2],a['inner'],*[''.join(format(v,'x') for v in a[k]) for k in ('actions','signals','latches')],' '.join(map(str,a['loss']))])
    if kind=='test':
        with (ROOT/'previous'/'traces.csv').open() as f:
            rows=[row for row in list(csv.reader(f))[1:] if int(row[0])==rep]
        assert [[str(x) for x in row] for row in log]==rows
    delta=np.zeros((n,49),dtype=np.int64)
    delta[:,1:]=np.bitwise_xor.accumulate(1<<np.asarray(events),axis=1)
    arr=list(map(np.asarray,(base,target,gauge,truth)))
    if kind in ('test','stress','new'):
        arr=[np.repeat(x,2) for x in arr]
        arr[-1]=np.tile([0,1],n)
        delta=np.repeat(delta,2,axis=0)
    return (*arr,delta)

def readouts(data,layout,times,raw,mode='normal'):
    """Each request reads a single meter on independent disposable copies.
    Materialize the reply cache. The policy receives one chosen reply at a time.
    """
    base,target,gauge,truth,delta=data
    buttons,meters=layout
    d=delta[:,times]
    # Same mask inside and outside changes no effective state in ordinary play.
    left=(base^gauge)[:,None]^np.where(truth[:,None]==0,d,0)
    right=gauge[:,None]^np.where(truth[:,None]==1,d,0)
    if mode=='mirror':left,right=right,left
    result=np.empty((len(base),len(buttons),len(meters),len(times)),dtype=np.uint8)
    for m,k in enumerate(meters):
        x=(left>>k)&1;y=(right>>k)&1;t=((target>>k)&1)[:,None]
        block=np.asarray(raw[k],dtype=np.uint8)
        normal=block[x,t^y]
        result[:,:,m,:]=normal[:,None,:]
        for a,(op,side,j,value) in enumerate(buttons):
            if j!=k or mode=='off':continue
            if op=='flip' or mode=='toggle':
                result[:,a,m,:]=block[x^1,t^y]
            elif side==0:
                result[:,a,m,:]=block[value,t^y]
            else:
                result[:,a,m,:]=block[x,t^value]
    return result

def useful(layout,a,m):
    buttons,meters=layout
    op,side,j,_=buttons[a]
    if op=='set' and j==meters[m]:return 1-side
    return -1
