from base import *
from itertools import combinations

def options():
    return [(x,y) for x in X if len(UP[x])>1 for y in UP[x]]

def trials(changes):
    for w,t,ids,ms in worlds():
        # Two dossiers with identical posterior give identical scores.
        # Retain the earliest legal dossier among duplicates.
        earliest={}
        for k,m in zip(ids,ms):earliest.setdefault(m,k)
        keys=np.array(list(earliest.values()))
        a=np.array([self_moves(m) for m in earliest],dtype=np.int8)
        models=np.broadcast_to(a,(len(changes),*a.shape)).copy()
        for i,c in enumerate(changes):
            for x,y in c:models[i,:,x]=y
        v=list(scores(t,models.reshape(-1,16)))
        yield np.array([keys[s.reshape(models.shape).argmin(1)] for s in v])

def compare(changes):
    diff=np.zeros((len(changes),4),dtype=int)
    for panels in trials(changes):
        diff+=(panels[:-1]!=panels[1:]).sum(2).T
    return diff

def write_changes(name,changes,diff):
    report(name,'fixed d12 d23 d34 d45',[[','.join(f'{x}>{y}' for x,y in c),*row] for c,row in zip(changes,diff)])
    print((diff>0).sum(0),diff.max(0),diff.sum(0))
