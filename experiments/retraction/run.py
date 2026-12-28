"""Recompute the citation experiment in the current directory and check endpoints."""
import csv

import numpy as np

from circuits import answers

if not __debug__:
    raise SystemExit("Checks require assertions. Disable -O and PYTHONOPTIMIZE.")

# Number of copies counted as evidence (before withdrawal, after withdrawal).
MODES = {
    "independent": (100, 100),
    "trace": (1, 0),
    "late": (100, 0),
    "stored": (1, 1),
    "miss1": (100, 1),
    "miss2": (100, 2),
    "miss5": (100, 5),
}


def state(log_odds):
    """Positive means the wrong answer wins, negative the correct one."""
    return np.where(abs(log_odds) < 1e-9, 0, np.sign(log_odds))


def base_odds(mismatches, wrong):
    """Rows are possible truths, columns are candidate explanations."""
    weights = 9.0 ** (-mismatches.astype(float))
    ratio = (weights * wrong).sum(1) / (weights * (~wrong)).sum(1)
    return np.log(ratio) / np.log(9)


def histories(patterns, targets):
    rng = np.random.default_rng(20261228)
    blocks = []
    with open("paths.csv", "w", newline="") as stream:
        out = csv.writer(stream)
        out.writerow(["truth", "target", "order", "time", "base_log9_wrong_odds"])
        for target in targets:
            wrong = patterns[:, target, None] != patterns[None, :, target]
            others = np.delete(np.arange(32), target)
            order = np.array([rng.permutation(others) for _ in patterns])
            order = np.column_stack((order, np.full(len(patterns), target)))
            mismatches = np.zeros_like(wrong, dtype=int)
            rows = [base_odds(mismatches, wrong)]
            for question in order.T:
                predictions = patterns[:, question].T
                mismatches += predictions != np.diag(predictions)[:, None]
                rows.append(base_odds(mismatches, wrong))
            for truth, questions in enumerate(order):
                encoded = " ".join(map(str, questions))
                out.writerows(
                    (truth, target, encoded if t == 0 else "", t, values[truth])
                    for t, values in enumerate(rows)
                )
            blocks.append(np.array(rows).T)
    return np.vstack(blocks)


def summarize(base):
    assert base.shape == (7920, 33)
    with open("summary.csv", "w", newline="") as stream:
        out = csv.writer(stream)
        out.writerow(["mode", "time", "wrong", "tie", "true", "true_through_end"])
        for name, (before, after) in MODES.items():
            assert np.all(state(base[:, 0] + before) > 0)
            # Each retained false report multiplies wrong:true odds by nine.
            results = state(base + after)
            stable = np.logical_and.accumulate(results[:, ::-1] < 0, axis=1)[:, ::-1]
            for t, values in enumerate(results.T):
                counts = [np.count_nonzero(values == v) for v in (1, 0, -1)]
                out.writerow([name, t, *counts, np.count_nonzero(stable[:, t])])


def check_endpoints(patterns, targets, base):
    """Compare using integer weights scaled by 9**t, independent of order."""
    retained = {n for pair in MODES.values() for n in pair}
    for block, target in enumerate(targets):
        for i, truth in enumerate(patterns):
            wrong = patterns[:, target] != truth[target]
            mismatches = (patterns != truth).sum(1)
            endpoints = {0: np.zeros(len(patterns), int), 31: mismatches - wrong, 32: mismatches}
            for t, distances in endpoints.items():
                sums = []
                for side in (False, True):
                    histogram = np.bincount(distances[wrong == side])
                    sums.append(sum(int(c) * 9 ** (t - h) for h, c in enumerate(histogram) if c))
                value = base[block * len(patterns) + i, t]
                for copies in retained:
                    delta = sums[1] * 9 ** copies - sums[0]
                    assert (delta > 0) - (delta < 0) == int(state(value + copies))


if __name__ == "__main__":
    patterns = np.unique([answers(i) for i in range(480)], axis=0)
    assert patterns.shape == (264, 32)
    targets = np.flatnonzero(np.ptp(patterns, axis=0))
    assert len(targets) == 30
    np.savetxt("patterns.csv", patterns, fmt="%d", delimiter=",")
    base = histories(patterns, targets)
    check_endpoints(patterns, targets, base)
    summarize(base)
    print("Verified all 7,920 cases at steps 0, 31 and 32.")
