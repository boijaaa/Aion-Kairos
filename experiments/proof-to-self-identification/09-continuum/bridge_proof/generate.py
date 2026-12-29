"""Recompute the proof, record online candidates, and build concrete math instances."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse, csv, hashlib, json, subprocess, sys

ROOT = Path(__file__).resolve().parent
ONE, TWO = '01-two-rows', '02-auto-proof'
sys.path.insert(0, str(ROOT / TWO))
import certificate, controller, distance, task
from solver import runner
from verify import check, verify_one


def read(path):
    return json.loads(path.read_bytes())


def encode(data):
    return (json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + '\n').encode()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def first(tmp):
    results, smt = tmp / ONE / 'results', tmp / ONE / 'smt'
    def call(name, *args):
        subprocess.run([sys.executable, '-B', str(ROOT / ONE / (name + '.py')), *args],
                       check=True, cwd=ROOT / ONE, stdout=subprocess.DEVNULL)
    for name in ('discover', 'validate', 'gates'):
        call(name, '--out', results)
    call('symbolic', '--out', smt)
    call('link_proof', '--out', smt, '--results', results)


def second(tmp, report=None):
    for entry in read(ROOT / TWO / 'sources.json'):
        check(digest(ROOT / TWO / entry['file']) == entry['sha256'], entry['file'])
    results = tmp / TWO / 'results'
    folder = results / 'smt' / 'main'
    folder.mkdir(parents=True)
    solve = runner()
    dist = distance.certify(solve, folder.parent)
    (results / 'distance.json').write_bytes(encode(dist))
    # Pass question IDs from 01 only. No values, formula or gate lower bound.
    with (tmp / ONE / 'results' / 'all_patterns.csv').open(encoding='utf8') as f:
        codes = [int(r['code']) for r in csv.DictReader(f)]
    job = task.Task('any', list(range(8)), 10, solve, folder)
    check(sorted(job.pool) == codes, '01/02 code domain')
    run = controller.run(codes, job.ask, job.challenge, start=4, more=job.more, report=report)
    run.update(mode=job.mode, order=job.order, width=10, width_end=job.width,
               bfs_lookups=job.calls, diagnostic_reads=job.scanned)
    run['checked'] = verify_one(run, solve)
    (results / 'main.json').write_bytes(encode(run))
    stats = certificate.generate(results)
    check(certificate.prove(run, read(results / 'linear.json'))[1] == stats, 'certificate')
    return run, stats, dist, codes


def trajectory(run):
    seen, history = {}, []
    previous = None
    events = run['records'] + [dict(action=run['status'])]
    for e in events:
        action = e['action']
        if action == 'open':
            limit = e['limit']
            index = controller.bank(limit)
            active = index.consistent(seen.keys(), seen.values())
        elif action in ('split', 'counterexample', 'neighbor'):
            check(active.bit_count() == e['before'], 'previous count')
            seen[e['code']] = e['bit']
            active = index.consistent(seen.keys(), seen.values())
        elif action != 'proved_minimal':
            continue
        check(e.get('after', active.bit_count()) == active.bit_count(), 'candidate count')
        if active:
            previous = index.items[(active & -active).bit_length() - 1]
        col, expression, gates = previous
        history.append(dict(step=len(history), action=action, observed=len(seen),
                            limit=limit, remaining=active.bit_count(), code=e.get('code'),
                            bit=e.get('bit'), column=hex(col), expression=expression, gates=gates))
    if run['status']=='active':return history
    check(all(history[-1][k] == run['candidate'][k] for k in ('column','expression','gates')),
          'proof mismatch')
    return history


def dp(rows, k, mask):
    # Direct bit edits on concrete columns. Track the three pairwise distances,
    # independently of the histogram projection, BFS and Bellman potentials.
    states = {(0, 0, 0): 0}
    target = 2 * k
    for col in zip(*rows):
        src = sum(int(v) << i for i, v in enumerate(col))
        opts = {}
        for dst in range(8):
            delta = dst ^ src
            if delta & ~mask:
                continue
            a, b, c = [(dst >> i) & 1 for i in range(3)]
            key = a ^ b, b ^ c, c ^ a
            opts[key] = min(delta.bit_count(), opts.get(key, 4))
        update = {}
        for (a, b, c), cost in states.items():
            for (x, y, z), fee in opts.items():
                key = a + x, b + y, c + z
                if max(key) <= target:
                    update[key] = min(update.get(key, 3 * len(rows[0]) + 1), cost + fee)
        states = update
    return states[target, target, target]


def witnesses(codes, target):
    pool = {task.apply(b, range(8)): v for b, v in task.catalogue('any', 10).items()}
    result = {}
    for q in codes:
        (u, a, b, c), k0, j = pool[q]
        sample = []
        for replica in range(4):
            # Add unanimous columns for 1 and 2, then one of each minority class for 3.
            # Complementing any column preserves its pairwise Hamming distances.
            m = int(replica == 3)
            k = k0 + m
            h = (u + replica - 3 * m, a + m, b + m, c + m)
            words = [w for count, w in zip(h, [0, 1, 2, 4]) for _ in range(count)]
            words = words[replica:] + words[:replica]
            rows = [''.join(str(((w >> i) & 1) ^ ((q + t + replica) % 2))
                            for t, w in enumerate(words)) for i in range(3)]
            costs = [dp(rows, k, mask) for mask in (7, 3, 5, 6)]
            d, cmin = costs[0], min(costs[1:])
            bit = int(cmin - d >= j)
            check(tuple(costs) == task.physical(h, k), 'independent DP/BFS disagreement')
            check(task.apply(task.feature(h, k, j), range(8)) == q, 'comparison mismatch')
            check(bit == (target >> q) & 1, 'formula disagreement')
            sample.append(dict(rows=rows, h=h, k=k, j=j, code=q, bit=bit, D=d, C=cmin,
                               distances=dict(zip(('ABC', 'AB', 'AC', 'BC'), costs))))
        result[str(q)] = sample
    return result


def collect(tmp, run, stats, dist, codes):
    ref = read(ROOT / 'reference.json')
    for path, expected in ref.items():
        check(digest(tmp / path) == expected, 'upstream reproduction mismatch ' + path)
    results = tmp / ONE / 'results'
    smt = tmp / ONE / 'smt'
    checks = dict(line.split() for name in ['checks.txt', 'linked_checks.txt']
                  for line in (smt / name).read_text(encoding='ascii').splitlines())
    search = read(results / 'search.json')
    candidate = run['candidate']
    goal = candidate['column']
    check(goal == search['all5']['models'][0]['column'], 'independent searches disagree')
    check(stats['regions'] - stats['empty_regions'] == len(codes), 'code count')
    return dict(target=goal, expression=candidate['expression'], codes=codes,
                gates=candidate['gates'], lower=run['lower'], essential=run['evidence'],
                comparisons=search['features'], trajectory=trajectory(run),
                witnesses=witnesses(codes, int(goal, 16)),
                experiment_01=dict(counts=read(results / 'checks.json')['all'], checks=checks,
                                   side=search['side']['selected']),
                experiment_02=dict(status=run['status'], linear=stats, distance_checks=dist['checks'],
                                   physical=dist['physical'], observed=len(run['observations']),
                                   universal=[r['result'] for r in run['records']
                                              if r['action']=='universal_check']),
                reference_files=len(ref))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='compare without writing the output')
    parser.add_argument('--out', type=Path, default=ROOT / 'proof.json')
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        tmp = Path(directory)
        first(tmp)
        result = collect(tmp, *second(tmp))
    data = encode(result)
    if args.check:
        check(args.out.read_bytes() == data, 'proof.json mismatch')
    else:
        args.out.write_bytes(data)
    print('Verified', result['reference_files'], 'upstream files,', len(result['trajectory']),
          'candidate snapshots, 20 feasible codes and 80 concrete witnesses.')


if __name__ == '__main__':
    main()
