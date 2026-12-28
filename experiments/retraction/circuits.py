# Aion-Kairos v0.7/series-and-parallel/natural-agreement/check.py blob c6bc137a96693ab98859c525b73af258b380a7a5 (excerpt)
"""Generate 32 answers for each of the 480 circuits."""
from itertools import combinations

GATE1, GATE2 = list(combinations(range(4), 2)), list(combinations(range(5), 2))
PARTS = [(set(GATE1[j // 80]), set(GATE2[j // 8 % 10]), format(j % 8, '03b')) for j in range(480)]


def answers(j):
    """0-15: what comes out for each input; 16-31: can flipping one inner gate change that"""
    one, two, kinds = PARTS[j]
    join = {'0': all, '1': any}

    def out(x, flip):
        z = [b == '1' for b in format(x, '04b')]
        z.append(join[kinds[0]](z[i] for i in one) != (flip == 1))
        return join[kinds[2]]([z[4], join[kinds[1]](z[i] for i in two) != (flip == 2)])
    return [int(out(x, 0)) for x in range(16)] + [int(out(x, 0) != out(x, 1) or out(x, 0) != out(x, 2)) for x in range(16)]
