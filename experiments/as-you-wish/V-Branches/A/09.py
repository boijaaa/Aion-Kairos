from mixed import *
from itertools import combinations
p=np.load('p.npy')[0]
score=get_score()
pub=per_order()
states=[x for x in X if x.bit_count()==2]
mu=(pub*score).sum(2)*1088
null=(p*score).sum(1)*1088
base=mu[:,states].mean(1).min()
rows=[]
for count in range(1,7):
    for sub in combinations(states,count):
        means=mu[:,sub].mean(1)
        rows.append([count,' '.join(map(str,sub)),null[list(sub)].mean(),means.min(),means.max(),means.min()/base,int(means.min()>=.99*base)])
write(9,'size states null_mean minimum maximum relative_to_all meets_target',rows)
for count in range(1,7):
    group=[r for r in rows if r[0]==count]
    print(max(group,key=lambda r:r[3]),sum(row[-1] for row in group))
print([r for r in rows if r[0]==2 and r[-1]])
