"""Exhaustive check of a corrupted one-bit record, with the original stop rule."""
import csv
import sys
from pathlib import Path
from functools import lru_cache
import bits as b

OWN = (False, False)
ORDER = (1, 0) * 3 + (0, 1) * 2
MASKS = ('100101', '001111', '101111')
LOG = [b.transcript(j, OWN) for j in b.ids]

def groups(label):
    mask = int(label[::-1], 2)
    side = [((log & mask).bit_count() % 2) for log in LOG]
    one = sum(v << j for j, v in enumerate(side))
    return side, [b.ALL ^ one, one]

@lru_cache(None)
def settled(state):
    return all(b.balance(state, q) == 0 for q in b.Q)

def original(j, state):
    used = []
    for role in ORDER:
        if settled(state):
            break
        q = b.choose(state, role, OWN, used)
        used.append(q)
        state = b.keep(state, q, b.ans(j, q))
        if not state:
            return 'detected', len(used)
    return ('miss' if b.errors(j, state) else 'perfect'), len(used)

def write(number, header, rows):
    out = Path(sys.argv[1] if len(sys.argv) == 2 else '.')
    out.mkdir(exist_ok=True)
    with (out / f'summary{number}.csv').open('x', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(header.split())
        writer.writerows(rows)

def run():
    for mask in ('000000', *MASKS):
        values, states = groups(mask)
        for flip in range(1 + (mask in MASKS)):
            scores, costs = zip(*(original(j, states[v ^ flip]) for j, v in enumerate(values)))
            counts = [scores.count(name) for name in ('perfect', 'detected', 'miss')]
            assert sum(counts) == 480
            if not flip:
                assert counts[0] == (480 if mask in MASKS else 452)
            yield mask, flip, *counts, sum(costs)
            
if __name__ == '__main__':
    write(1, 'mask flip perfect detected miss queries', run())
