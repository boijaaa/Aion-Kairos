from common import *
rows=[]
for (x,k),ws in conflicts().items():
    pool=KEYS[k][2:]
    v=[value(x,ws,i)-best(x,ws) for i in X]
    print(x,k,pool,[v[i] for i in pool],[i for i in X if v[i]==max(v)],max(v),weight(ws))
    rows.extend((x,k,i,int(i in pool),v[i],weight(ws)) for i in X)
save('03','start key query in_pool gain copies',rows)
print(sum(weight(ws) for ws in conflicts().values()))
