"""NL-SIE adapter for the paired 32-question experiment.

Only the shared circuit grammar and the surviving answer types are used.
No target row, condition label, or other agent's state enters this policy.
"""

from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations, product

if __package__:
    from .nlsie.structural_memory import AND, OR, Rule, expand, infer, signature
else:
    from nlsie.structural_memory import AND, OR, Rule, expand, infer, signature


# Aion-Kairos x encodes ABCD from most to least significant bit. NL-SIE's
# ASSIGNMENTS table has A as the least significant bit, so reverse four bits.
_ORDER = tuple(int(f"{x:04b}"[::-1], 2) for x in range(16))
_INPUTS = tuple(sum(((x >> s) & 1) << x for x in range(16)) for s in (3, 2, 1, 0))


def _evaluate(rules, flip):
    """Propagate all 16 rows in parallel, flipping a gate before downstream use."""
    wires = list(_INPUTS)
    for rule in rules:
        a, b = wires[rule.left], wires[rule.right]
        value = (a & b) if rule.op == AND else (a | b)
        wires.append(value ^ (0xFFFF if flip == rule.gate else 0))
    return wires[-1]


@lru_cache(maxsize=1)
def circuits():
    """Return (answer type, first-gate effect mask, second-gate effect mask)."""
    rows = []
    for p, q, ops in product(combinations(range(4), 2), combinations(range(5), 2),
                             product((AND, OR), repeat=3)):
        rules = tuple(Rule(0, i, *pair, op)
                      for i, (pair, op) in enumerate(zip((p, q, (4, 5)), ops)))
        restored = expand(0, signature(rules))
        normal = infer({r.gate: r for r in restored})
        y = sum(int(normal[j]) << x for x, j in enumerate(_ORDER))
        assert rules == restored and y == _evaluate(restored, None)
        first = y ^ _evaluate(restored, 0)
        second = y ^ _evaluate(restored, 1)
        rows.append((y | ((first | second) << 16), first, second))
    return tuple(rows)


MULT = Counter(row[0] for row in circuits())


def _index():
    """Bit i in each mask denotes circuit i, including duplicate answer types."""
    members = defaultdict(int)
    for i, (sheet, _, _) in enumerate(circuits()):
        members[sheet] |= 1 << i
    yes = tuple(sum(mask for sheet, mask in members.items() if sheet >> q & 1)
                for q in range(32))
    actions = []
    for x in range(16):
        first = sum(1 << i for i, (_, a, _) in enumerate(circuits()) if a >> x & 1)
        second = sum(1 << i for i, (_, _, b) in enumerate(circuits()) if b >> x & 1)
        none = ((1 << len(circuits())) - 1) ^ (first | second)
        actions.append((first, second, none))
    return dict(members), yes, tuple(actions)


_MEMBERS, _YES, _ACTIONS = _index()


@lru_cache(maxsize=65536)
def _hits(mask):
    """Best number of correct one-gate decisions across all rows and inputs."""
    score = 0
    for a, b, none in _ACTIONS:
        score += max((mask & a).bit_count(), (mask & b).bit_count(),
                     (mask & none).bit_count())
    return score


@lru_cache(maxsize=16384)
def _rank(pool, seat):
    # MAP under a uniform prior over circuits. Use opposite tie orders by seat.
    sign = 1 if seat else -1
    guess = max(pool, key=lambda s: (MULT[s], sign * s))
    mask = sum(_MEMBERS[s] for s in pool)
    scores = []
    for q, ones in enumerate(_YES):
        yes = mask & ones
        no = mask ^ yes
        if yes and no:
            # Same baseline and denominator for each q. A balanced split of
            # circuit mass maximizes binary information gain when scores tie.
            score = _hits(yes) + _hits(no)
            scores.append((score, yes.bit_count() * no.bit_count(), sign * q, q))
    scores.sort(reverse=True)
    return guess, tuple(row[-1] for row in scores)


def rank(pool, history, seat):
    """Rank all informative questions. Past answers are summarized by pool."""
    return _rank(pool, seat)
