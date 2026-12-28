"""Print deterministic pair and transcript counts, with an ambiguity witness."""
import csv
from collections import Counter
from itertools import combinations
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "A"))
from exp2 import complete_histories, TYPES

def encode(row):
    return sum(v << i for i, v in enumerate(row))

def positions(mask):
    return [i for i in range(32) if mask & (1 << i)]

def bits(value):
    return f"{value:032b}"[::-1]

def check_pair(a, b):
    # Fill the prefix with all differences plus the lowest unused indices.
    diff = positions(a ^ b)
    chosen = []
    for start in (0,16):
        pool = range(start, start + 16)
        d = [i for i in pool if i in diff]
        chosen.append(d + [i for i in pool if i not in d][:8-len(d)])
    qs = [q for pair in zip(*chosen) for q in pair]
    assert len(qs) == len(set(qs)) == 16
    prefix = sum(1 << q for q in qs)
    y = a ^ sum(1 << q for q in diff[:len(diff)//2])
    assert a & ~prefix == b & ~prefix == y & ~prefix
    e = (len(diff)+1)//2
    assert max(((y ^ t) & prefix).bit_count() for t in (a,b)) == e
    return [bits(a),bits(b)," ".join(map(str,qs)),''.join(bits(y)[q] for q in qs)]

def main():
    types = sorted(set(map(encode,TYPES)))
    assert len(types)==264
    dist = Counter()
    possible = Counter()
    representative = {}
    for a,b in combinations(types,2):
        delta = a ^ b
        d = delta.bit_count()
        dist[d] += 1
        if (delta & 65535).bit_count() <= 8 and (delta >> 16).bit_count() <= 8:
            possible[d] += 1
            representative.setdefault(d, (a,b))
    assert sum(dist.values())==34716
    out = csv.writer(sys.stdout,lineterminator="\n")
    out.writerow(["set","distance","error_limit","total","pairs_at_distance","eligible_at_distance","ambiguous","type_a","type_b","questions","answers"])
    for d,n in sorted(dist.items()):
        witness = check_pair(*representative[d]) if d == min(possible) else [""]*4
        out.writerow(["distance",d,"",sum(dist.values()),n,possible[d],"",*witness])
    for e in range(9):
        out.writerow(["pairs","",e,sum(dist.values()),"","",sum(n for d,n in possible.items() if d<=2*e),"","","",""])
    totals, count = Counter(), Counter()
    for p,r,qs,ys,_ in complete_histories():
        label = "missed" if p else "clean"
        totals[label] += 1
        prefix = sum(1 << q for q in qs)
        y = sum(v << q for q,v in zip(qs,ys))
        assert prefix.bit_count()==16 and (prefix & 65535).bit_count()==8
        assert ((encode(r) & prefix) ^ y).bit_count()==bool(p)
        for e in (1,2):
            projected = [t & ~prefix for t in types if ((t & prefix) ^ y).bit_count() <= e]
            count[label,e] += len(set(projected)) < len(projected)
    assert totals == {"clean":480,"missed":1300}
    for label,n in totals.items():
        for e in (1,2):
            out.writerow([label,"",e,n,"","",count[label,e],"","","",""])

if __name__ == "__main__":
    main()
