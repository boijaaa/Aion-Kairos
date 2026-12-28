"""Weighted adaptive prediction with a symmetric memory bit-flip model."""
from e1 import b, MASKS, ORDER, groups, settled, write

def count(main, alt, p, used=()):
    if not main and not p:
        return 0, 0
    if len(used) == 10 or settled(main | (alt if p else 0)):
        hits = main | alt
        for q in b.Q:
            ones = weight(main & b.M[q], alt & b.M[q], p)
            hits = b.keep(hits, q, 2 * ones > weight(main, alt, p))
        return (main & hits).bit_count(), (alt & hits).bit_count()
    role = ORDER[len(used)]
    available = (q for q in b.Q if q // 16 == role and q not in used)
    total = weight(main, alt, p)
    ask = min(available, key=lambda q: abs(total - 2 * weight(main & b.M[q], alt & b.M[q], p)))
    branches = [count(b.keep(main, ask, v), b.keep(alt, ask, v), p, used + (ask,))
                for v in (0, 1)]
    return tuple(map(sum, zip(*branches)))

def weight(main, alt, p):
    return (100 - p) * main.bit_count() + p * alt.bit_count()

def run():
    for mask in MASKS:
        _, states = groups(mask)
        for p in (0, 1, 5, 10, 20, 50):
            a, d = map(sum, zip(count(*states, p), count(*states[::-1], p)))
            if p == 0:
                assert (a, d) == (480, 0)
            if p == 50:
                assert (a, d) == (452, 452)
            yield mask, p, a, d, *(f'{((100-r)*a + r*d)/480:.4f}' for r in (1,5,10,20))

if __name__ == '__main__':
    write(3, 'mask assumed_pct perfect_clean perfect_flip expected1_pct expected5_pct expected10_pct expected20_pct', run())
