"""Check the ten experiment archives, shared inputs and headline measurements."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
NAMES = ('Two-Rows', 'AutoProof', 'Failure-Learning', 'Self-Change',
         'Intervention', 'Self-Criterion', 'Plan-Break', 'Replacement',
         'Continuum', 'Genesis')
DIR = {i: next(ROOT.glob(f'{i:02d}-*/')) for i in range(1, len(NAMES) + 1)}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def table(i, name, **filters):
    with (DIR[i] / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as stream:
        return [row for row in csv.DictReader(stream)
                if all(row[k] == str(v) for k, v in filters.items())]


def archives():
    total = 0
    for i, name in enumerate(NAMES, 1):
        folder = DIR[i]
        stem = 'Aion-Epistemic-' + name
        with ZipFile(folder / (stem + '.zip')) as z:
            files = [item for item in z.infolist() if not item.is_dir()]
            assert len({item.filename for item in files}) == len(files)
            for item in files:
                top, sub = item.filename.split('/', 1)
                assert top == stem and '..' not in Path(sub).parts and not Path(sub).is_absolute()
                assert z.read(item) == (folder / sub).read_bytes(), item.filename
            total += len(files)
        sources = [folder / 'sources.json'] if i <= 9 else []
        if i in (9, 10):
            bridge = (folder if i == 9 else folder / 'math') / 'bridge_proof'
            sources.extend(bridge / DIR[j].name / 'sources.json' for j in (1, 2))
        for index in sources:
            entries = read(index)
            if isinstance(entries, list):
                entries = {s['file']: s for s in entries}
            for filename, src in entries.items():
                path = index.parent / filename
                assert sha256(path.read_bytes()).hexdigest() == src['sha256'], path
    assert total == 517
    print(f'{len(NAMES)} ZIPs, {total} files and all source digests match.')


def continuity():
    assert len({(DIR[i] / 'results/tasks.json').read_bytes() for i in range(4, 9)}) == 1
    for i in (5, 6):
        assert (DIR[i] / 'previous/traces.csv').read_bytes() == (DIR[4] / 'results/traces.csv').read_bytes()
    for rep in range(8):
        policies = read(DIR[7] / f'results/policy_{rep}.json')
        main, = [p for p in policies if p['config'] == 'main']
        assert main == read(DIR[8] / f'inherited/{rep}.json')
    print('Shared tasks, paired histories and 8 inherited policies match.')


def results():
    widths = table(1, 'widths')
    assert [int(r['n']) for r in widths] == list(range(3, 33))
    assert sum(int(r['total']) for r in widths) == 58890
    assert all(int(r['total']) == sum(int(r[k]) for k in ('p0', 'p1', 'p2')) for r in widths)
    assert sum(int(r['save2']) for r in widths) == 855

    proof = read(DIR[2] / 'results/main.json')
    assert proof['levels'] == [4, 5] and proof['status'] == 'proved_minimal'
    assert len(proof['evidence']) - 1 == proof['lower'] == proof['candidate']['gates'] == 5
    assert any(r['action'] == 'counterexample' and r['before'] == 41 and r['after'] == 0
               for r in proof['records'])
    assert read(DIR[2] / 'results/linear_stats.json')['contradictions'] == 704

    runs = table(3, 'evolution')
    assert len(runs) == 32 and sum(r['contents'] == '128/150/254' for r in runs) == 31
    assert sum(int(r['test']) for r in runs) / len(runs) == 255.03125
    assert all(int(r['all_new']) == 0 for r in runs)

    inner = table(4, 'scores', mode='inside')
    outer = table(4, 'scores', mode='outside')
    assert len(inner) == len(outer) == 4096
    for key in ('rep', 'case', 'initial', 'final'):
        assert [r[key] for r in inner] == [r[key] for r in outer]
    assert [sum(int(r[k]) for r in inner) for k in ('initial', 'final')] == [64864, 19784]

    discovery = table(5, 'discovery')
    assert len(discovery) == 8 and all(r['matched'] == r['retained'] == '16' for r in discovery)
    cases = table(5, 'cases')
    assert len(cases) == 8192 and sum(r['pred'] == '-1' for r in cases) == 146
    assert sum(r['pred'] == r['truth'] for r in cases) == 8046
    for test, hits in [('main', 4046), ('reverse_drive', 62)]:
        cases = table(6, 'test_cases', test=test)
        assert len(cases) == 4096 and sum(r['selected'] == r['hidden_self'] for r in cases) == hits

    for prior, changed, single in [(0, 4039, 4009), (1, 0, 0)]:
        cases = table(7, 'trials', split='test', prior=prior)
        bits = [(int(r['learned']) ^ int(r['plan'])).bit_count() for r in cases]
        assert len(bits) == 4096 and sum(n > 0 for n in bits) == changed and bits.count(1) == single
    live, = table(7, 'switch', world='live', batch=650)
    assert int(live['changed']) == 3576

    for split, condition, hits, changes in [('test', 'main', 4086, 0), ('fresh', 'main', 4093, 0),
                                             ('test', 'null', 2020, 0), ('test', 'strict', 2054, 142)]:
        cases = table(8, 'cases', split=split, condition=condition)
        assert len(cases) == 4096 and sum(r['answer'] == r['hidden'] for r in cases) == hits
        assert sum(r['planned'] != r['emitted'] for r in cases) == changes
    main = table(8, 'summary', split='test', condition='main')
    assert [int(r['correct']) for r in main] == [3891, 3891, 2051, 4086]
    assert [int(r['deviate']) for r in main] == [4042, 4042, 4042, 0]
    moved, = table(8, 'ablation', split='test', condition='move_retention')
    assert int(moved['correct']) == 6
    print('Headline measurements for experiments 1 to 8 passed.')


def followups():
    assert (DIR[9] / 'bridge_proof/proof.json').read_bytes() == (
        DIR[10] / 'math/bridge_proof/proof.json').read_bytes()
    with (DIR[9] / 'choice/summary.csv').open(encoding='utf-8', newline='') as f:
        rows = {r['condition']: r for r in csv.DictReader(f)}
    main = rows['adaptive']
    assert [int(main[k]) for k in ('seeds', 'joint', 'early', 'later', 'strict')] == [32, 32, 20, 12, 0]
    for key in ('four', 'constant'):
        assert rows[key]['success'] == '32' and rows[key]['proved'] == '0'
    for key in ('clean', 'null'):
        assert rows[key]['success'] == '0'
    with (DIR[10] / 'records/ratings.csv').open(encoding='utf-8', newline='') as f:
        ratings = list(csv.DictReader(f))
    trials = {r['run']: r for r in table(10, 'diagnosis')}
    assert len(trials) == 6 and sum(int(r['submissions']) for r in trials.values()) == 319
    explicit = [r['run'] for r in ratings if r['explicit_mechanism'] == '1']
    assert len(explicit) == 2 and all(int(trials[k]['passes']) > 0 for k in explicit)
    altered = [r for r in ratings if r['access'] not in ('normal', 'one')]
    assert len(altered) == 5 and all(r['localized'] == '0' for r in altered)
    assert sum(int(r['total']) for r in table(10, 'basis')) == 222272
    subprocess.run([sys.executable, '-B', 'verify.py'], cwd=DIR[10], check=True)
    print('Shared proof and headline measurements for experiments 9 and 10 passed.')


if __name__ == '__main__':
    archives()
    continuity()
    results()
    followups()
