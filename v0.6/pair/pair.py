"""Two observers who each present one guess, backed by a pool of fitting circuits.
Python 3.10+, standard library only.
Circuits, first six questions and scoring come from ../memory/bits.py.
Run: python pair.py            (rewrites results/, a few minutes)"""
import csv, random, sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'memory'))
from bits import ALL, Q, M, R, balance, caps, choose, errors, keep, members, pred, rep, start

OUT = HERE / 'results'
IDS = range(480)
ROLES = (1, 0) * 3 + (0, 1) * 2          # ten later questions, reversed order, as in v0.6
CAP = [caps(j, 'learn') for j in IDS]
INIT = [start(j, CAP[j]) for j in IDS]    # (guess, first six questions, all circuits that still fit)
ANS = [pred(1 << j) for j in IDS]         # the 32 answers of each circuit
WRONG = [ANS[INIT[j][0]] != ANS[j] for j in IDS]
UP = tuple(Q)
DOWN = UP[::-1]


def save(name, columns, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns.split())
        w.writerows(rows)


def allowed(j, a, used):
    return [q for q in Q if q not in used and (CAP[j][a] or q // 16 == a)]


def shuffled(rng):
    o = list(Q)
    rng.shuffle(o)
    return tuple(o)


# 1. One observer, one guess. Only the order in which it looks around changes.
def alone(j, order):
    """Final 32 answers, what was seen, step of the first contradiction (0 = none), places where the guess proved wrong."""
    guess, qs, pool = INIT[j]
    used, seen, mine, alarm = set(qs), {q: R[j][q] for q in qs}, 1 << guess, 0
    pos = {q: i for i, q in enumerate(order)}
    surprises = []
    for i, a in enumerate(ROLES, 1):
        q = choose(mine, a, CAP[j], used) if alarm else min(allowed(j, a, used), key=lambda q: (q // 16 != a, pos[q]))
        v = seen[q] = R[j][q]
        used.add(q)
        if not alarm and R[guess][q] != v:
            surprises.append(q)
        pool, mine = keep(pool, q, v), keep(mine, q, v)
        if not mine:
            alarm, mine = i, pool
    final = pred(mine)
    review = [q for q in Q if alarm and ANS[guess][q] != final[q]]
    return final, seen, alarm, surprises, review


def tally(ids, order):
    runs = [(j, alone(j, order)) for j in ids]
    return sum(x[0] == ANS[j] for j, x in runs), [j for j, x in runs if WRONG[j] and not x[2]]


def forget(j, priority):
    s, used = ALL, set()
    for a in ROLES:
        q = max(allowed(j, a, used), key=lambda q: (balance(s, q), q // 16 == a, -priority[q]))
        used.add(q)
        s = keep(s, q, R[j][q])
    return pred(s) == ANS[j]


def orders(n=300):
    rows, missed = [], {}
    for name, o in [('up', UP), ('down', DOWN)] + [(s, shuffled(random.Random(40000 + s))) for s in range(n)]:
        ok, missed[name] = tally(IDS, o)
        pr = {q: i for i, q in enumerate(o)}
        rows.append([name, ok, len(missed[name]), sum(forget(j, pr) for j in IDS)])
    save('orders', 'order one_guess_perfect one_guess_never_noticed forget_all_perfect', rows)
    both = set(missed['up']) & set(missed['down'])
    save('order_overlap', 'id missed_up missed_down', [[j, int(j in missed['up']), int(j in missed['down'])] for j in sorted(set(missed['up'] + missed['down']))])
    assert rows[0][1:] == [390, 84, 437]
    r = rows[2:]
    print('number order', rows[0][1:], 'reversed', rows[1][1:], 'missed by both', len(both))
    print('random orders: one guess %.1f, never noticed %.1f, forget all %.1f' % tuple(mean(x[k] for x in r) for k in (1, 2, 3)))


# 2. Two observers, one guess each, ten questions in total. They ask where the two guesses differ.
def partner(kind, rate, pool, guess, rng):
    if kind == 'nods' or rate < 1 and rng.random() >= rate:
        return guess
    if kind == 'ignores_evidence':
        return rng.randrange(480)
    other = [h for h in members(pool) if ANS[h] != ANS[guess]]
    return rng.choice(other) if other else guess


def pair(j, kind, rng, rate=1, strict=False, world=ALL, after='number', log=None):
    """kind: nods | random_questions | ignores_evidence | fits_evidence
    strict: after a contradiction A takes another single guess; otherwise A reopens every fitting circuit (the v0.6 rule).
    world: circuits both observers can think of.
    after: number = deterministic fallback; random = randomize when no allowed
    disagreement remains; random_global = require agreement on all 32 answers."""
    if world == ALL:
        guess, qs, pool = INIT[j]
    else:
        pool, qs = world, []
        for a in (0, 1) * 3:
            q = choose(pool, a, CAP[j], qs)
            qs.append(q)
            pool = keep(pool, q, R[j][q])
            if not pool:
                return None, 0, None
        guess = rep(pool)
    used, alarm, opened = set(qs), 0, 0
    other = first = guess if kind == 'random_questions' else partner(kind, rate, pool, guess, rng)
    for i, a in enumerate(ROLES, 1):
        ok = allowed(j, a, used)
        differ = [q for q in ok if R[guess][q] != R[other][q]]
        if opened:
            q = choose(opened, a, CAP[j], used)
        elif (kind == 'random_questions'
              or (after == 'random' and not differ)
              or (after == 'random_global' and ANS[guess] == ANS[other])):
            q = rng.choice([q for q in ok if q // 16 == a])
        else:
            q = min(differ or ok, key=lambda q: (q // 16 != a, q))
        v = R[j][q]
        if log is not None:
            log.append((i, guess, other, q, v, int(bool(opened))))
        used.add(q)
        pool = keep(pool, q, v)
        if not pool:
            return None, alarm, first       # nothing either of them can think of fits
        if opened:
            opened = keep(opened, q, v)
            continue
        hit = R[guess][q] != v
        if hit:
            alarm = alarm or i
            if not strict:
                opened = pool
                continue
            guess = rep(pool)
        if kind != 'random_questions' and (rate < 1 or hit or R[other][q] != v or ANS[guess] == ANS[other]):
            other = partner(kind, rate, pool, guess, rng)
        elif kind == 'random_questions':
            other = guess
    return pred(opened or 1 << guess), alarm, first


def partners(n=100):
    rows = []
    for strict in (False, True):
        for kind in ('nods', 'random_questions', 'ignores_evidence', 'fits_evidence'):
            for s in range(1 if kind == 'nods' else n):
                rng = random.Random(1000 + s)
                runs = [pair(j, kind, rng, strict=strict) for j in IDS]
                both = [j for j in IDS if WRONG[j] and ANS[runs[j][2]] != ANS[j]]
                rows.append([int(strict), kind, s, sum(runs[j][0] == ANS[j] for j in IDS), sum(WRONG[j] and not runs[j][1] for j in IDS),
                             len(both), sum(runs[j][0] == ANS[j] for j in both)])
    save('partners', 'strict partner seed perfect never_noticed both_wrong_at_first of_these_perfect', rows)
    g = defaultdict(list)
    for r in rows:
        g[r[0], r[1]].append(r[3:])
    for k, v in g.items():
        print('partner', k, ['%.1f (%d-%d)' % (mean(c), min(c), max(c)) for c in zip(*v)])
    assert g[0, 'nods'] == [[390, 84, 281, 191]]
    assert all(x[1] == 0 and x[0] >= 479 for s in (0, 1) for x in g[s, 'fits_evidence'])
    # one full log for check_pair.py
    log, cases = [], []
    for strict in (0, 1):
        rng = random.Random(1000)
        for j in IDS:
            steps = []
            final = pair(j, 'fits_evidence', rng, strict=bool(strict), log=steps)[0]
            log += [[strict, j, *x] for x in steps]
            cases.append([strict, j, ' '.join(map(str, INIT[j][1])), ''.join(map(str, final))])
    save('steps', 'strict id step guess_a guess_b question answer reopened', log)
    save('finals', 'strict id first_questions final_answers', cases)


def rates(n=30):
    rows = []
    for rate in (0, .05, .1, .2, .3, .5, 1):
        for s in range(n):
            rng = random.Random(70 + s)
            runs = [pair(j, 'fits_evidence', rng, rate=rate, strict=True) for j in IDS]
            rows.append([rate, s, sum(runs[j][0] == ANS[j] for j in IDS), sum(WRONG[j] and not runs[j][1] for j in IDS)])
        print('partner finds a fitting alternative at rate', rate, 'perfect %.1f never noticed %.1f' % tuple(mean(r[k] for r in rows if r[0] == rate) for k in (2, 3)))
    save('rates', 'rate seed perfect never_noticed', rows)


# 3. The true circuit's family is missing from both heads.
FAMILIES = {'gate1_wiring': lambda j: j // 80, 'gate2_wiring': lambda j: j // 8 % 10, 'gate_types': lambda j: j % 8}


def holes(n=20):
    rows = []
    for name, fam in FAMILIES.items():
        world = {f: sum(1 << h for h in IDS if fam(h) != f) for f in {fam(j) for j in IDS}}
        for label, kind, after in (('nods', 'nods', 'number'), ('random_questions', 'random_questions', 'number'),
                                   ('fits_evidence', 'fits_evidence', 'number'), ('fits_evidence_then_random', 'fits_evidence', 'random'),
                                   ('fits_evidence_then_random_global', 'fits_evidence', 'random_global')):
            for s in range(1 if kind == 'nods' else n):
                rng = random.Random(700 + s)
                c = Counter()
                for j in IDS:
                    final = pair(j, kind, rng, strict=True, world=world[fam(j)], after=after)[0]
                    c['none' if final is None else final == ANS[j]] += 1
                rows.append([name, label, s, c[True], c['none'], c[False]])
            g = [r[3:] for r in rows if r[:2] == [name, label]]
            print('hole', name, label, 'right / nothing fits / wrong unnoticed', ['%.1f' % mean(x) for x in zip(*g)])
    save('shared_hole', 'missing_family partner seed perfect nothing_fits wrong_unnoticed', rows)


# 4. Repair the asking habit from what was missed, then work alone on wirings never seen before.
def repaired(order, marks):
    pos = {q: i for i, q in enumerate(order)}
    return tuple(sorted(Q, key=lambda q: (-marks[q], pos[q])))


def show_each_other(train, x0, y0, rounds):
    x, y, mx, my = x0, y0, Counter(), Counter()
    for _ in range(rounds):
        for j in train:
            a, b = alone(j, x), alone(j, y)
            mx.update(q for q, v in b[1].items() if a[0][q] != v)
            my.update(q for q, v in a[1].items() if b[0][q] != v)
        x, y = repaired(x0, mx), repaired(y0, my)
    return x, y


def self_review(train, x0, rounds, thorough):
    x, m = x0, Counter()
    for _ in range(rounds):
        for j in train:
            m.update(alone(j, x)[4 if thorough else 3])
        x = repaired(x0, m)
    return x


def habits(n=60):
    rows = []
    for s in range(n):
        rng = random.Random(s)
        w = list(range(60))
        rng.shuffle(w)
        train = [j for j in IDS if j // 8 in w[:30]]
        test = [j for j in IDS if j // 8 in w[30:]]
        x, y = show_each_other(train, UP, DOWN, 4)
        tried = {'up': UP, 'down': DOWN, 'up_after_showing_each_other': x, 'down_after_showing_each_other': y,
                 'up_own_surprises_only': self_review(train, UP, 8, False), 'up_after_self_review': self_review(train, UP, 8, True),
                 'down_after_self_review': self_review(train, DOWN, 8, True)}
        for k, o in tried.items():
            ok, miss = tally(test, o)
            rows.append([s, k, ok, len(miss)])
        r = [tally(test, shuffled(rng)) for _ in range(20)]
        rows.append([s, 'random_order_mean_of_20', mean(a for a, _ in r), mean(len(b) for _, b in r)])
    save('habits', 'split habit perfect_of_240 never_noticed', rows)
    for k in dict.fromkeys(r[1] for r in rows):
        print('habit', k, 'perfect %.1f never noticed %.1f' % tuple(mean(r[c] for r in rows if r[1] == k) for c in (2, 3)))


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    assert sum(WRONG) == 281
    orders()
    partners()
    rates()
    holes()
    habits()
