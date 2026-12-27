"""Evaluate the same decision with and without the self verdict. No fitting."""
if not __debug__:
    raise SystemExit("Checks require assertions. Disable -O and PYTHONOPTIMIZE.")

from pathlib import Path
import numpy as np
import csv,gzip
out=Path('results')
def save(name,rows):
    with open(out/name,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
    with gzip.open(out/'hist.csv.gz','rt') as f:
        raw=list(csv.reader(f))[1:]
    mode=np.array([r[0] for r in raw]*2)
    mat=np.array([r[1:] for r in raw]*2,dtype=np.int64).T
    role=np.repeat([0,1],len(raw))
    order,ea,eb=mat[:3];w=mat[-1]
    self_e=np.where(role,eb,ea);peer_e=np.where(role,ea,eb)
    n=len(w)
    allrows=[];splits=[];byorder=[];byrole=[]
    for stage,start in [(12,3),(18,9)]:
        a,b,m,da,db,dab=mat[start:start+6]
        own=np.where(role,b,a);peer=np.where(role,a,b)
        md_self=np.where(role,db,da);md_peer=np.where(role,da,db)
        for threshold in (1,2,3):
            # At least threshold mistakes fails the test.
            x=self_e>=threshold; y=peer_e>=threshold
            # no own verdict vs own verdict forced to fail, then use x
            base=np.where(y,own,m)
            if_fail=np.where(y,m,peer)
            both=np.where(x,if_fail,base)
            assert np.array_equal(*np.split(both,2))
            changed=x & (np.where(y,md_self,md_peer)>0)
            assert np.all((base==both)|changed)
            fix=(base>0)&(both==0);harm=(base==0)&(both>0)
            for method in ('ordinary','random'):
                sub=mode==method
                attr=dict(probes=method,stage=stage,threshold=threshold)
                # Expected outcome after permuting self flags independently
                # within each order x role x peer verdict, preserving flag counts.
                group=4*order+2*role+y
                prob=(np.bincount(group,weights=w*sub*x)/np.maximum(1,np.bincount(group,weights=w*sub)))[group]
                sham=prob*(if_fail==0)+(1-prob)*(base==0)
                # Expected outcomes with uniform tie breaking over own / peer.
                fair=((own==0).astype(float)+(peer==0))/2
                fbase=np.where(y,own==0,fair);fboth=np.where(x==y,fair,np.where(x,peer==0,own==0))
                def tab(mask):
                    weights=w*mask
                    cnt=int(weights.sum())
                    def num(z):return int((weights*z).sum())
                    def pct(z):return 100*(weights*z).sum()/cnt
                    return dict(**attr,n=cnt,fix=num(fix),harm=num(harm),changed=num(changed),
                             no_audit=pct(m==0),peer_only=pct(base==0),both=pct(both==0),
                             diff_pp=100*(num(fix)-num(harm))/cnt,shuffled=pct(sham),
                             fair_peer=pct(fbase),fair_both=pct(fboth),
                             peer_bit=100-pct(base)/14,both_bit=100-pct(both)/14,
                             same_heldout=num(dab==0),agree_wrong=num((dab==0)&(own>0)))
                r=tab(sub);assert r['n']==36559760
                allrows.append(r)
                if threshold==1:
                    for i in range(20):
                        z=tab(sub&(order==i))
                        byorder.append(dict(order=i,**z))
                        if stage==18 and method=='ordinary':
                            ref=list(csv.DictReader(open('published.csv')))
                            assert abs(100-z['no_audit']-float(ref[i]['A']))<.00000501
                    for h in (0,1):
                        byrole.append(dict(role='AB'[h],**tab(sub&(role==h))))
                    for i in (0,1):
                        for j in (0,1):
                            splits.append(dict(self_failed=i,peer_failed=j,**tab(sub&(x==i)&(y==j))))
    save('summary.csv',allrows);save('by_order.csv',byorder)
    save('by_verdict.csv',splits);save('by_role.csv',byrole)
    for r in allrows:
        print(' '.join(str(round(x,5)) if isinstance(x,float) else str(x) for x in r.values()))
    for r in allrows:
        if r['threshold']==1:
            diffs=[z['diff_pp'] for z in byorder if z['stage']==r['stage'] and z['probes']==r['probes']]
            print(r['stage'],r['probes'],sum(d>0 for d in diffs),sum(d<0 for d in diffs),min(diffs),max(diffs))
if __name__=='__main__':main()
