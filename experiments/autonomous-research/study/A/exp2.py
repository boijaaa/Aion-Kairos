from collections import Counter
from common import ALL, TYPES, ask, keep, members, save, unique

def complete_histories():
    for p in range(17):
        for r in TYPES:
            qs, ys, s = (), (), ALL
            for i in range(1,17):
                q = ask(s, (i-1)%2, qs)
                y = r[q] ^ (i == p)
                qs, ys = qs+(q,), ys+(y,)
                s = keep(s, q, y)
                if not s:
                    break
            else:
                assert unique(s)
                yield p, r, qs, ys, s

def alternatives(qs, ys):
    changes = {}
    for i in range(len(qs)):
        s = ALL
        for j, (q, y) in enumerate(zip(qs, ys)):
            s = keep(s, q, y ^ (i == j))
        changes.update({TYPES[k]: i+1 for k in members(s)})
    return changes

if __name__ == "__main__":
    groups = {"clean": Counter(), "missed": Counter()}
    for p, r, qs, ys, s in complete_histories():
        alt = alternatives(qs, ys)
        if p:
            assert alt[r] == p
        c = groups["missed" if p else "clean"]
        c["n"] += 1
        c["none" if not alt else "one" if len(alt)==1 else "multiple"] += 1
        c["unique_position"] += int(len(set(alt.values()))==1)
        c["max_types"] = max(c["max_types"], len(alt))
    assert groups["missed"]["n"] == 1300 and groups["clean"]["n"] == 480
    save(2, [dict(group=name, **{k:c[k] for k in ("n","none","one","multiple","unique_position","max_types")})
             for name, c in groups.items()])
