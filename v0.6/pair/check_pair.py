"""Replay saved paired trials using the public answer table and plain lists. Python 3.10+."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
import sys
from collections import Counter
from functools import cache
from itertools import product
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'memory'))
from bits import R

ANSWERS = [r[:32] for r in R]
IDS = range(480)
QUESTIONS = range(32)
ROLES = (1, 0) * 3 + (0, 1) * 2
FAMILY = {'gate1_wiring': lambda j: j // 80, 'gate2_wiring': lambda j: j // 8 % 10,
          'gate_types': lambda j: j % 8}


def table(name, key, count):
    """Reject truncated, duplicated and ragged records before replay."""
    with (HERE / 'results' / name).open(encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames and len(reader.fieldnames) == len(set(reader.fieldnames)), name
        rows = {}
        for r in reader:
            assert None not in r and all(r.values()), (name, reader.line_num)
            k = tuple(r[col] for col in key.split())
            assert k not in rows, (name, k)
            rows[k] = r
    assert len(rows) == count, (name, len(rows), count)
    return rows


@cache
def roles(j):
    # Six calibration examples from a separate wiring family, as in memory/bits.py.
    samples = [(8 * ((j // 96 + 1) % 5 * 12 + t) + (3*t + 2) % 8, (5*t + 3) % 16)
               for t in range(6)]
    patterns = [tuple(R[h][16*k + x] for h, x in samples) for k in range(4)]
    return tuple(sum(patterns[k] == patterns[1-a] for k in range(4) if k != a) == 1
                 for a in range(2))


def available(j, role, used):
    return [q for q in QUESTIONS if q not in used and (q // 16 == role or roles(j)[role])]


def split(pool, possible, role):
    def score(q):
        ones = sum(ANSWERS[h][q] for h in pool)
        return abs(len(pool) - 2*ones), q // 16 != role, q
    return min(possible, key=score)


def majority(pool):
    return tuple(int(sum(ANSWERS[h][q] for h in pool) > len(pool)/2) for q in QUESTIONS)


@cache
def representative(pool):
    predicted = majority(pool)
    return min(pool, key=lambda h: sum(x != y for x, y in zip(ANSWERS[h], predicted)))


@cache
def initial(j, family):
    excluded = FAMILY.get(family)
    pool = [h for h in IDS if excluded is None or excluded(h) != excluded(j)]
    first = []
    for role in (0, 1) * 3:
        q = split(pool, available(j, role, first), role)
        first.append(q)
        pool = [h for h in pool if ANSWERS[h][q] == ANSWERS[j][q]]
        if not pool:
            break
    return tuple(first), tuple(pool)


def replay(j, strict, rng, family=None, trigger=None, records=None):
    """Recreate fits_evidence with and without the hidden family."""
    first, pool = initial(j, family)
    if not pool:
        return None, False, False
    a = representative(pool)
    truth = ANSWERS[j]
    wrong = ANSWERS[a] != truth
    used = set(first)
    opened = noticed = False

    def alternative():
        choices = [h for h in pool if ANSWERS[h] != ANSWERS[a]]
        return rng.choice(choices) if choices else a

    b = alternative()
    for step, role in enumerate(ROLES, 1):
        options = available(j, role, used)
        if opened:
            q = split(pool, options, role)
        else:
            differences = [q for q in options if ANSWERS[a][q] != ANSWERS[b][q]]
            if not differences and (trigger == 'local' or (trigger == 'global' and ANSWERS[a] == ANSWERS[b])):
                q = rng.choice([q for q in options if q // 16 == role])
            else:
                q = min(differences or options, key=lambda x: (x // 16 != role, x))

        if records is not None:
            key = str(strict), str(j), str(step)
            row = records[key]
            found = tuple(int(row[k]) for k in ('guess_a', 'guess_b', 'question', 'answer', 'reopened'))
            assert found == (a, b, q, truth[q], int(opened)), (key, found, q)
        used.add(q)
        pool = tuple(h for h in pool if ANSWERS[h][q] == truth[q])
        if not pool:
            return None, wrong, noticed
        if opened:
            continue
        if ANSWERS[a][q] != truth[q]:
            noticed = True
            if not strict:
                opened = True
                continue
            a = representative(pool)
            b = alternative()
        elif ANSWERS[b][q] != truth[q] or ANSWERS[a] == ANSWERS[b]:
            b = alternative()

    return majority(pool) if opened else ANSWERS[a], wrong, noticed


def check_logs():
    cases = table('finals.csv', 'strict id', 960)
    records = table('steps.csv', 'strict id step', 9600)
    partners = table('partners.csv', 'strict partner seed', 602)
    for strict in (0, 1):
        rng = Random(1000)
        perfect = wrong_first = detected = same_first = 0
        for j in IDS:
            case = cases[str(strict), str(j)]
            first, pool = initial(j, None)
            assert tuple(map(int, case['first_questions'].split())) == first
            # Multiple circuits can give exactly the same 32 predictions.
            assert 2 <= len(pool) <= 14
            step = records[str(strict), str(j), '1']
            a, b = int(step['guess_a']), int(step['guess_b'])
            assert a in pool and b in pool
            same = ANSWERS[a] == ANSWERS[b]
            assert same == (len({ANSWERS[h] for h in pool}) == 1), (strict, j)
            same_first += same
            final, wrong, noticed = replay(j, strict, rng, records=records)
            assert case['final_answers'] == ''.join(map(str, final)), (strict, j)
            perfect += final == ANSWERS[j]
            wrong_first += wrong
            detected += wrong and noticed
        assert same_first == 34, (strict, same_first)
        assert wrong_first == detected == 281
        summary = partners[str(strict), 'fits_evidence', '0']
        assert int(summary['perfect']) == perfect == (480, 479)[strict]
        assert int(summary['never_noticed']) == 0
    reopened = sum(int(r['reopened']) for r in records.values())
    assert reopened == 2341
    print('Initial agreement in each mode: 34/480, exactly when no distinct prediction fits.')
    print('Replayed 960 trials / 9,600 steps including', reopened, 'after reopening. All final answers match.')


def check_holes():
    rows = table('shared_hole.csv', 'missing_family partner seed', 243)
    labels = {'nods': None, 'random_questions': None, 'fits_evidence': None,
              'fits_evidence_then_random': 'local', 'fits_evidence_then_random_global': 'global'}
    for family, label in product(FAMILY, labels):
        for s in range(1 if label == 'nods' else 20):
            row = rows[family, label, str(s)]
            result = tuple(int(row[c]) for c in ('perfect', 'nothing_fits', 'wrong_unnoticed'))
            assert sum(result) == 480 and min(result) >= 0
            if labels[label]:
                counts = Counter()
                rng = Random(700 + s)
                for j in IDS:
                    final, _, _ = replay(j, True, rng, family, labels[label])
                    counts[None if final is None else final == ANSWERS[j]] += 1
                assert (counts[True], counts[None], counts[False]) == result, (family, label, s)
    print('Both random fallbacks matched for 3 excluded families x 20 seeds x 480 circuits.')


if __name__ == '__main__':
    check_logs()
    check_holes()
    table('rates.csv', 'rate seed', 210)
    table('orders.csv', 'order', 302)
    table('order_overlap.csv', 'id', 132)
    table('habits.csv', 'split habit', 480)
