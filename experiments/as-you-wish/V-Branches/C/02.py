from common import *
names,a=generate()
assert (a[names.index(("min5","down","first"))]==read_public()).all()
assert sum(best(x,ws) for (x,k),ws in groups().items())==2667
rows=[]
print(len(groups()),len(conflicts()))
for (x,k),ws in conflicts().items():
    print(x,KEYS[k],ws,UP[x],wins(x,ws),ideal(x,ws))
    for w in ws:
        a=show(y for y in UP[x] if SAFE[w,y])
        print('  ',w,C[w],a)
        rows.append((x,k,show(KEYS[k]),show(UP[x]),show(wins(x,ws)),ideal(x,ws),w,F[w],C[w],a))
save('02','start key dossier moves weighted_wins oracle table family copies winning_moves',rows)
