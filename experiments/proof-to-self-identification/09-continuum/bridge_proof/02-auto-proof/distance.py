"""Derive costs from allowed single-bit moves; certify them by Bellman induction.

Only binary column types, pairwise distances, and the changeable row masks
are specified. No closed formula for the edit distance is required.
For each mask, every physical column in class i realizes precisely the
same directed edges i -> j. Thus paths in the count graph can be lifted
one step at a time, and every physical path projects to such a path.
"""
from collections import deque
from functools import lru_cache
from itertools import product
from pathlib import Path

MASKS = ('ABC', 'AB', 'AC', 'BC')
NAMES = 'ABC'
COLUMNS = tuple(product(range(2), repeat=3))
PAIRS = ((0, 1), (1, 2), (2, 0))
H = tuple('h'+str(i) for i in range(4))
G = tuple('g'+str(i) for i in range(4))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def kind(w):
    """0 for unanimous, 1..3 for the index of the unique minority."""
    for i, x in enumerate(w):
        if w.count(x) == 1:
            return i+1
    return 0


def distances(w):
    return tuple(int(w[i] != w[j]) for i, j in PAIRS)


def flip(w, r):
    return w[:r] + (1-w[r],) + w[r+1:]


def by_class(fn):
    values = []
    for i in range(4):
        group = [fn(w) for w in COLUMNS if kind(w) == i]
        require(len(group) == 2 and group[0] == group[1], ('projection', i, group))
        values.append(group[0])
    return tuple(values)


def connected(edges):
    visited = {0}
    for _ in range(3):
        visited.update(j for i, j in edges if i in visited)
    return len(visited) == 4


@lru_cache(None)
def graph(mask):
    move = by_class(lambda w: tuple(kind(flip(w, NAMES.index(r))) for r in mask))
    edges = tuple(sorted({(i,j) for i,targets in enumerate(move) for j in targets}))
    require(all((j,i) in edges for i,j in edges) and connected(edges), ('graph',mask))
    # Simple paths have at most 3 edges. Hence |p_i| <= 3 when p_0 = 0.
    feasible = []
    retained = []
    for tail in product(range(-3,4), repeat=3):
        p = (0,) + tail
        if all(abs(p[i]-p[j]) <= 1 for i,j in edges):
            feasible.append(p)
            # A disconnected tight-edge component not containing 0 can
            # shift up/down by 1. Either direction weakly improves any
            # linear objective; shifting to the first new tight edge
            # reduces component count. Bellman is checked after pruning.
            if connected([(i,j) for i,j in edges if abs(p[i]-p[j]) == 1]):
                retained.append(p)
    require(retained, ('no potential', mask))
    return edges, tuple(feasible), tuple(retained)


def plus(terms):
    terms = list(terms)
    if not terms:
        return '0'
    if len(terms) == 1:
        return terms[0]
    return '(+ ' + ' '.join(terms) + ')'


def peak(terms):
    if len(terms) == 1:
        return terms[0]
    i = len(terms)//2
    return f'(distMax {peak(terms[:i])} {peak(terms[i:])})'


def linear(p):
    return plus(f'(* {abs(v)} (- {a} {b}))' for v,h,g in zip(p,H,G) if v
                for a,b in [(h,g) if v > 0 else (g,h)])


def define_prices(masks):
    text = ['(define-fun distMax ((v Int) (w Int)) Int (ite (>= v w) v w))']
    params = ' '.join(f'({v} Int)' for v in H+G)
    for mask in masks:
        expr = peak([linear(p) for p in graph(mask)[2]])
        text.append(f'(define-fun price{mask} ({params}) Int\n  {expr})')
    return '\n'.join(text) + '\n'


def definitions():
    """Append the four price definitions after the caller's set-logic."""
    return define_prices(MASKS)


def nonnegative(names):
    return ''.join(f'(declare-const {v} Int)\n(assert (>= {v} 0))\n' for v in names)


