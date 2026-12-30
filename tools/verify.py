"""Validate a Git checkout or an extracted source archive without rewriting its results."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import argparse
import csv
import gzip
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'SHA256SUMS.txt'
NATURAL = Path('v0.7/series-and-parallel/natural-agreement')
HEADERLESS = {'results/aligned_observations.csv', 'results/final_logos.csv'}
# Reading copies of code whose data is only in the ZIP next to them. X/check.py runs after unpacking
# As-You-Wish-X.zip. The three shanti/check.py files are imported as a module and never run alone.
AS_YOU_WISH = Path('experiments/as-you-wish')
READ_ONLY = {AS_YOU_WISH / p / 'check.py' for p in ('X', 'XII/shanti', 'XIII/shanti', 'XIV/shanti')}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tracked():
    out = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT)
    return sorted(Path(p) for p in out.decode().split('\0') if p and p != MANIFEST.name)


def refresh():
    if not (ROOT / '.git').exists():
        raise SystemExit('Refresh the manifest from a Git checkout after staging the files.')
    lines = [f'{digest(ROOT / p)}  {p.as_posix()}\n' for p in tracked()]
    MANIFEST.write_text(''.join(lines), encoding='utf-8', newline='\n')


def manifest():
    files = {}
    for line in MANIFEST.read_text(encoding='utf-8').splitlines():
        expected, name = line.split('  ', 1)
        p = Path(name)
        assert not p.is_absolute() and '..' not in p.parts and p not in files, name
        assert digest(ROOT / p) == expected, f'Checksum mismatch for {name}'
        files[p] = expected
    if (ROOT / '.git').exists():
        assert set(files) == set(tracked()), set(files) ^ set(tracked())
    print(f'Verified {len(files)} files against SHA256SUMS.txt', flush=True)
    return files


def check_csv(path):
    csv.field_size_limit(10 ** 9)
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8', newline='') as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader)
        if path.relative_to(ROOT).as_posix() not in HEADERLESS:
            assert len(header) == len(set(header)), (path, 'duplicate columns', header)
        for n, row in enumerate(reader, 2):
            assert len(row) == len(header), (path, n, len(header), len(row))


def check_sources(files, work):
    for p in files:
        src = ROOT / p
        (work / p).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, work / p)
        if p.name.endswith(('.csv', '.csv.gz')):
            check_csv(src)
        elif p.suffix == '.py':
            compile(src.read_bytes(), str(p), 'exec')
        elif p.suffix == '.md':
            for link in re.findall(r'\]\(([^)]+)\)', src.read_text(encoding='utf-8')):
                target = link.split('#')[0]
                if target and '://' not in target and not target.startswith('mailto:'):
                    assert (src.parent / target).exists(), (p, target)
        elif p.suffix == '.c':
            subprocess.run(['gcc', '-std=c11', '-O3', '-Wall', '-Wextra', '-Wpedantic', '-Werror',
                            '-fopenmp', '-fPIC', '-shared', str(src), '-lm', '-o', str(work / 'test.so')], check=True)
    print('CSV, Python, Markdown and C checks passed', flush=True)


def python(cwd, *args, env=None, **opts):
    return subprocess.run([sys.executable, '-B', *args], cwd=cwd, env=env, **opts)


def imports(work, files):
    for p in sorted(files):
        if p.name != 'run.py' or p.parts[0] != 'v0.7' or not p.with_name('engine.c') in files:
            continue
        folder = work / p.parent
        python(folder, '-c', 'import run', env=dict(os.environ, PATH=''), check=True)
        entry = 'engine' if folder.name == 'mutual-blindness' else 'build'
        python(folder, '-c', f'import run; run.{entry}()', check=True)
    python(work / 'v0.7/lonely-observer', '-O', '-c', """
import run
a, n, q = run.world()
if (len(set(map(tuple, a))), len(set(n[0])), len(q)) != (264, 13, 2):
    raise SystemExit('Optimized initialization failed')
""", check=True)


def run_checks(work, files):
    episodes = work / 'v0.6/original/episodes.csv'
    episodes.write_bytes(gzip.decompress(episodes.with_suffix('.csv.gz').read_bytes()))
    assert READ_ONLY <= set(files), READ_ONLY - set(files)
    checks = [p for p in sorted(files) if p not in READ_ONLY
              and (p.match('check*.py') or p == Path('v0.6/questions/verify.py'))]
    for p in checks:
        print(f'Checking {p}', flush=True)
        cwd = work / p.parent
        attempt = python(cwd, '-O', p.name, capture_output=True, text=True)
        # The archived Continuum checker uses a shorter assertion guard.
        guard = ('Run without -O.' if p == Path('experiments/proof-to-self-identification/09-continuum/check.py')
                 else 'Checks require assertions')
        assert attempt.returncode and guard in attempt.stderr, p
        python(cwd, p.name, check=True)
    for p, expected in files.items():
        assert digest(work / p) == expected, f'Check changed saved data in {p}'
    print(f'{len(checks)} check scripts passed', flush=True)
    print(f'Not run here, data is in the ZIP: {", ".join(p.as_posix() for p in sorted(READ_ONLY))}', flush=True)


def regenerate(work, files):
    folder = work / NATURAL
    for out in (folder / 'results', folder / 'question-only/results'):
        shutil.rmtree(out)
    for script in ('run.py', 'question_only.py'):
        python(folder, script, check=True)
    outputs = [p for p in files if NATURAL in p.parents and p.suffix == '.csv']
    assert set(outputs) == {p.relative_to(work) for p in folder.rglob('*.csv')}
    for p in outputs:
        assert digest(work / p) == files[p], p
    print(f'Regenerated {len(outputs)} tables for A–F and Q, byte-for-byte match')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--refresh', action='store_true', help='recompute hashes for paths in the Git index, using their working files')
    mode.add_argument('--regenerate', action='store_true', help='rerun the complete A–F and Q sweeps instead of the quick checks')
    args = parser.parse_args()
    if args.refresh:
        refresh()
        return
    os.environ.setdefault('OMP_NUM_THREADS', '2')
    files = manifest()
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        check_sources(files, work)
        if args.regenerate:
            regenerate(work, files)
        else:
            imports(work, files)
            run_checks(work, files)


if __name__ == '__main__':
    main()
