from common import ALL, TYPES, ask, keep, save, unique

def observe(r, flip):
    used, s = (), ALL
    for i in range(1,17):
        q = ask(s, (i-1)%2, used)
        used += (q,)
        s = keep(s, q, r[q] ^ (i == flip))
        if not s:
            assert flip and i >= flip
            return 1, int(i==flip), 0
    return 0, 0, int(unique(s))

def summarize(name, runs):
    detect, instant, certain = map(sum, zip(*runs))
    return dict(flip=name, n=len(runs), detected=detect, immediate=instant,
                undetected=len(runs)-detect, undetected_unique=certain)

if __name__ == "__main__":
    by_pos = [[observe(r, p) for r in TYPES] for p in range(17)]
    rows = [summarize(p, a) for p,a in enumerate(by_pos)]
    for a,b in [(1,8),(9,16),(1,16)]:
        rows.append(summarize(f"{a}-{b}", sum(by_pos[a:b+1], [])))
    save(1, rows)
