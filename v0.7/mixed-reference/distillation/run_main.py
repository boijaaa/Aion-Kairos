"""本実験。main/ に生データ、集計2表、実行の記録を保存する。

    python3.12 run_main.py
"""
import hashlib
import math
import platform
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from search import KINDS, LOOKS, MAIN_PAIRS, RULES, STYLES, WAYS, difference, histories, reached, write_csv  # noqa: E402
from world import ANSWERS, N, VARYING  # noqa: E402

RAW_HEADER = ('set proposals target centre first five kept told match_circuits_left match_patterns_left '
              'replay_circuits_left replay_patterns_left u6 v6 u7 v7 u8 v8').split()
RAW_HEADER += [f'{rule}_{style}_{name}' for rule, style in WAYS for name in ('looked', 'told', 'left_before', 'arrived_at')]


def raw_row(h):
    listed = lambda numbers: ' '.join(map(str, numbers))
    row = [h['set'], h['proposals'], h['target'], h['centre'], h['first'], listed(h['five']), int(h['kept'])]
    if h['kept']:
        row.append(listed(h['told']))
        row += [count for rule in RULES for count in h['left'][rule]]
        row += [repr(x) for pair in h['numbers'] for x in pair]
        for way in WAYS:
            x = h['ways'][way]
            row += [listed(x['looked']), listed(x['told']), listed(x['left_before']), x['arrived_at']]
    return row + [''] * (len(RAW_HEADER) - len(row))


def result_rows(kept):
    for kind in KINDS:
        group = [h for h in kept if h['proposals'] == kind]
        for rule in RULES:
            counts = {'one_pattern_after_five': sum(h['left'][rule][1] == 1 for h in group)}
            counts.update({f'{style}_by_look_8': sum(reached(h['ways'][rule, style]) for h in group) for style in STYLES})
            for measure, count in counts.items():
                yield [kind, rule, measure, count, len(group), round(100 * count / len(group), 4)]


def pair_rows(kept):
    for kind in KINDS:
        group = [h for h in kept if h['proposals'] == kind]
        for left, right in MAIN_PAIRS:
            d = [reached(h['ways'][left]) - reached(h['ways'][right]) for h in group]
            yield [kind, '/'.join(left), '/'.join(right), d.count(1), d.count(-1), len(d), *difference(d)]


def main():
    began, out = time.time(), HERE / 'main'
    out.mkdir(exist_ok=True)
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    log = [f'python {platform.python_version()} ({platform.system()} {platform.machine()})', 'python3.12 run_main.py',
           f'計算を始める前の 予想.md の SHA-256: {digest(HERE / "予想.md")}',
           f'回路 {N}、応答列 {len(set(ANSWERS))} 種類、答えが一定でない問い {len(VARYING)}']
    rows = list(histories())
    kept = [h for h in rows if h['kept']]
    write_csv(out / 'history_raw.csv', RAW_HEADER, map(raw_row, rows))
    write_csv(out / 'history_results.csv', 'proposals condition measure count histories pct'.split(), result_rows(kept))
    write_csv(out / 'history_pairs.csv', 'proposals left right left_only right_only histories mean_difference_points ci95_low_points ci95_high_points'.split(), pair_rows(kept))
    for kind in KINDS:
        share = [h['left']['replay'][0] / h['left']['match'][0] for h in kept if h['proposals'] == kind]
        log.append(f'{kind}: 採用 {len(share)} 件、5案後の replay 候補回路数 ÷ match 候補回路数の平均 {100 * math.fsum(share) / len(share):.4f}%')
    log += [f'{digest(out / name)}  main/{name}' for name in ('history_raw.csv', 'history_results.csv', 'history_pairs.csv')]
    log.append(f'かかった時間 {time.time() - began:.0f} 秒')
    (out / 'run_log.txt').write_text('\n'.join(log) + '\n', encoding='utf-8')
    print('\n'.join(log))


if __name__ == '__main__':
    main()
