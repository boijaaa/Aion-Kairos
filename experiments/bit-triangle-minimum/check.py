"""Verify stored data and distribution. Optionally regenerate all data off-tree."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

import minimum

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / 'results'
NAME = 'Bit-Triangle-Minimum'


def table(name):
    with (RESULTS / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def main():
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument('--full', action='store_true')
    args = options.parse_args()
    archive = ROOT / (NAME + '.zip')
    if archive.is_file():
        paths = sorted([*ROOT.glob('*.py'), ROOT / 'README.md', ROOT / (NAME + '.html'),
                        *(p for p in RESULTS.iterdir() if p.is_file())])
        with ZipFile(archive) as z:
            want = {NAME + '/' + p.relative_to(ROOT).as_posix(): p for p in paths}
            assert set(want) == set(z.namelist()) and len(want) == len(z.namelist())
            for key, path in want.items():
                assert z.read(key) == path.read_bytes(), key
        print(f'Checked {len(paths)} archive members')
    elif ROOT.name == 'bit-triangle-minimum' and ROOT.parent.name == 'experiments':
        raise AssertionError('Distribution ZIP missing from repository')

    examples = json.loads((RESULTS / 'examples.json').read_text(encoding='utf8'))
    for label, item in examples.items():
        observed = json.loads(json.dumps(minimum.describe(item['rows'])))
        assert observed == item, label
    locks = table('locks.csv')
    assert len(locks) == len({(r['width'],r['locked']) for r in locks}) == 85
    costs = {(int(r['width']),r['locked']): (int(r['minimum']),int(r['ways'])) for r in locks}
    assert costs[8,''] == (4,216) and costs[9,''] == (3,16) and costs[10,''] == (3,32)
    assert costs[9,'B9'] == (4,280) and costs[10,'B9'] == (3,16)
    assert costs[10,'B9 B10'] == (4,344)
    sets = [set(r['cells'].split()) for r in table('optimal_sets.csv')
            if r['case']=='p4q4u1' and r['last_locked']=='0']
    assert len(sets)==16 and set.intersection(*sets)=={'B9'}
    mandatory = table('mandatory.csv')
    assert len(mandatory)==679
    for r in mandatory:
        p,q,u,n = (int(r[key]) for key in ('p','q','u','width'))
        t,rem = divmod(p+q,3)
        required = u==1 and rem==2 and min(p,q)>=t+1
        assert r['mandatory'] == ('B'+str(n) if required else '')
    if args.full:
        with tempfile.TemporaryDirectory() as temp:
            work=Path(temp)
            subprocess.run([sys.executable,'-B',str(ROOT/'run.py'),'--out',temp],
                           cwd=ROOT,check=True)
            assert {p.name for p in RESULTS.iterdir()}=={p.name for p in work.iterdir()}
            for p in RESULTS.iterdir():
                assert (work/p.name).read_bytes()==p.read_bytes(), p.name
        print('All regenerated files match')
    print('Bit Triangle checks passed')


if __name__=='__main__':
    main()
