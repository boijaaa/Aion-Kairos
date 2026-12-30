"""As You Wish. Exact finite game, Python 3.10+, standard library."""
from functools import lru_cache
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
ROWS = run_path(str(HERE.parent / 'three-abilities' / 'circuit.py'))['R']
TABLES = [row[:16] for row in ROWS]
BITS = (8, 4, 2, 1)
MODES = ('normal', 'accept', 'veto', 'fallback', 'both', 'direct')


@lru_cache(None)
def solve(table, mode, rounds=5):
    """Return A's value for each initial input. B minimizes. Offer ties have equal value."""
    if mode not in MODES or rounds < 0:
        raise ValueError((mode, rounds))

    @lru_cache(None)
    def play(x, left, locked, available):
        if not left:
            return table[x]
        best = 0
        for i in (0,) + BITS:
            if i & (locked | x):
                continue
            z = x | i
            ordinary = min(play(z & ~b, left-1, locked, available)
                           for b in (0,) + BITS if not b & locked)
            if available and i and table[z]:
                targets = [j for j in BITS if j != i and z & j and table[z ^ j]]
                if targets:
                    # A refusal cancels the offered locks. B may instead freeze
                    # a different zero in place, without changing the board.
                    refuse = play(z, left-1, 0, False)
                    if mode in ('fallback', 'both', 'direct'):
                        for k in BITS:
                            if not z & k:
                                refuse = min(refuse, play(z, left-1, k, False))
                    if mode in ('fallback', 'direct'):
                        ordinary = min(ordinary, refuse)
                    if mode != 'fallback':
                        for j in targets:
                            accept = play(z ^ j, left-1, i | j, False)
                            offer = accept if mode in ('accept', 'direct') else max(accept, refuse)
                            ordinary = min(ordinary, offer)
            best = max(best, ordinary)
        return best

    return tuple(play(x, rounds, 0, mode != 'normal') for x in range(16))


def summary():
    distinct = list(dict.fromkeys(TABLES))
    assert len(TABLES) == 480 and len(distinct) == 68
    lines = ['mode,b_wins,a_wins,b_gain,b_loss,b_wins_68']
    for mode in MODES:
        pairs = [(a, b) for t in TABLES for a, b in zip(solve(t, 'normal'), solve(t, mode))]
        wins = sum(b == 0 for a, b in pairs)
        gain = pairs.count((1, 0))
        loss = pairs.count((0, 1))
        unique = sum(solve(t, mode).count(0) for t in distinct)
        lines.append(f'{mode},{wins},{len(pairs)-wins},{gain},{loss},{unique}')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    print(summary(), end='')
