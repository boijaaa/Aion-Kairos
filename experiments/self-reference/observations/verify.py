"""Recalculate descriptive statistics from the published counts, Python 3.10+."""
import json
import math
from collections import Counter
from pathlib import Path
from statistics import NormalDist


def wilson(x, n):
    z = NormalDist().inv_cdf(0.975)
    p = x / n
    d = 1 + z**2 / n
    mid = (p + z**2 / (2 * n)) / d
    radius = z / d * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2))
    return mid - radius, mid + radius


def newcombe(x, m, y, n):
    a, b = x / m, y / n
    la, ha = wilson(x, m)
    lb, hb = wilson(y, n)
    return a - b, a - b - math.hypot(a - la, hb - b), a - b + math.hypot(ha - a, b - lb)


data = json.loads(Path(__file__).with_name("counts.json").read_text(encoding="utf-8"))
for subset, windows in data["commits"].items():
    for gap, (before, after) in windows.items():
        print(subset, gap, before, after, f"ratio={after / before:.2f}")

groups, tags = Counter(), Counter()
same = 0
for a, b, n in data["ratings"]:
    same += n * (set(a) == set(b))
    if "X" in (a, b) or (len(a) > 1) != (len(b) > 1):
        groups["pending"] += n
    else:
        groups["cross" if len(a) > 1 else "single"] += n
    for tag in sorted(set(a) & set(b) - {"X"}):
        tags[tag] += n
print("interventions", groups.total(), dict(groups), "matches", same, "tags", dict(tags))

counts = {"cross": Counter(), "single": Counter()}
for group, limit, transfer, proof, n in data["outcomes"]:
    counts[group].update(total=n, limit=n * limit, transfer=n * transfer, proof=n * proof,
                         both=n * (transfer and proof), either=n * (transfer or proof))
for group, values in counts.items():
    print(group, dict(values), f"either={values['either'] / values['total']:.1%}")
cross, single = counts.values()
diff, low, high = newcombe(cross["either"], cross["total"], single["either"], single["total"])
print(f"cross - single (percentage points): {diff * 100:+.1f}, 95% CI [{low * 100:+.1f}, {high * 100:+.1f}]")
