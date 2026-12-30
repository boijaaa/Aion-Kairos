from collections import Counter
from itertools import combinations
import csv
from hypotheses import ROOT, INDEX, X, generate

DEPTHS=range(2,6)
def main():
    with open(ROOT / 'public.csv', newline='') as source:
        lines=csv.reader(source)
        next(lines)
        data=Counter((x,INDEX[tuple(k)]) for x,*k in (map(int,row) for row in lines))
    print('rows',sum(data.values()),'unique',len(data))
    names, policies = generate()
    tables={d: policies[names.index(('min'+str(d),'down','first'))] for d in DEPTHS}
    counts={d: Counter((x,int(row[x])) for row in a for x in X) for d,a in tables.items()}
    for d in DEPTHS:
        print('public unmatched', d, sum((data-counts[d]).values()),'simulated unmatched',sum((counts[d]-data).values()))
    for a,b in combinations(DEPTHS,2):
        print(a,b,'observable unmatched',sum((counts[a]-counts[b]).values()),'different choices',int((tables[a]!=tables[b]).sum()))

if __name__=='__main__':
    main()
