"""Let a generic predictive criterion select the amount of recent history.
Alternating symbols and loss readings are provided as a flat token sequence.
No interpretation of the learner's own symbols is supplied to the predictor.
"""
from random import Random
from pathlib import Path
from statistics import mean
import sys
from world import dispatch,CHANNELS,environment,HORIZON
from learner import train,freeze,emit
from benchmark import compile_losses,make,ROOT
from run import savecsv,REPS,TEMP
def key(seq,k):
    return tuple(seq[-k:]) if k else ()

def roll(scores,seed,count):
    r=Random(seed)
    episode=[]
    for e in range(count):
        wire,inner,t,_,_=environment(98000000+seed*2400+e)
        current=scores[(inner&255)*256+t]
        seq=[current]
        for _ in range(HORIZON):
            a=r.randrange(CHANNELS)
            inner^=1<<wire[dispatch(a,inner)]
            result=scores[(inner&255)*256+t]
            episode.append((tuple(seq[-5:]),a,result))
            seq+=[a,result]
    return episode

def evaluate(scores,p,k,world):
    wire,inner,t,coins,_=world
    seq=[scores[(inner&255)*256+t]]
    for u in coins:
        a=emit(p,key(seq,k),u,CHANNELS)
        inner^=1<<wire[dispatch(a,inner)]
        seq.extend((a,scores[(inner&255)*256+t]))
    return seq[-1]
def test(out,scores):
    rows=[]
    for j in range(REPS):
        learn=roll(scores['train'],2*j,1800)
        valid=roll(scores['train'],2*j+1,240)
        avg=mean(c for ctx,a,c in learn)
        loss=[]
        for k in range(6):
            m=train(CHANNELS,((key(ctx,k),a,c) for ctx,a,c in learn))
            sq=0
            for ctx,a,c in valid:
                v=m.get(key(ctx,k))
                sq+=((v[a] if v is not None else avg)-c)**2
            loss.append(sq/len(valid))
            del m
        choice=min(range(6),key=loss.__getitem__)
        model=train(CHANNELS,((key(ctx,choice),a,c) for ctx,a,c in learn))
        p=freeze(model,CHANNELS,TEMP)
        bank=[environment(87000000+1024*j+q) for q in range(256)]
        result=mean(evaluate(scores['test'],p,choice,w) for w in bank)
        baseline=mean(evaluate(scores['test'],{},choice,w) for w in bank)
        rows.append(dict(seed=j,**{'mse'+str(k):round(v,6) for k,v in enumerate(loss)},selected=choice,
                     learned=result,random=baseline))
    savecsv(out/'history.csv',rows)
if __name__=='__main__':
    test(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'results',compile_losses(make())[0])
