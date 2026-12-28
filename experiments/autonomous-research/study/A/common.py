"""Shared definitions for the synthetic circuit experiments."""
import csv, io
from pathlib import Path
from functools import cache
from circuit import R, keep, ALL, choose, members

OWN = (False, False)
TYPES = [r[:32] for r in R]

@cache
def unique(s):
    return len({TYPES[j] for j in members(s)}) == 1

def save(number, rows):
    """Create once. On reruns, compare output bytes without touching the file."""
    out = io.StringIO(newline="")
    w = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    data = out.getvalue().encode()
    dest = Path(__file__).with_name(f"summary{number}.csv")
    if dest.exists():
        if dest.read_bytes() != data:
            raise RuntimeError(f"{dest.name} differs")
        print("Matched", dest.name)
    else:
        with dest.open("xb") as f:
            f.write(data)
        print(out.getvalue(), end="")

@cache
def ask(s, person, used):
    return choose(s, person, OWN, used)
