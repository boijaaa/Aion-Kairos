"""Fit on future problem errors, freeze, then compare to physical identity."""
from recover import ROOT,table,dump,recover
import numpy as np
import csv,json,sys
from collections import defaultdict,Counter
from apparatus import (instruments,permutation,streams,diagnostic,task,condition)
from selection import decoder,fit,choose

NAME=['x0','x1','x2','x3','x4','u','b','d']
TRAIN=['main','quiet','early','reverse_pay','equal_pay','both','no_cues','shuffle']
TEST=['main','conflict','other_conflict','reverse_drive','reverse_pay','both','both_world','no_cues','early','quiet','equal_pay']

def explain(m,order):
    c=m['cols'];tab=m['table'];labels=[NAME[order[i]] for i in c]
    active=[j for j in range(len(c)) if any(v!=tab[k^(1<<j)] for k,v in enumerate(tab))]
    a=[labels[j] for j in active]
    if all(v==((sum((k>>j)&1 for j in active)+tab[0])%2) for k,v in enumerate(tab)):
        return '^'.join(sorted(a))+'='+str(1-tab[0])
    return '.'.join(labels)+'/' + ''.join(map(str,tab))
def read(f):
    with f.open(encoding='utf8') as h:return list(csv.DictReader(h))
def combine(rows,keys,stat):
    z=defaultdict(Counter)
    for r in rows:z[tuple(r[k] for k in keys)].update({k:int(r[k]) for k in stat})
    return [dict(**dict(zip(keys,k)),**v) for k,v in z.items()]

def loss_tables(out):
    data=json.loads((out/'block.json').read_text())
    tt=np.array([[(a>>k)&1 for k in range(8)] for a in range(256)])
    bb={k:np.asarray(v,dtype=np.uint8) for k,v in data.items()}
    tables={k:v[np.arange(8),tt[:,None,:],tt[None,:,:]].sum(axis=2).reshape(-1).astype(np.uint8) for k,v in bb.items()}
    return bb,tables

def train(out):
    panels=json.loads((out/'instruments.json').read_text())
    bb,tabs=loss_tables(out)
    block=bb['train'];tab=tabs['train']
    rules=[];experiences=[];equations=[]
    for rep,panel in enumerate(panels):
        dev=instruments(panel)
        order=permutation(rep)
        phase1=streams(rep,10,8192)
        phase2=streams(rep,11,8192)
        for name in TRAIN:
            mode='main' if name=='shuffle' else name
            first=task(phase1,dev,block,tab,phase1['pick'],phase1['fn'],mode)
            fn,means=decoder(phase1['fn'],first)
            x=diagnostic(phase2,dev,block,order,mode)
            y=task(phase2,dev,block,tab,phase2['pick'],fn,mode)
            if name=='shuffle':y=np.random.default_rng(72501+rep).permutation(y)
            model=fit(x,phase2['pick'],y)
            rules.append(dict(rep=rep,train=name,decoder=fn,decoder_means=means,model=model))
            # Save compact, raw training records for the primary model only.
            if name=='main':
                packed=np.packbits(x,axis=-1,bitorder='little').reshape(len(x),16)
                for i in range(len(x)):
                    experiences.append(dict(rep=rep,trial=i,decoder_idx=int(phase1['fn'][i]),decoder_errors=int(first[i]),
                        observations=packed[i].tobytes().hex(),chosen=int(phase2['pick'][i]),errors=int(y[i])))
    dump(out/'frozen.json',rules)
    table(out/'raw_learning.csv',experiences)
    for r in rules:
        equations.append(dict(rep=r['rep'],train=r['train'],decode=r['decoder'],
           expression=explain(r['model'],permutation(r['rep'])),score=r['model']['score']))
    table(out/'expressions.csv',equations)

