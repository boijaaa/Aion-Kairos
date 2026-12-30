from fix import *
changes=[(p,q) for p,q in combinations(options(),2) if p[0]!=q[0]]
diff=compare(changes)
write_changes('07',changes,diff)
d=diff.min(1)
print(len(changes),(d>0).sum(),d.max(),(d==d.max()).sum())
for i in np.flatnonzero(d==d.max())[:5]:
    print(changes[i],diff[i])
