"""Cold-start follow-up. Decisions during training are made by the same
learner that receives the feedback. No pre-supplied exploration trajectory."""
from collections import defaultdict
from itertools import accumulate
from math import exp
from bisect import bisect
from random import Random
from statistics import mean
from pathlib import Path
import sys
from world import CHANNELS, HORIZON, dispatch, environment, play
from learner import freeze
from run import savecsv,save,REPS,TEMP
from benchmark import ROOT,compile_losses,make

class Agent:
    def __init__(self):
        self.n=defaultdict(lambda:[0]*CHANNELS)
        self.s=defaultdict(lambda:[0]*CHANNELS)
        self.model={}
        self.law={}
    def respond(self,history,u):
        if history not in self.law: return int(u*CHANNELS)
        return bisect(self.law[history],u)
    def observe(self,history,symbol,loss):
        n=self.n[history];s=self.s[history]
        n[symbol]+=1
        s[symbol]+=loss
        mu=sum(s)/sum(n)
        pred=tuple((z+mu)/(k+1) for z,k in zip(s,n))
        self.model[history]=pred
        # Only the visited context changes.
        self.law[history]=freeze({history:pred},CHANNELS,TEMP)[history]

CHECKPOINTS=(0,16,64,256,1024,4096)
def cold(out,scores):
    rows=[]
    for seed in range(REPS):
        worldbank=[environment(82000000+seed*1024+i) for i in range(256)]
        player=Agent()
        for episode in range(CHECKPOINTS[-1]+1):
            if episode in CHECKPOINTS:
                # No holdout outcomes are passed back to the learner.
                raw=[play(player.law,scores['test'],w) for w in worldbank]
                moves=[(v['actions'][t]==v['actions'][t-1],v['loss'][t+1]==v['loss'][t-1]) for v in raw
                       for t in range(1,HORIZON) if v['loss'][t]>v['loss'][t-1]]
                rows.append(dict(seed=seed,episodes=episode,changed=len(player.model),first=mean(r['loss'][0] for r in raw),
                    final=mean(r['loss'][-1] for r in raw),perfect=sum(r['loss'][-1]==0 for r in raw),
                    rises=len(moves),repeats=sum(m[0] for m in moves),restored=sum(m[1] for m in moves)))
            if episode==CHECKPOINTS[-1]: break
            wire,inner,target,coins,_=environment(6000000+seed*8192+episode)
            now=scores['train'][(inner&255)*256+target]
            last=-1;old=-1
            for coin in coins:
                context=(old,last,now)
                action=player.respond(context,coin)
                inner^=1<<wire[dispatch(action,inner)]
                new=scores['train'][(inner&255)*256+target]
                player.observe(context,action,new)
                old,last,now=now,action,new
    savecsv(out/'online_seeds.csv',rows)
    values=[]
    for c in CHECKPOINTS:
        group=[r for r in rows if r['episodes']==c]
        values.append(dict(episodes=c,n=len(group)*256,initial=mean(r['first'] for r in group),
            final=mean(r['final'] for r in group),min_seed=min(r['final'] for r in group),
            max_seed=max(r['final'] for r in group),perfect=sum(r['perfect'] for r in group),
            repeat_rate=sum(r['repeats'] for r in group)/sum(r['rises'] for r in group),
            restored_rate=sum(r['restored'] for r in group)/sum(r['rises'] for r in group)))
    savecsv(out/'online.csv',values)
if __name__=='__main__':
    cold(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'results',compile_losses(make())[0])
