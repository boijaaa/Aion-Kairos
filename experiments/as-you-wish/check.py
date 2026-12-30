"""Check continuation values directly after fixing A's opening move."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

from as_you_wish import TABLES, BITS, HERE, solve, summary

def value(t, x, lock):
    # With no further offer, one round determines all positive horizons.
    moves = [0] + [b for b in BITS if not b & lock]
    return max(min(t[(x | a) & ~b] for b in moves) for a in moves)

def check():
    assert summary() == (HERE / 'results.csv').read_text()
    new = count = changed = force = 0
    for t in TABLES:
        assert solve(t, 'normal') == solve(t, 'veto') == solve(t, 'both')
        for x in range(16):
            for i in BITS:
                z = x | i
                if z == x or not t[z]:
                    continue
                offers = [value(t, z ^ j, i | j) for j in BITS
                          if j != i and z & j and t[z ^ j]]
                if not offers:
                    continue
                count += 1
                reject = value(t, z, 0)
                alt = min(value(t, z, k) for k in (0,) + BITS if not z & k)
                changed += reject > alt
                force += reject > alt and min(offers) == 0
                if reject > alt and min(offers) == 0:
                    new += all(value(t, z & ~b, 0) for b in (0,) + BITS)
    assert (count, changed, force, new) == (7044, 1800, 144, 0)
    print('eligible,refusal_flips,both_branches_lose,beats_ordinary')
    print(count, changed, force, new, sep=',')

if __name__ == '__main__':
    check()
