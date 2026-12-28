"""Read-only audit by default. --reproduce NEW_DIR rebuilds the five studies there."""
if not __debug__:
    raise SystemExit("Checks require assertions. Disable -O and PYTHONOPTIMIZE.")

import argparse
import csv
from io import StringIO
from pathlib import Path, PurePosixPath
from statistics import mean
import subprocess
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
STUDIES = ('First-Move', 'Replay', 'Two-Step', 'Rebuild', 'Integration')


def packages():
    for index, label in enumerate(STUDIES, 1):
        name = 'Aion-Kairos-' + label
        folder = ROOT / f'{index:02d}-{label.lower()}'
        yield folder, name, folder / (name + '-repro.zip')


def inspect():
    tables = []
    for folder, name, path in packages():
        with ZipFile(path) as z:
            assert z.testzip() is None and len(z.namelist()) == len(set(z.namelist()))
            files = {}
            for member in z.namelist():
                p = PurePosixPath(member)
                assert p.parts[0] == name and '..' not in p.parts and ':' not in member
                assert str(p) == member and chr(92) not in member and len(p.parts) > 1
                rel = p.relative_to(name).as_posix()
                data = z.read(member)
                files[rel] = data
                if p.suffix == '.py':
                    compile(data, member, 'exec')
            assert {'README.md', 'requirements.txt', 'design.md', 'reproduce.py', 'generated.sha256'} <= files.keys()
            assert (folder / (name+'.html')).read_bytes() == files[name+'.html']
            for page in folder.glob('*.csv'):
                key = 'extra/results.csv' if page.name == 'extra-results.csv' else page.name
                assert page.read_bytes() == files[key], page
            tables.append({key: list(csv.DictReader(StringIO(data.decode('utf8')), strict=True))
                           for key, data in files.items() if key.endswith('.csv')})
    return tables


def select(rows, **cols):
    return [r for r in rows if all(r[k] == str(v) for k,v in cols.items())]


def one(rows, **cols):
    match = select(rows, **cols)
    assert len(match) == 1, cols
    return match[0]


def estimate(table, source='seeds.csv', metric='first', **cols):
    rows = select(table[source], **cols)
    assert sorted(int(r['seed']) for r in rows) == list(range(128)), cols
    return mean(float(r[metric]) for r in rows)


def audit(tables):
    f, r, t, v, i = tables
    first = [estimate(f, setting='main', arm=x) for x in 'AB']
    assert [round(x,2) for x in first] == [58.16, 58.14]
    for label, val in zip('AB', first):
        assert abs(val-estimate(r,'move_seeds.csv',setting='original32',method=label)) < 1e-8
    for method, expected in [('ignore',58.74), ('matched',61.87)]:
        rr = select(r['scene_seeds.csv'], setting='clean16', subset='unseen', method=method)
        n = sum(int(row['n']) for row in rr)
        assert n == 196110 and len(rr) == 128
        assert round(mean(float(row['accuracy']) for row in rr),2) == expected
    move = [estimate(r,'move_seeds.csv',setting='clean16',method=k) for k in 'AH']
    assert [round(x,2) for x in move] == [52.31,52.97]
    def two(mode,n):
        return estimate(t,setting='clean16',mode=mode,n=n)
    assert abs(two('loop',0)-move[0]) < 1e-8
    assert [round(two(k,320),2) for k in ('loop','late')] == [53.73,53.83]
    def rebuild(mode):
        return estimate(v,setting='clean16',stream='natural',mode=mode)
    assert abs(two('loop',320)-rebuild('hold')) < 1e-8
    assert round(rebuild('rebuild'),2) == 53.63
    flip = one(v['flips.csv'],setting='clean16',stream='natural',scope='issued')
    n = int(flip['n'])
    assert n == 202661
    assert [round(100*(int(flip['both_right'])+int(flip[k]))/n,2) for k in ('lost','gained')] == [61.09,59.56]
    assert abs(rebuild('cascade')-estimate(i,basis='plain',method='reset')) < 1e-8
    for basis, expected in [('plain',[90.51,12.40,11.76]),('mixed',[90.51,29.93,12.67])]:
        assert [round(estimate(i,basis=basis,method=m,metric='teacher_flip'),2) for m in 'ABC'] == expected
    assert [round(estimate(i,basis='plain',method=m),2) for m in 'ABC'] == [51.27,57.29,57.31]
    print('Verified five packages, public tables, per-seed metrics and shared baselines.', flush=True)


def rebuild_all(target):
    target = target.resolve()
    target.mkdir(parents=True, exist_ok=False)
    count = 0
    dirs = []
    for folder, name, path in packages():
        with ZipFile(path) as z:
            z.extractall(target)
            cwd = target / name
            dirs.append(cwd)
            subprocess.run([sys.executable,'-B','reproduce.py'],cwd=cwd,check=True)
            for member in z.namelist():
                if member.endswith('.csv'):
                    assert z.read(member) == (target / member).read_bytes(), member
                    count += 1
    for ix, script, previous in [(1,'audit.py','trials.csv.gz'),(2,'audit.py','records.npz'),
                                  (3,'audit.py','cycles.npz'),(4,'verify.py','records.npz')]:
        subprocess.run([sys.executable,'-B',script,'--previous',str(dirs[ix-1]/previous)],
                       cwd=dirs[ix],check=True)
    print(f'Reproduced {count} CSV tables and verified the four transitions.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reproduce', type=Path, metavar='NEW_DIR')
    args = parser.parse_args()
    audit(inspect())
    if args.reproduce:
        rebuild_all(args.reproduce)
