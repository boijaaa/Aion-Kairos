"""Offline audit using the adjacent Aion-Kairos v0.6/memory/bits.py (Python 3.10+)."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
from pathlib import Path
from random import Random
from collections import defaultdict
from bits import ALL, Q, M, R, ids, pred, errors, caps, start, choose, keep, transcript

OUT = Path(__file__).resolve().parent / 'results'
ROLES = (1, 0) * 3 + (0, 1) * 2

def save(name, columns, rows):
    with (OUT / (name+'.csv')).open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(columns.split())
        writer.writerows(rows)

def trial(j, c, initial, policy, seed=0):
    """A primary representative predicts. A separate pool uses the very same observations."""
    r, past, pool = initial
    if policy == 'reset':
        past, pool = [], ALL
    used = set(past)
    primary = pool if policy in ('reset', 'retain') else 1 << r
    moves, informative, alarm = [], 0, 0
    rng = Random(480 * seed + j)
    for i, actor in enumerate(ROLES, 1):
        if policy == 'split' and not alarm:
            # Same tie-breaking as old, after a binary test of whether the question can distinguish alternatives.
            allowed = (k for k in Q if k not in used and (c[actor] or k//16 == actor))
            def priority(k):
                return (0 < (M[k] & pool) < pool, k//16 == actor, -k)
            q = max(allowed, key=priority)
        elif policy == 'random' and not alarm:
            # Tie-break only inside the original actor's preferred type.
            q = rng.choice([k for k in Q if k not in used and k//16 == actor])
        elif policy == 'balanced' and not alarm:
            q = choose(pool, actor, c, used)
        else:
            q = choose(primary, actor, c, used)
        used.add(q)
        moves.append(q)
        informative += 0 < (M[q] & pool) < pool
        value = R[j][q]     # only the chosen question is answered
        pool = keep(pool, q, value)
        primary = keep(primary, q, value)
        if not primary:
            alarm = i
            primary = pool
        assert pool and primary and (pool & (1 << j))
    return len(errors(j, primary)), alarm, informative, ' '.join(map(str, moves))

def check_questions():
    data, detail, summary = [], [], []
    for j in ids:
        c = caps(j, 'learn')
        data.append((j, c, start(j,c)))
    wrong = [bool(errors(j, 1 << initial[0])) for j,c,initial in data]
    assert sum(wrong) == 281
    results = {}
    for policy in ('old', 'reset', 'split', 'balanced', 'retain'):
        runs = [trial(*d, policy) for d in data]
        results[policy] = runs
        fixed = policy not in ('reset', 'retain')
        misses = sum(wrong[j] and not runs[j][1] for j in ids) if fixed else ''
        summary.append([policy, sum(r[0]==0 for r in runs), sum(r[0] for r in runs), misses])
        for j, c, (r, past, pool) in data:
            detail.append([policy,j,r,int(wrong[j]),' '.join(map(str,past)),pool.bit_count(),*runs[j]])
    assert [s[1] for s in summary] == [390,437,475,480,480]
    assert [s[3] for s in summary] == [84,'',0,0,'']
    assert [s[2] for s in summary] == [354,114,10,0,0]
    assert all(results['old'][j][0] or not results['split'][j][0] for j in ids)
    assert sum(wrong[j] and results['old'][j][1:3] == (0,0) for j in ids) == 19
    assert results['old'][1][0]==4 and results['split'][1][:2]==(0,1)
    assert results['split'][1][-1].split()[0]=='28'
    random_scores = []
    for seed in range(30):
        runs = [trial(*d, 'random', seed) for d in data]
        random_scores.append([seed,sum(r[0]==0 for r in runs),sum(r[0] for r in runs),
                              sum(wrong[j] and not runs[j][1] for j in ids)])
    save('policies','policy perfect total_errors wrong_without_contradiction',summary)
    save('cases','policy id first_rep wrong32 first_questions first_pool_size final_errors alarm_step informative_steps later_questions',detail)
    save('random_questions','seed perfect total_errors wrong_without_contradiction',random_scores)
    print('Question policies',summary,'Random mean perfect',sum(r[1] for r in random_scores)/30)

def split_masks(s, i):
    # Previously used questions have constant answers in each child.
    # If no permitted question splits, the choice consumes a turn without changing the pool.
    role = ROLES[i]
    size = s.bit_count()
    best, ones = 0, 0
    for q in range(16*role, 16*role+16):
        v = s & M[q]
        k = v.bit_count()
        score = min(k, size-k)
        if score > best:
            best, ones = score, v
    return (ones, s^ones) if ones else (s,)

def curve(groups):
    front = list(groups)
    scores = []
    for t in range(11):
        count = 0
        for s in front:
            correct = s
            for k, value in enumerate(pred(s)):
                correct = keep(correct,k,value)
                if not correct:
                    break
            count += correct.bit_count()
        scores.append(count)
        if t<10:
            front = [child for s in front for child in split_masks(s,t)]
    return scores

def perfect(s,i=0):
    if not s or s.bit_count()==1:
        return True
    if i==10:
        return all((s & mask) in (0,s) for mask in M)
    return all(perfect(child, i+1) for child in split_masks(s,i))

def check_memory():
    first = [transcript(j,(False,False)) for j in ids]
    assert len(set(first)) == 62
    raw = defaultdict(list)
    parity, masks = [], []
    for m in range(64):
        label = format(m,'06b')[::-1]
        groups = defaultdict(int)
        for j,x in enumerate(first):
            groups[x & m] |= 1 << j
        scores = curve(groups.values())
        raw[m.bit_count()].append(scores)
        masks.append(['raw',label,*scores])
        if m:
            z = sum(v for k,v in groups.items() if (k.bit_count()&1))
            scores = curve((z,ALL^z))
            assert (scores[-1]==480) == (perfect(z) and perfect(ALL^z))
            parity.append(scores)
            masks.append(['parity',label,*scores])
    rows = []
    for i in range(11):
        pts = [max(sc[i] for sc in raw[m]) for m in range(7)]
        rows.append([i,*pts,max(sc[i] for sc in parity),sum(sc[i]==480 for sc in parity)])
    assert [r[-2] for r in rows[6:]] == [229,361,458,469,480]
    assert rows[-1][1:3] == [452,476] and rows[-1][-1]==3
    save('memory','extra_queries raw0 raw1 raw2 raw3 raw4 raw5 raw6 best_parity parity_winners',rows)
    save('masks','type mask '+' '.join('q'+str(i) for i in range(11)),masks)
    groups = defaultdict(int)
    for j,x in enumerate(first):
        groups[x] |= 1 << j
    checks = []
    for seed in (0,1,42):
        rng = Random(seed)
        hits = 0
        for _ in range(3000):
            f = rng.getrandbits(64)
            z = sum(v for k,v in groups.items() if (f>>k)&1)
            hits += perfect(z) and perfect(ALL^z)
        checks.append([seed,3000,hits])
    save('random_memory','seed trials perfect',checks)
    print('Memory',rows,'Random one-bit functions',checks)

if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    check_questions()
    check_memory()