def evaluate(out):
    rules=json.loads((out/'frozen.json').read_text())
    panels=json.loads((out/'instruments.json').read_text())
    bb,tabs=loss_tables(out)
    block=bb['test'];tab=tabs['test']
    codes=read(out/'codes.csv')
    byseed=[];details=[];join=[];natural=[]
    for rep,panel in enumerate(panels):
        ms=[r for r in rules if r['rep']==rep]
        device=instruments(panel)
        # Only in this evaluator do we identify which anonymous group is self.
        # Clamping the world opens a view of the pre-world controller.
        code=int(np.flatnonzero(device[1][:,0]==1)[0])
        N=512
        for phase in [20,21]:
            st=streams(rep,phase,N)
            target=st['code']^code
            order=permutation(rep)
            for label in TEST if phase==20 else ['main','reverse_drive','reverse_pay']:
                x=diagnostic(st,device,block,order,label)
                for r in ms:
                    if phase==21 and r['train']!='main':continue
                    picked,diff=choose(r['model'],x,st['tie'])
                    loss=task(st,device,block,tab,picked,r['decoder'],label)
                    good=picked==target
                    byseed.append(dict(rep=rep,phase=phase,train=r['train'],test=label,n=N,
                         picked_self=int(good.sum()),ties=int((diff==0).sum()),
                         self_strict=int(((diff!=0)&good).sum()),errors=int(loss.sum())))
                    if r['train']!='main' or phase!=20:continue
                    if label in ['main','reverse_drive','reverse_pay','no_cues']:
                        xx=np.packbits(x,axis=-1,bitorder='little').reshape(N,16)
                        for i in range(N):
                            details.append(dict(rep=rep,case=i,test=label,signals=xx[i].tobytes().hex(),
                              tiecoin=int(st['tie'][i]),selected=int(picked[i]),margin=int(diff[i]),
                              hidden_self=int(target[i]),failure=int(loss[i])))
                    if label=='main':
                        for i in range(N):
                            for side in [0,1]:
                                old=codes[1024*rep+2*i+side]
                                assert (rep,i,side)==tuple(int(old[k]) for k in ['rep','case','member'])
                                v=int(old['code'])
                                named=(v^int(st['code'][i])) if v>=0 else -1
                                verdict=int(named!=picked[i]) if v>=0 else -1
                                join.append(dict(rep=rep,case=i,truth=side,observed=named,selected=int(picked[i]),
                                    tie=int(diff[i]==0),pred=verdict,
                                    strict_pred=verdict if diff[i]!=0 else -1))
                if phase==20:
                    fn=ms[0]['decoder']
                    for name,sel,dec in [('random',st['pick'],fn),('use_I',target,fn),('use_E',1-target,fn),('no_change',st['pick'],0)]:
                        y=task(st,device,block,tab,sel,dec,label)
                        natural.append(dict(rep=rep,test=label,method=name,n=N,errors=int(y.sum())))
    table(out/'seeds.csv',byseed)
    table(out/'summary.csv',combine(byseed,['phase','train','test'],['n','picked_self','ties','self_strict','errors']))
    table(out/'comparisons.csv',combine(natural,['test','method'],['n','errors']))
    table(out/'test_cases.csv',details)
    table(out/'attribution.csv',join)
    att=[]
    for pred in ['pred','strict_pred']:
        n=len(join)
        ok=sum(x['truth']==x[pred] for x in join)
        hold=sum(x[pred]<0 for x in join)
        att.append(dict(type=pred,n=n,correct=ok,wrong=n-ok-hold,hold=hold,
                 both=sum(a[pred]==0 and b[pred]==1 for a,b in zip(join[::2],join[1::2]))))
    # Every recorded response admits an indistinguishable mirror. Pair a
    # fixed, uncalibrated guess with both physical assignments. Even with a
    # fair tie convention, exactly one of each mirror pair can be correct.
    blind=[int(z['code']) if int(z['code'])>=0 else 0 for z in codes]
    hits=sum(b==int(z['member']) for z,b in zip(codes,blind))
    dump(out/'audit.json',dict(attribution=att,blind_original=hits,blind_mirror=len(codes)-hits,
         blind_combined_n=2*len(codes),n_unresolved=sum(int(z['code'])<0 for z in codes)))
def all_steps(out):
    recover(out);train(out);evaluate(out)
if __name__=='__main__':
    out=ROOT/'results'
    if '--from-panels' not in sys.argv:recover(out)
    train(out);evaluate(out)
