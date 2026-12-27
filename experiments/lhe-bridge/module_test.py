"""Compare the 64 subsets with a separate, trusted Logic Hybrid Engine checkout."""
from pathlib import Path
import csv, shutil, sys, tempfile, subprocess

if not __debug__:
    raise SystemExit('Checks require assertions.')


def compare(root):
    root = root.resolve()
    sequence = (root/'scripts/run_native.sh').read_text(encoding='utf8').splitlines()
    dirs, = [line.split(';')[0].split()[3:] for line in sequence if line.startswith('for module in ')]
    assert len(set(dirs)) == len(dirs) == 6 and all(d.isidentifier() for d in dirs)
    modules = [root/'modules'/d for d in dirs]
    assert (modules[4]/'results/reference_weights.tsv').read_bytes() == (modules[5]/'data/frozen_weights.tsv').read_bytes()
    with Path(__file__).with_name('module_replay.csv').open(encoding='utf8') as stream:
        cases = list(csv.DictReader(stream))
    assert [int(c['mask']) for c in cases] == list(range(64))
    for mask, case in enumerate(cases):
        chosen = [i for i in range(6) if mask >> i & 1]
        assert [f'M{i+1:02}' for i in chosen] == case['kept'].split()
        matches = 0
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for i in chosen:
                dest = work/dirs[i]
                shutil.copytree(modules[i], dest, ignore=shutil.ignore_patterns('target', 'build', '__pycache__'))
                for output in (dest/'results').iterdir():
                    if output.is_file() and not (i == 5 and output.name == 'frozen_predictions.tsv'):
                        output.unlink()
            for i in chosen:
                dest = work/dirs[i]
                cmds = [['tests/reference.py']] if i != 5 else [
                    ['tests/freeze.py', '--verify'], ['tests/grade.py', 'synthetic_answers.tsv']]
                for cmd in cmds:
                    subprocess.run([sys.executable, '-B', *cmd], cwd=dest, check=True, stdout=subprocess.DEVNULL)
                files = [f for f in (dest/'results').iterdir() if f.is_file()]
                assert len(files) == (3,2,3,3,4,3)[i]
                for f in files:
                    assert f.read_bytes() == (modules[i]/'results'/f.name).read_bytes(), (mask, i, f.name)
                    matches += 1
        assert matches == int(case['tables_confirmed'])
    print('All 64 subsets matched the recorded counts, including 576 file comparisons.')


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
