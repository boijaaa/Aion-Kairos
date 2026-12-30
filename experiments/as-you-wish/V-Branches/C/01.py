from common import *
rows=[]
data=list(trials())
assert len({(w,x) for w,x,*_ in data})==68*16
for x in X:
    a=[(w,b) for w,u,k,b,y in data if x==u]
    base=sum(C[w]*b for w,b in a)
    oracle=sum(C[w]*can(w,x) for w,b in a)
    rows.append((x,base,oracle,oracle-base,480-oracle,sum(can(w,x)-b for w,b in a)))
save('01','start base oracle gap impossible gap_types',rows)
print(*rows,sep='\n')
print([sum(c) for c in zip(*rows)][1:])
