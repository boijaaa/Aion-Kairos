"""SIE question policy. Inputs are local candidate sheets and past question IDs."""

from functools import lru_cache

if __package__:
    from .sie.core import Action, Edge, Explorer, Model, State
    from .sie.sesm import novelty, pattern
else:
    from sie.core import Action, Edge, Explorer, Model, State
    from sie.sesm import novelty, pattern


def _patterns():
    # q = (mode, A, B, C, D) in high-to-low bit order. This graph describes
    # questions only. It has no circuit outputs, gate wiring or target labels.
    axes = ("D", "C", "B", "A", "mode")
    edges = tuple(Edge(f"{axis}={bit}", axis, 2 * bit - 1)
                  for axis in axes for bit in (0, 1))
    values = {axis: 0.5 for axis in axes}
    values.update({edge.source: 0.0 for edge in edges})
    start = State(values, edges)
    explorer = Explorer(Model(start, horizon=1, damping=0.25))
    for q in range(32):
        deltas = {f"{axis}={(q >> i) & 1}": 1.0 for i, axis in enumerate(axes)}
        result = explorer.evaluate(Action(f"ask:{q}", deltas))
        yield frozenset(pattern(start, result))


_PATTERNS = tuple(_patterns())
_DISTANCE = tuple(tuple(novelty(p, (h,)) for h in _PATTERNS) for p in _PATTERNS)


@lru_cache(maxsize=8192)
def _novelties(history):
    # N = 1 - max Jaccard similarity = minimum pairwise novelty.
    return tuple(min((row[h] for h in history), default=1.0) for row in _DISTANCE)


@lru_cache(maxsize=32768)
def _summary(pool):
    # The two seats choose opposite endpoints among equally central sheets.
    total = tuple(sum((x ^ y).bit_count() for y in pool) for x in pool)
    best = min(total)
    low = pool[total.index(best)]
    high = pool[-1 - total[::-1].index(best)]
    sizes = tuple(sum((x >> q) & 1 for x in pool) for q in range(32))
    balance = tuple(min(n, len(pool) - n) for n in sizes)
    return (low, high), balance


@lru_cache(maxsize=32768)
def rank(pool, history, seat):
    """Return (one candidate sheet, all discriminating questions in priority order).

    pool is a nonempty sorted tuple of distinct 32-bit unsigned integers.
    history contains question IDs only. Seat 0 breaks ties low and 1 high.
    """
    if len(pool) == 1:
        return pool[0], ()
    medoids, balance = _summary(pool)
    freshness = _novelties(tuple(sorted(set(history))))
    sign = 1 if seat == 0 else -1
    order = sorted((q for q, size in enumerate(balance) if size),
                   key=lambda q: (-freshness[q], -balance[q], sign * q))
    return medoids[seat], tuple(order)
