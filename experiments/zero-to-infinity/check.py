"""Verify the archive and recount the zero-to-infinity comparisons without running members."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

from collections import Counter, defaultdict
from csv import DictReader
from hashlib import sha256
from io import TextIOWrapper
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
NAME = 'Aion-Kairos-Zero-to-Infinity'
BASE = NAME + '/'


def verify_files(z):
    names = z.namelist()
    assert len(names) == len(set(names)) == 24 and z.testzip() is None
    lines = z.read(BASE + 'SHA256SUMS').decode().splitlines()
    sums = {BASE + p: h for h, p in (line.split('  ', 1) for line in lines)}
    assert len(lines) == len(sums) and set(sums) == set(names) - {BASE + 'SHA256SUMS'}
    for name, digest in sums.items():
        assert '..' not in PurePosixPath(name).parts and '\\' not in name
        assert sha256(z.read(name)).hexdigest() == digest, name
        if name.endswith('.py'):
            compile(z.read(name), name, 'exec')
    html = NAME + '.html'
    assert z.read(BASE + html) == (HERE / html).read_bytes()
    for table in ('summary', 'cycles_summary', 'paired_effects', 'sweep', 'trace'):
        path = HERE / (table + '.csv')
        assert z.read(BASE + 'results/' + path.name) == path.read_bytes(), table
    assert z.read(BASE + 'supplemental/summary.csv') == (HERE / 'supplemental_summary.csv').read_bytes()


def rows(z, name):
    with TextIOWrapper(z.open(BASE + name + '.csv'), encoding='utf8', newline='') as f:
        yield from DictReader(f)


def ints(r, keys):
    return tuple(int(r[k]) for k in keys.split())


def check_main(z):
    table = {(r['group'], int(r['second']), r['arm']): r for r in rows(z, 'results/summary')}
    arms = [a for g, d, a in table if g == 'Jzero' and d == 1]
    assert len(arms) == 17
    data = rows(z, 'results/paired')
    cycles = rows(z, 'results/cycles')
    paths = defaultdict(set)
    totals, wins, pairs, period = Counter(), Counter(), Counter(), Counter()
    for match in rows(z, 'input/matched'):
        for d in (0, 1):
            r = next(data)
            case, seed, w, second, k = ints(r, 'case seed w second k')
            assert (case, seed) == ints(match, 'case seed') and second == d
            state = ints(r, 'w n k J0 H1 init')
            if d == 0:
                prefix = state
            assert state == prefix and r['J0'] == r['H1']
            totals['all'] += w
            if r['J0'] == '0':
                continue
            assert k == int(r['n']) - 1
            c = next(cycles)
            assert ints(c, 'case seed w second k') == (case, seed, w, second, k)
            assert int(c['changes']) == int(r['each_step']) >> 26
            # Bits 12-13 encode the leader over the final 16 steps. Value 2 is J.
            correct = {arm for arm in arms if (int(r[arm]) >> 12) & 3 == 2}
            for group in ('Jzero', 'one_zero' if k == 1 else 'many_zeros'):
                paths[group].add(case)
                totals[group, d] += w
                totals[group, d, 'raw'] += 1
                for arm in correct:
                    wins[group, d, arm] += w
            for arm in arms:
                pairs[d, arm, 'infinity' in correct, arm in correct] += w
            if d == 1 and k >= 2:
                s = [int(c['winner' + str(i)]) for i in range(497, 513)]
                alternating = min(s) >= 0 and s[0] != s[1] and s[2:] == s[:-2]
                assert alternating == bool(int(c['period2_winners']))
                assert int(c['period2_sets']) == 1 and 0 < int(c['zeros497']) != int(c['zeros498']) > 0
                assert len(set(s)) > 1 and 'each_step' not in correct
                period['series'] += 1
                period['alt_winner'] += w * alternating
                for key in ('events', 'changes'):
                    period[key] += w * int(c[key])
    assert next(data, None) is next(cycles, None) is None and totals['all'] == 2 * 111508
    for d in (0, 1):
        for group, n, weight in [('Jzero', 66627, 102556), ('one_zero', 45855, 69455),
                                 ('many_zeros', 20772, 33101)]:
            assert (totals[group, d, 'raw'], totals[group, d]) == (n, weight)
            for a in arms:
                key = group, d, a
                row = table[key]
                assert ints(row, 'paths series W J512_n') == (len(paths[group]), n, weight, wins[key])
                assert float(row['J512_pct']) == round(100 * wins[key] / weight, 6)
    assert [wins['many_zeros', 1, a] for a in ('infinity', 'each_step')] == [30700, 0]
    assert [wins['Jzero', d, 'infinity'] for d in (0, 1)] == [2, 100155]
    for r in rows(z, 'results/paired_effects'):
        if r['group'] == 'Jzero':
            p = int(r['second']), r['b']
            values = tuple(pairs[*p, a, b] for a, b in ((1, 1), (1, 0), (0, 1), (0, 0)))
            assert ints(r, 'both_J a_only_J b_only_J neither_J') == values
    c = next(r for r in rows(z, 'results/cycles_summary') if r['second'] == '1' and r['k'] == '2plus')
    assert ints(c, 'alt_sets_raw alt_sets_n alt_winners_n') == (period['series'], 33101, period['alt_winner'])
    assert (period['series'], period['alt_winner']) == (20772, 29093)
    assert float(c['alt_winners_pct']) == round(100 * period['alt_winner'] / 33101, 6)
    return period


def check_extra(z, period):
    sweep = {(r['k'], r['M']): r for r in rows(z, 'results/sweep')}
    levels = '0.001 0.01 0.1 1 5 10 20 30 50 100 200 500 1000 10000 inf'.split()
    assert len(sweep) == 3 * len(levels)
    for m in levels:
        total = sweep['2plus', m]
        assert ints(total, 'series W') == (20772, 33101)
        for field in set(total) - {'k', 'M'}:
            assert int(total[field]) == sum(int(sweep[k, m][field]) for k in ('2', '3plus'))
    assert ints(total, 'J512 any512 alt_sets alt_winner') == (0, 0, 33101, 29093)
    assert ints(total, 'events changes') == (period['events'], period['changes'])
    extra = {r['arm']: r for r in rows(z, 'supplemental/summary')
             if r['group'] == 'all' and r['counting'] == 'weighted'}
    for arm, r in extra.items():
        n, final, up, down = ints(r, 'n true512 up_vs_control down_vs_control')
        assert n == 223568 == sum(ints(r, 'keep loss gain neither'))
        assert final == 60155 + up - down == sum(ints(r, 'keep gain'))
        assert float(r['true512_pct']) == round(100 * final / n, 6), arm
    assert ints(extra['zero_to_inf'], 'true512 down_vs_control') == (64787, 24221)
    assert ints(extra['zero_if_mismatch'], 'true512 down_vs_control') == (85417, 0)


if __name__ == '__main__':
    with ZipFile(HERE / (NAME + '.zip')) as archive:
        verify_files(archive)
        check_extra(archive, check_main(archive))
    print('Zero to infinity: verified 24 archive members, 17 paired arms and 15 sweep levels.')
