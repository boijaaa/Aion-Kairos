"""Shared operations on the v0.6 circuit dictionary."""
from circuit import ALL, M, Q, R, choose, keep

ids = range(len(R))
positions = range(6)
own = (False, False)

def first(j, flip):
    """Filter by at most one mismatch during acquisition, exactly one after it."""
    zero, one, seen = ALL, 0, []
    for t in positions:
        q = choose(zero | one, t % 2, own, seen)
        seen.append(q)
        y = R[j][q] ^ (t == flip)
        one = keep(one, q, y) | keep(zero, q, 1-y)
        zero = keep(zero, q, y)
    assert one & (1 << j)
    return one, seen

def path(j, s, seen, allow, steps=10):
    used = set() if allow else set(seen)
    for t in range(steps + 1):
        assert (s >> j) & 1
        yield s, len(used.intersection(seen)) if allow else 0
        if t < steps:
            q = choose(s, t % 2, own, used)
            used.add(q)
            s = keep(s, q, R[j][q])

def resolved(s):
    return all((m & s) in (0,s) for m in M)

def cases():
    for j in ids:
        for flip in positions:
            yield j, flip, *first(j,flip)
