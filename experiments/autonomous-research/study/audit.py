"""Replay the ten numerical experiments and compare the recorded event order."""
from pathlib import Path
from collections import Counter
import csv
import hashlib
import itertools
import shutil
import subprocess
import sys
import tempfile

if not __debug__:
    raise SystemExit("Checks require assertions. Disable -O and PYTHONOPTIMIZE.")
HERE = Path(__file__).resolve().parent

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

with (HERE / 'protocol/public-files.csv').open(encoding='utf-8', newline='') as f:
    EDITS = {row['record']: row for row in csv.DictReader(f)}
assert set(EDITS) == {f'{t}/README.md' for t in 'ABCD'} | {
    'protocol/prompt-ja.txt', 'protocol/followup.txt'
}


def matches(row):
    name = row['record']
    expected = (row['sha256'], int(row['bytes']))
    if name in EDITS:
        edit = EDITS[name]
        assert expected == (edit['source_sha256'], int(edit['source_bytes']))
        expected = (edit['published_sha256'], int(edit['published_bytes']))
    return expected == (digest(HERE / name), (HERE / name).stat().st_size)


def audit_history():
    with (HERE / 'protocol/observed.csv').open(encoding="utf-8", newline="") as f:
        records = list(csv.DictReader(f))
    assert all(map(matches, records))
    index = {row['record']: i for i,row in enumerate(records)}
    for track in 'ABC':
        expected = ['protocol/design-ja.md', 'protocol/prompt-ja.txt']
        for i in [1,2,3]:
            expected += [f'{track}/plan{i}.md', f'{track}/summary{i}.csv', f'{track}/result{i}.md']
        expected += [f'{track}/plan4.md']
        ids = [index[name] for name in expected]
        assert ids == sorted(ids), (track, ids)
        times = [int(records[i]['file_mtime_ns']) for i in ids]
        assert all(a < b for a,b in zip(times,times[1:])), track
        for name in expected:
            entries = [r for r in records if r['record']==name]
            assert all(matches(r) for r in entries), name
        print(f'{track} | plans, result tables and reports in order, hashes verified')

def replay(track):
    source = HERE / track
    with tempfile.TemporaryDirectory() as d:
        dest = Path(d)
        for file in source.glob('*.py'):
            shutil.copyfile(file, dest / file.name)
        for i in [1,2,3]:
            name = f'e{i}.py' if track=='C' else f'exp{i}.py'
            result = subprocess.run([sys.executable, '-B', name], cwd=d, capture_output=True, check=True)
            filename = f'summary{i}.csv'
            regenerated = dest / filename
            actual = regenerated.read_bytes() if regenerated.exists() else result.stdout
            assert actual.replace(b'\r\n', b'\n') == (source / filename).read_bytes().replace(b'\r\n', b'\n'), (track,filename)
            print(f'{track} | {filename} reproduced')


def supplementary():
    with (HERE / 'protocol/observed2.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    assert all(map(matches, rows))
    names = ['protocol/followup.txt', 'D/plan1.md', 'D/summary1.csv', 'D/result1.md', 'D/plan2.md']
    keep = [row for row in rows if row['record'] in names]
    assert [row['record'] for row in keep] == names
    assert all(matches(row) for row in keep)
    actual = subprocess.check_output([sys.executable,'-B','exp1.py'],cwd=HERE/'D')
    assert actual.replace(b'\r\n',b'\n') == (HERE/'D/summary1.csv').read_bytes()
    print("D | verified plan order and reproduced summary1.csv")
    sys.path.insert(0,str(HERE/'A'))
    from circuit import R
    patterns = set(row[:32] for row in R)
    distance = Counter(sum(x!=y for x,y in zip(u,v)) for u,v in itertools.combinations(patterns, 2))
    assert (len(patterns),sum(distance.values()),min(distance),distance[4]) == (264,34716,4,1914)
    print("D | independently checked all 34,716 pairwise distances")

if __name__ == '__main__':
    audit_history()
    for track in 'ABC':
        replay(track)
    supplementary()
    subprocess.run([sys.executable,'-B',str(HERE/'verify_c.py')],check=True)
