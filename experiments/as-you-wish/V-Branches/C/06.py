from common import *
rows=[]
for p in range(51):
    scores=[]
    for menu in menus:
        total=0
        for (x,k),ws in conflicts().items():
            vals={i:noisy(x,ws,i,p) for i in sorted(set(menu)|set(KEYS[k][2:]))}
            v=max(vals.values())-100*best(x,ws)
            assert v>=0
            total+=v
            rows.append((p,show(menu),x,k,v/100,show(i for i in vals if vals[i]==max(vals.values()))))
        scores.append(total/100)
    if p%5==0 or len(set(scores))>1:print(p,scores)
save('06','flip_percent menu start key expected_gain top_queries',rows)
