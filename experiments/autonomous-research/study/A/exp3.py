from collections import Counter
from functools import cache
from math import inf
from common import TYPES, members, save
from exp2 import complete_histories, alternatives

@cache
def depth(answers, allowed):
    # Each bit in a mask represents a distinct possible 32-answer pattern.
    columns = tuple(sum(r[q] << i for i,r in enumerate(answers)) for q in allowed)

    @cache
    def solve(mask):
        if mask.bit_count() < 2:
            return 0
        # Collapse complementary or repeated splits. An already asked question
        # cannot split a child any further, so the mask is sufficient.
        left = {min(mask & col, mask & ~col) for col in columns} - {0}
        return min((1 + max(solve(l), solve(mask ^ l)) for l in left), default=inf)
    result = solve((1 << len(answers)) - 1)
    solve.cache_clear()
    return result

if __name__ == "__main__":
    all_q = tuple(range(32))
    counts = {(g,k): Counter() for g in ("clean","missed") for k in ("repeat","fresh","both")}
    for p,r,qs,ys,s in complete_histories():
        patterns = tuple(sorted(set(alternatives(qs,ys)) | {TYPES[j] for j in members(s)}))
        assert r in patterns
        for k, allowed in (("repeat",tuple(sorted(qs))), ("fresh",tuple(q for q in all_q if q not in qs)), ("both",all_q)):
            d = depth(patterns, allowed)
            assert k!="both" or d!=inf
            counts["missed" if p else "clean", k][d] += 1
    rows = []
    for (g,k), c in counts.items():
        rows.append(dict(group=g, questions=k, n=c.total(), within2=sum(c[i] for i in range(3)),
                         within4=sum(c[i] for i in range(5)), solvable=c.total()-c[inf],
                         impossible=c[inf], max_finite=max(i for i in c if i!=inf),
                         **{f"d{i}":c[i] for i in range(14)}))
    save(3, rows)
