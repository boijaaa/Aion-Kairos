from common import *
from itertools import product
from fractions import Fraction as Q

def policies(x,k,ws):
    moves=UP[x]
    # A leaf stops after the first response or names a move for each second response.
    branches=[(a,) for a in moves]+list(product(moves,repeat=2))
    yield (0,0,0,-1,(),())
    for i in sorted(set(KEYS[k][2:])|{5,6}):
        for a,b in product(branches,repeat=2):
            v0=v1=-10000*best(x,ws)
            num=100*weight(ws)
            for r,arm in enumerate((a,b)):
                for w in ws:
                    mass=C[w]*(85 if T[w][i]==r else 15)
                    if len(arm)==1:
                        z=100*mass*int(SAFE[w,arm[0]])
                        v0+=z
                        v1+=z
                    else:
                        num+=mass
                        v0+=mass*sum((85 if T[w][i]==s else 15)*int(SAFE[w,y]) for s,y in enumerate(arm))
                        v1+=100*mass*int(SAFE[w,arm[r]])
            yield v0,v1,-num,i,a,b

rows=[]
evaluated=[]
for (x,k),ws in conflicts().items():
    opts=list(policies(x,k,ws))
    base=max(a for a,b,n,i,l,r in opts if len(l)<=1 and len(r)<=1)
    fixed=max(opts,key=lambda row: (row[0],row[2]))
    assert all(b<=base for a,b,*_ in opts)
    bound=max([Q(a-base,a-b) for a,b,*_ in opts if a>base] or [Q(0)])
    print(x,k,fixed,bound,float(bound))
    evaluated.append((x,k,opts,base,fixed,bound))
probes=sorted({Q(i,10) for i in range(11)}|{r[-1] for r in evaluated})
for x,k,opts,base,fixed,bound in evaluated:
    def gain(row,rho):
        return ((1-rho)*row[0]+rho*row[1])/10000
    for rho in probes:
        fit=max(opts,key=lambda row:(gain(row,rho),row[2]))
        rows.append((x,k,str(rho),str(bound),float(gain(fixed,rho)),float(gain(fit,rho)),fit[3],show(fit[4]),show(fit[5])))
for rho in sorted({r[2] for r in rows}, key=Q):
    print(rho,[sum(r[j] for r in rows if r[2]==rho) for j in (4,5)])
save('09','start key correlation threshold fixed_gain refit_gain refit_query branch0 branch1',rows)
