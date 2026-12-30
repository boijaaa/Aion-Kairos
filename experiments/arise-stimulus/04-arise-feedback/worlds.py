"""Held-out nonconstant monotone rules on four binary features, up to permutation.

The table order is 0000, 0001, ..., 1111 as in attendance.features.
Nxxxx encodes the lexicographically least table in an orbit, with 0000 as MSB.
Only input permutations are identified. Dualization is not a permutation.
"""
from itertools import permutations, product

_POINTS = tuple(product((0, 1), repeat=4))
_MAPS = tuple(tuple(_POINTS.index(tuple(x[i] for i in p)) for x in _POINTS)
              for p in permutations(range(4)))
_EDGES = tuple((i, i | bit) for i in range(16) for bit in (1, 2, 4, 8)
               if not (i & bit))


def _least(table):
    return min(tuple(table[j] for j in p) for p in _MAPS)


def novel():
    """Return one canonical list of 16 ints per previously unused rule family."""
    # The six visit rules, in the same order as attendance.visit.
    previous = zip(*((c and r, e or g, int(c + r + g >= 2), r or (c and e),
                      (g or c) and e, (e and r) or (g and c))
                     for e, r, c, g in _POINTS))
    known = {_least(t) for t in previous}
    # Monotonicity and nonconstancy fix the bottom and top values.
    families = set()
    for middle in product((0, 1), repeat=14):
        t = (0,) + middle + (1,)
        if all(t[i] <= t[j] for i, j in _EDGES):
            families.add(_least(t))
    assert len(known) == 6 and known <= families and len(families) == 28
    return {'N%04X' % int(''.join(map(str, t)), 2): list(t)
            for t in sorted(families - known)}
