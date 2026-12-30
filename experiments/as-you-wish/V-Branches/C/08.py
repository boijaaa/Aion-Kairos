from common import *
from itertools import product

def outcome(x,ws,i,repeat):
    total=0
    num=100*weight(ws)
    for r in (0,1):
        m={w:C[w]*(85 if T[w][i]==r else 15) for w in ws}
        def opt(h):
            return max(sum(h[w]*int(SAFE[w,y]) for w in ws) for y in UP[x])
        if r in repeat:
            num+=sum(m.values())
            total+=sum(opt({w:m[w]*(85 if T[w][i]==s else 15) for w in ws}) for s in (0,1))
        else:total+=100*opt(m)
    return total,-num,i,repeat

rows=[]
for budget in (1,2):
    opts=[()] if budget==1 else [(),(0,),(1,),(0,1)]
    for (x,k),ws in conflicts().items():
        actions=[(10000*best(x,ws),0,-1,())]
        for i,repeat in product(sorted(set(KEYS[k][2:])|{5,6}),opts):
            actions.append(outcome(x,ws,i,repeat))
        z,n,i,repeat=max(actions,key=lambda t:t[:2])
        rows.append((budget,x,k,i,show(repeat),(z-10000*best(x,ws))/10000,-n/100))
        print(rows[-1])
    print(sum(r[-2] for r in rows if r[0]==budget),sum(r[-1] for r in rows if r[0]==budget))
save('08','budget start key query repeat_if expected_gain expected_tests',rows)
