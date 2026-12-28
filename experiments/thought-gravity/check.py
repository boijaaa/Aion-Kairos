"""Check the archive and recount the paired outcomes without executing its contents."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

from csv import DictReader
from hashlib import sha256
from io import TextIOWrapper
from pathlib import Path, PurePosixPath
from struct import Struct
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
NAME = 'Aion-Kairos-Thought-Gravity'
BASE = NAME + '/'
TABLES = ('conditions', 'summary', 'breakdown', 'timing_summary', 'diagnostics')


def verify_files(z):
    names = z.namelist()
    assert len(names) == len(set(names)) == 41 and z.testzip() is None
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
    for table in TABLES:
        path = HERE / (table + '.csv')
        assert z.read(BASE + 'results/' + path.name) == path.read_bytes(), table


def rows(z, name):
    with TextIOWrapper(z.open(BASE + 'results/' + name + '.csv'), encoding='utf8', newline='') as f:
        yield from DictReader(f)


def check_main(z, cases):
    arms = [r['arm'] for r in rows(z, 'conditions')]
    assert len(set(arms)) == len(arms) == 28
    table = {(r['group'], r['arm']): r for r in rows(z, 'summary')}
    # Four little-endian 16-bit outcomes per arm, in case-major order.
    flags = z.read(BASE + 'results/flags.bin')
    four = Struct('<4H')
    stride = four.size * len(arms)
    assert len(flags) == stride * len(cases)
    right = {i: int(r['w']) for i, r in enumerate(cases) if r['alt'] == r['y']}
    refuted = {i: int(r['w']) for i, r in enumerate(cases)
               if ((int(r['old']) ^ int(r['y'])) >> int(r['q1'])) & 1}
    assert right.keys() <= refuted.keys()
    for group, sample, n, total in [('first_refutes_old', refuted, 26193, 170860),
                                    ('true_alternative', right, 21135, 137068)]:
        assert (len(sample), 4 * sum(sample.values())) == (n, total)
        for j, arm in enumerate(arms):
            hits = both = 0
            for i, w in sample.items():
                for f in four.unpack_from(flags, i * stride + j * four.size):
                    if f & 8:  # Original answer led throughout steps 113-128.
                        hits += w
                        if f & 16:  # Also throughout steps 497-512.
                            both += w
            r = table[group, arm]
            assert (int(r['paths']), int(r['W4']), int(r['H_count'])) == (n, total, hits)
            assert float(r['H128']) == round(100 * hits / total, 6)
            if sample is right and arm == 'ledger06':
                b = next(x for x in rows(z, 'breakdown') if x['sample'] == 'all')
                assert (hits, both) == (73503, 73490) == (int(b['H128']), int(b['H128_and_H512']))
    for arm in ('ledger0', 'initial99', 'hard06'):
        assert int(table['true_alternative', arm]['H_count']) == 0
    return right


def check_timing(z, right):
    table = {r['arm']: r for r in rows(z, 'timing_summary')}
    assert len(table) == 24
    old = dict.fromkeys(table, 0)
    true = dict.fromkeys(table, 0)
    seen = set()
    total = 0
    for r in rows(z, 'timing_flags'):
        i, seed = int(r['case']), int(r['seed'])
        assert seed in range(4) and (i, seed) not in seen
        seen.add((i, seed))
        w = right[i]
        total += w
        for arm in table:
            f = int(r[arm])
            old[arm] += w * ((f >> 4) & 1)
            true[arm] += w * ((f >> 9) & 1)
    assert len({i for i, _ in seen}) == 17992 and len(seen) == 17992 * 4 and total == 111508
    for arm, r in table.items():
        assert (int(r['paths']), int(r['W4'])) == (17992, total)
        for key, hits in [('H512', old[arm]), ('true512', true[arm])]:
            assert int(r[key + '_n']) == hits
            assert float(r[key + '_pct']) == round(100 * hits / total, 6)
    assert [old[a] for a in ('two', 'delay32', 'delay64', 'delay128')] == [0, 0, 22655, 103149]
    assert (old['delay128_reopen3'], true['delay128_reopen3']) == (0, 109062)


if __name__ == '__main__':
    with ZipFile(HERE / (NAME + '.zip')) as archive:
        verify_files(archive)
        cases = list(rows(archive, 'cases'))
        assert len(cases) == 33525
        check_timing(archive, check_main(archive, cases))
    print('Thought gravity: verified 41 archive members, 28 main arms and 24 timing arms.')
