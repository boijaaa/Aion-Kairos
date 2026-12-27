"""Check the archived tables and examples in a temporary directory."""
if not __debug__:
    raise SystemExit("Checks require assertions. Disable -O and PYTHONOPTIMIZE.")

import argparse
import csv
import gzip
from itertools import zip_longest
from math import isclose
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def compare(a, b):
    with a.open(newline="") as f, b.open(newline="") as g:
        for i, (x, y) in enumerate(zip_longest(csv.reader(f), csv.reader(g)), 1):
            assert x and y and len(x) == len(y), (a.name, i)
            for left, right in zip(x, y):
                if left != right:
                    assert isclose(float(left), float(right), rel_tol=0, abs_tol=1e-10), (
                        a.name, i, left, right
                    )


def check(full):
    source = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for pattern in ("*.py", "*.c", "published.csv"):
            for file in source.glob(pattern):
                shutil.copy2(file, work)
        saved = source / "results"
        generated = work / "results"
        generated.mkdir()
        def run(script):
            subprocess.run([sys.executable, "-B", script + ".py"], cwd=work, check=True)
        if full:
            run("collect")
            with gzip.open(saved / "hist.csv.gz") as f, gzip.open(generated / "hist.csv.gz") as g:
                assert f.read() == g.read(), "histogram mismatch"
        else:
            for name in ("hist.csv.gz", "examples.csv"):
                shutil.copy2(saved / name, generated)
        for script in ("summarize", "followup", "robustness", "verify"):
            run(script)
        assert {p.name for p in saved.iterdir()} == {p.name for p in generated.iterdir()}
        for file in saved.glob("*.csv"):
            compare(file, generated / file.name)
    print("All self-application tables match.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true", help="regenerate from circuits first")
    check(parser.parse_args().full)