def goal_query():
    costs = by_class(distances)
    sides = [plus(h for i,h in enumerate(H) if costs[i][r]) for r in range(3)]
    ab,bc,ca = sides
    actual = f'(and (= {ab} {bc}) (= {bc} {ca}) (> {ab} 0))'
    target = '(and (> h1 0) (= h1 h2) (= h2 h3))'
    statement = f'(and (= {actual} {target}) (=> {actual} (= {ab} (* 2 h1))))'
    return ('; Counterexample to the positive equilateral goal projection\n'
            '(set-logic QF_LIA)\n' + nonnegative(H)
            + f'(assert (not {statement}))\n(check-sat)\n')


def bellman_query(mask):
    """For arbitrary count vectors h and g of equal mass, test the descent rule."""
    edges = graph(mask)[0]
    prefix = (f'; Counterexample to the Bellman equations for {mask}\n'
              '(set-logic QF_LIA)\n' + define_prices([mask]) + nonnegative(H+G)
              + f'(assert (= {plus(H)} {plus(G)}))\n')
    def price(h):
        return f"(price{mask} {' '.join(tuple(h)+G)})"
    eq = '(and ' + ' '.join(f'(= {a} {b})' for a,b in zip(H,G)) + ')'
    prefix += f'(define-fun here () Int {price(H)})\n(define-fun same () Bool {eq})\n'
    checks = ['(>= here 0)', '(= (= here 0) same)']
    descent = []
    for i,j in edges:
        neighbor = list(H)
        neighbor[i] = f'(- {H[i]} 1)'
        neighbor[j] = f'(+ {H[j]} 1)'
        successor = f'step{i}{j}'
        prefix += f'(define-fun {successor} () Int {price(neighbor)})\n'
        legal = f'(> {H[i]} 0)'
        checks.append(f'(=> {legal} (<= here (+ 1 {successor})))')
        descent.append(f'(and {legal} (= here (+ 1 {successor})))')
    checks.append('(or same\n    ' + '\n    '.join(descent) + ')')
    return prefix + '(assert (not (and\n  ' + '\n  '.join(checks) + ')))\n(check-sat)\n'


def physical_checks(max_n=5):
    """Compare learned prices with direct multi-source BFS on raw binary matrices."""
    rows = []
    for n in range(3,max_n+1):
        width = 1 << n
        count = width**3
        goals = []
        hist = []
        for state in range(count):
            v = [(state >> (n*r)) & (width-1) for r in range(3)]
            a,b,c = ((v[i]^v[j]).bit_count() for i,j in PAIRS)
            cols = [kind(tuple((v[r]>>j)&1 for r in range(3))) for j in range(n)]
            h = tuple(cols.count(t) for t in range(4))
            hist.append(h)
            require((a == b == c > 0) == (h[1] == h[2] == h[3] > 0), ('goal',n,state))
            if a == b == c > 0:
                goals.append(state)
        targets = set(hist[s] for s in goals)
        for mask in MASKS:
            moves = [1 << (n*NAMES.index(r)+j) for r in mask for j in range(n)]
            d = [-1]*count
            for s in goals:
                d[s]=0
            todo = deque(goals)
            while todo:
                s = todo.popleft()
                for bit in moves:
                    t = s ^ bit
                    if d[t] == -1:
                        d[t] = d[s]+1
                        todo.append(t)
            potentials = graph(mask)[2]
            predicted = {h:min(max(sum(v*(hi-gi) for v,hi,gi in zip(p,h,g))
                                     for p in potentials) for g in targets) for h in set(hist)}
            require(all(d[s] == predicted[h] for s,h in enumerate(hist)), ('physical',mask,n))
        rows.append(dict(n=n,matrices=count,goals=len(goals),masks=len(MASKS)))
    return rows


def certify(solve, out):
    """Pass each independent query to solve and require a negative answer."""
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    info = dict(classes=by_class(distances), physical=physical_checks(), graphs={}, checks={})
    def check(stem, text):
        path=out/(stem+'.smt2')
        path.write_bytes(text.encode('ascii'))
        result=solve(text)
        require(result=='unsat', (stem,result))
        info['checks'][stem]=result
    check('distance_goal',goal_query())
    for mask in MASKS:
        edges,all_p,kept=graph(mask)
        info['graphs'][mask]=dict(edges=edges,feasible=all_p,potentials=kept)
        check('distance_'+mask,bellman_query(mask))
    return info
