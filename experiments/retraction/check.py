"""Check all archived paths and the published summary without modifying either."""
if not __debug__:
    raise SystemExit("Checks require assertions. Disable -O and PYTHONOPTIMIZE.")

import csv
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
MODES = {"independent": 100, "trace": 0, "late": 0, "stored": 1,
         "miss1": 1, "miss2": 2, "miss5": 5}
counts = {(k, t): [0, 0, 0, 0] for k in set(MODES.values()) for t in range(33)}

with ZipFile(HERE / "Aion-Kairos-Retraction.zip") as archive:
    public = {"summary.csv", "run.py", "circuits.py"}
    assert sorted(archive.namelist()) == sorted(public | {"paths.csv", "patterns.csv", "README.md"})
    for name in public:
        assert archive.read(name) == (HERE / name).read_bytes(), name
    assert (HERE / "README.md").read_bytes().endswith(archive.read("README.md"))
    patterns = list(csv.reader(TextIOWrapper(archive.open("patterns.csv"), encoding="utf-8")))
    assert len(patterns) == len(set(map(tuple, patterns))) == 264
    assert all(len(row) == 32 and set(row) <= {"0", "1"} for row in patterns)
    targets = [j for j, column in enumerate(zip(*patterns)) if len(set(column)) > 1]
    assert len(targets) == 30
    reader = csv.DictReader(TextIOWrapper(archive.open("paths.csv"), encoding="utf-8"))
    for target in targets:
        for truth in range(264):
            values = []
            for t in range(33):
                row = next(reader)
                assert [int(row[f]) for f in ("target", "truth", "time")] == [target, truth, t]
                if t == 0:
                    order = list(map(int, row["order"].split()))
                    assert sorted(order) == list(range(32)) and order[-1] == target
                else:
                    assert not row["order"]
                values.append(float(row["base_log9_wrong_odds"]))
            assert values[0] + 1 >= 1e-9
            for k in set(MODES.values()):
                stable = True
                for t in reversed(range(33)):
                    v = values[t] + k
                    stable = stable and v <= -1e-9
                    result = counts[k, t]
                    result[1 if abs(v) < 1e-9 else (0 if v > 0 else 2)] += 1
                    result[3] += int(stable)
    assert next(reader, None) is None

with (HERE / "summary.csv").open(encoding="utf-8", newline="") as stream:
    rows = csv.reader(stream)
    assert next(rows) == ["mode", "time", "wrong", "tie", "true", "true_through_end"]
    for mode, k in MODES.items():
        for t in range(33):
            assert next(rows) == [mode, str(t), *map(str, counts[k, t])], (mode, t)
    assert next(rows, None) is None
print("Checked 7,920 histories, 33 time points and all 231 summary rows.")
