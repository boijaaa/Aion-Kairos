"""Independent verification by multi-source breadth-first search.

A binary column belongs to one of four classes, listed as (unanimous, A,
B, C). In a named class only that row differs. For each of the other
classes there is exactly one single-bit change that reaches it. This holds
for both complementary orientations of every class. Distances here are
therefore computed on the graph of histograms, WITHOUT a formula choosing
the optimal equilateral side length. Outputs have fixed row and column order.

Python 3.10+, standard library. Example: python oracle.py --out results
"""
import argparse
import csv
from collections import defaultdict, deque
from itertools import permutations
from math import comb
from pathlib import Path


def histograms(n):
    for u in range(n + 1):
        for a in range(n - u + 1):
            for b in range(n - u - a + 1):
                yield (u, a, b, n - u - a - b)


def neighbors(h):
    for i, j in permutations(range(4), 2):
        if h[i]:
            g = list(h)
            g[i] -= 1
            g[j] += 1
            yield tuple(g)


def bfs(n):
    """Return distances and sets of nearest positive equilateral histograms."""
    goals = [(n - 3 * k, k, k, k) for k in range(1, n // 3 + 1)]
    distance = {g: 0 for g in goals}
    nearest = {g: {g} for g in goals}
    q = deque(goals)
    while q:
        h = q.popleft()
        step = distance[h] + 1
        for g in neighbors(h):
            if g not in distance:
                distance[g] = step
                nearest[g] = set()
                q.append(g)
            # BFS finishes every predecessor level before popping a child.
            if distance[g] == step:
                nearest[g].update(nearest[h])
    assert len(distance) == comb(n + 3, 3)
    return distance, nearest


def permutations_of_multiset(counts):
    prod = 1
    total = 0
    for m in counts:
        total += m
        prod *= comb(total, m)
    return prod


def endpoint_count(h, goal, steps):
    """Count labeled output triples, not the possible orders of the flips.

    Each changed column must leave a surplus class and enter a deficit
    class. Any detour or second change in a column would be nonminimal.
    Choose all leaving columns, then assign the destination classes.
    """
    count = 1
    deficits = []
    for old, new in zip(h, goal):
        if old > new:
            count *= comb(old, old - new)
        elif old < new:
            deficits.append(new - old)
    assert sum(deficits) == steps
    return count * permutations_of_multiset(deficits)


def direct_dp(h):
    """Small-width check with all eight binary output choices per column.

    A single representative of each input class is sufficient: complementing
    any input column bijects its candidate outputs, preserving all distances.
    This check uses neither histogram edges nor the endpoint counting rule.
    """
    reps = (0, 4, 2, 1)
    options = [(x, tuple(((x >> i) ^ (x >> j)) & 1
                         for i, j in ((2, 1), (1, 0), (2, 0))))
               for x in range(8)]
    states = {(0, 0, 0): (0, 1)}
    for x, multiplicity in zip(reps, h):
        for _ in range(multiplicity):
            nxt = {}
            for (a, b, c), (cost, ways) in states.items():
                for y, (i, j, k) in options:
                    key = (a + i, b + j, c + k)
                    d = cost + (x ^ y).bit_count()
                    prev = nxt.get(key)
                    if prev is None or d < prev[0]:
                        nxt[key] = (d, ways)
                    elif d == prev[0]:
                        nxt[key] = (d, ways + prev[1])
            states = nxt
    valid = [v for (a, b, c), v in states.items() if a == b == c > 0]
    best = min(v[0] for v in valid)
    return best, sum(ways for d, ways in valid if d == best)


def summarize(n, check_dp=False):
    distances, roots = bfs(n)
    groups = defaultdict(lambda: [0, 0])
    for h in histograms(n):
        d = distances[h]
        count = sum(endpoint_count(h, g, d) for g in roots[h])
        if check_dp:
            assert direct_dp(h) == (d, count), (h, d, count)
        u, a, b, c = h
        orders = permutations_of_multiset(h)
        # Any of the n columns can be complemented in general. For A < B < C
        # only the u unanimous columns admit a choice between 000 and 111.
        weights = {'all': orders * 2**n}
        if b == 0 and a and c:
            weights['chain'] = orders * 2**u
        for scope, weight in weights.items():
            record = groups[scope, d]
            record[0] += weight
            record[1] += weight * count
    assert sum(v[0] for (s, _), v in groups.items() if s == 'all') == 8**n
    assert sum(v[0] for (s, _), v in groups.items() if s == 'chain') == 4**n - 2 * 3**n + 2**n
    for (scope, d), (inputs, targets) in sorted(groups.items()):
        yield n, scope, d, inputs, targets


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, default=Path('results'))
    ap.add_argument('--limit', type=int, default=12, help='largest width, inclusive')
    ap.add_argument('--check-to', type=int, default=8, help='also verify via full column DP through this width')
    opt = ap.parse_args()
    if opt.limit < 3:
        ap.error('--limit must be at least 3')
    opt.out.mkdir(parents=True, exist_ok=True)
    path = opt.out / 'oracle.csv'
    with path.open('w', encoding='utf-8', newline='') as fh:
        writer = csv.writer(fh, lineterminator='\n')
        writer.writerow(('width', 'scope', 'minimum', 'inputs', 'targets'))
        for n in range(3, opt.limit + 1):
            writer.writerows(summarize(n, n <= opt.check_to))
    print(f'BFS verified widths 3..{opt.limit}. Independent column DP through {min(opt.limit, opt.check_to)}. Wrote {path}.')


if __name__ == '__main__':
    main()
