"""Verify the release without executing archived code. --join writes a new ZIP."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')
import argparse
import csv
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
NAME = 'SIE-NL-SIE-Negation-AG'
FULL = 'cc23ba26c03f80632e99f5fc8773ac47b4642bcfdb534616de5bd630e614b068'


def validate(z, folder):
    names = z.namelist()
    assert len(names) == len(set(names))
    assert sum(m.file_size for m in z.infolist()) < 64 * 1024**2
    for m in z.infolist():
        path = PurePosixPath(m.filename)
        assert path.parts[0] == folder and '..' not in path.parts
        assert str(path) == m.filename and chr(92) not in m.filename and ':' not in m.filename
        assert (m.external_attr >> 16) & 0o170000 in (0, 0o100000)
    lines = z.read(folder+'/SHA256SUMS.txt').decode().splitlines()
    index = {path: h for h, path in (line.split('  ', 1) for line in lines)}
    assert len(lines) == len(index) == len(names)-1
    for path, expected in index.items():
        raw = z.read(folder+'/'+path)
        assert sha256(raw).hexdigest() == expected, path
        if path.endswith('.py'):
            compile(raw, path, 'exec')
    return index


def rows(name):
    with (HERE/name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--join', action='store_true', help='Reassemble the full ZIP in the current directory')
    args = ap.parse_args()
    archive = b''.join((HERE/'archive'/f'{NAME}.zip.{i:03}').read_bytes() for i in range(1, 4))
    assert sha256(archive).hexdigest() == FULL
    with ZipFile(BytesIO(archive)) as z:
        full = validate(z, NAME)
    with ZipFile(HERE/(NAME+'-lite.zip')) as z:
        lite = validate(z, NAME+'-lite')
    assert len(full) == 45 and len(lite) == 40
    assert set(lite) == {f for f in full if not f.endswith('.csv.gz')}
    assert all(full[f] == lite[f] for f in lite if f != 'README-ja.md')
    for f in ('summary.csv','paired.csv','ablation.csv','splits.csv','counterexamples.csv','audit.txt',
              NAME+'.html','experiment.py','policy_s.py','policy_n.py'):
        key = ('results/' if f.endswith(('.csv','.txt')) else '')+f
        assert sha256((HERE/f).read_bytes()).hexdigest() == full[key]
    data = rows('summary.csv')
    assert len(data) == 210 and sum(int(r['n']) for r in data) == 3275153
    table = {(r['dataset'], r['mode'], r['when'], r['arm']): r for r in data}
    assert len(table) == len(data)
    for (d,m,t,a), r in table.items():
        assert a in 'ABCDEFG' and len(a) == 1
        assert abs(int(r['ok_weight']) / int(r['weight']) - float(r['ok'])) < 1e-9
        assert abs(int(r['hit']) / (16*int(r['weight'])) - float(r['action'])) < 1e-9
        if m == 'fact':
            assert all(r[k] == table[d,'reason',t,a][k] for k in r if k not in ('mode','bytes'))
    assert [int(table['wide','reason','0',a]['ok_weight']) for a in 'ABCDEFG'] == [
        8465,7940,8665,8202,7521,8568,8601]
    assert [int(table['wide',m,t,'F']['ok_weight']) for m,t in
            [('none','0'),('reject','0'),('reason','1')]] == [5779,6253,7708]
    failures = rows('counterexamples.csv')
    assert len({r['id'] for r in failures}) == len(failures) == 54
    assert all(int(r['fixed_end']) == 1 and int(r['reason_end']) > 1 for r in failures)
    print('SIE x NL-SIE: archives, code, tables, 210 conditions and 54 counterexamples verified.')
    if args.join:
        target = Path(NAME+'.zip')
        if not target.exists():
            with target.open('xb') as dest:
                dest.write(archive)
        if sha256(target.read_bytes()).hexdigest() != FULL:
            raise SystemExit('Different file already exists. No overwrite.')
        print('Full ZIP verified:', target)


if __name__ == '__main__':
    main()
