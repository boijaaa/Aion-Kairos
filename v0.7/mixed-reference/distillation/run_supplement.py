"""補足分析。main/ に保存済みの生データと、追加10組のシードから、supplement/ に7つの表と実行の記録を保存する。

    python3.12 run_supplement.py [同時に使うプロセスの数。省略すると2]

表の source は、main seed が主シード(78、1227)、ten extra seeds が追加10組の合算。
expected は選択確率から計算した期待値、actual は実際に選んだ結果。
"""
import csv
import hashlib
import math
import platform
import sys
import time
from fractions import Fraction
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from search import KINDS, MAIN_PAIRS, RULES, STYLES, WAYS, Searcher, difference, histories, write_csv  # noqa: E402
from world import ANSWERS, pointable  # noqa: E402

SIX_PAIRS = MAIN_PAIRS + [(('replay', 'far'), ('replay', 'any')), (('replay', 'near'), ('replay', 'any'))]
MISS_PAIRS = [('near', 'far'), ('any', 'far'), ('any', 'near'), ('any', 'wiring_far')]            # 差は後者から前者を引く
EXTRA_SEEDS = [(1000 + i, 2000 + i) for i in range(1, 11)]
CI = ['ci95_low_points', 'ci95_high_points']
name = '/'.join


# ------------------------------------------------------------ 1つの履歴から要る分だけ取り出す
def first_look(five, told, start):
    """初期履歴が決まったときの6本目の成功確率。分数のまま計算する。start は5案の履歴を見終えた探す側。"""
    weight = {}
    for j in start['replay'].left:
        ways = 1
        for step, p in enumerate(five):
            ways *= len(pointable(p, j, told[:step]))
        weight[j] = Fraction(1, ways)
    total = sum(weight.values())
    chance = dict.fromkeys((ANSWERS[j] for j in weight), Fraction(0))
    for j, w in weight.items():
        chance[ANSWERS[j]] += w / total
    hit, possible = {}, {}
    for rule, style in WAYS:
        group = start[rule].leaders(style)
        hit[rule, style] = sum((chance.get(ANSWERS[j], Fraction(0)) for j in group), Fraction(0)) / len(group)
        possible[rule, style] = Fraction(sum(j in weight for j in group), len(group))
    h0, c0, a = hit['match', 'any'], possible['match', 'any'], hit['replay', 'any']
    if sum(chance.values()) != 1 or h0 != c0 * a:
        raise RuntimeError('確率の合計が1でないか、h0 = c0 × a が成り立たない')
    parts = {}
    for style in STYLES[1:]:
        h, c = hit['match', style], possible['match', style]
        parts[style] = h - h0, (c - c0) * a, h - c * a
        if parts[style][0] != parts[style][1] + parts[style][2]:
            raise RuntimeError('h - h0 の分解が成り立たない')
    return hit, possible, max(chance.values()), parts


def brief(h):
    hit, possible, top, parts = first_look(h['five'], h['told'], h['start'])
    return {'proposals': h['proposals'],
            'patterns': {rule: h['left'][rule][1] for rule in RULES},
            'at': {way: h['ways'][way]['arrived_at'] for way in WAYS},
            'before_7': {way: (h['ways'][way]['left_before'] + [None])[1] for way in WAYS},
            'hit': {way: float(x) for way, x in hit.items()},
            'possible': {way: float(x) for way, x in possible.items()},
            'top': float(top),
            'parts': {style: [float(x) for x in three] for style, three in parts.items()}}


def saved_main():
    """保存済みの本実験の生データから、採用した履歴を読み戻す"""
    with open(HERE / 'main' / 'history_raw.csv', encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            if row['kept'] == '1':
                numbers = lambda column: [int(x) for x in row[column].split()]
                five, told, start = numbers('five'), numbers('told'), {rule: Searcher(rule) for rule in RULES}
                for p, q in zip(five, told):
                    for searcher in start.values():
                        searcher.observe(p, q)
                yield {'proposals': row['proposals'], 'five': five, 'told': told, 'start': start,
                       'left': {rule: (int(row[f'{rule}_circuits_left']), int(row[f'{rule}_patterns_left'])) for rule in RULES},
                       'ways': {(rule, style): {'arrived_at': int(row[f'{rule}_{style}_arrived_at']), 'left_before': numbers(f'{rule}_{style}_left_before')} for rule, style in WAYS}}


def one_seed(seeds):
    return [brief(h) for h in histories(*seeds) if h['kept']]


# ------------------------------------------------------------ 表
def won(x, way, last):
    return int(0 < x['at'][way] <= last)


def pct(values):
    return round(100 * math.fsum(values) / len(values), 4)


def of(rows, kind):
    return [x for x in rows if x['proposals'] == kind]


def looks_rows(rows):
    for kind in KINDS:
        for which in ('all', 'left_has_two_or_more_patterns'):
            for left, right in SIX_PAIRS:
                group = [x for x in of(rows, kind) if which == 'all' or x['patterns'][left[0]] >= 2]
                for last in (6, 7, 8):
                    a, b = ([won(x, way, last) for x in group] for way in (left, right))
                    yield [kind, which, name(left), name(right), last, len(group), pct(a), pct(b), *difference([i - j for i, j in zip(a, b)])]


def change_rows(source, rows):
    for kind in KINDS:
        for last in (6, 8):
            gains = [[won(x, (rule, 'wiring_far'), last) - won(x, (rule, 'any'), last) for rule in RULES] for x in of(rows, kind)]
            yield [source, kind, last, len(gains), pct([m for m, _ in gains]), pct([r for _, r in gains]), *difference([m - r for m, r in gains])]


def seeds_rows(label, rows, pairs, lasts):
    for kind in KINDS:
        for last in lasts:
            for left, right in pairs:
                d = [won(x, left, last) - won(x, right, last) for x in of(rows, kind)]
                yield [label, kind, last, name(left), name(right), d.count(1), d.count(-1), len(d), *difference(d)]


def after_a_miss_rows(source, rows):
    for kind in KINDS:
        for way in WAYS:
            missed = [x for x in of(rows, kind) if x['at'][way] != 6]
            yield [source, kind, name(way), len(missed), round(math.fsum(x['before_7'][way] for x in missed) / len(missed), 4), pct([x['at'][way] == 7 for x in missed]), pct([x['at'][way] in (7, 8) for x in missed])]


def both_missed_rows(source, rows):
    for kind in KINDS:
        for former, latter in MISS_PAIRS:
            ways = ('replay', former), ('replay', latter)
            both = [x for x in of(rows, kind) if all(x['at'][way] != 6 for way in ways)]
            yield [source, kind, name(ways[0]), name(ways[1]), len(both), *(round(math.fsum(x['before_7'][way] for x in both) / len(both), 4) for way in ways),
                   *(pct([x['at'][way] == 7 for x in both]) for way in ways), *difference([(x['at'][ways[1]] == 7) - (x['at'][ways[0]] == 7) for x in both])]


def first_look_rows(source, rows):
    for kind in KINDS:
        group = of(rows, kind)
        for way in WAYS:
            expected, actual = [x['hit'][way] for x in group], [won(x, way, 6) for x in group]
            gap = math.fsum(a - e for a, e in zip(actual, expected)) / math.sqrt(math.fsum(e * (1 - e) for e in expected))
            against_any = difference([x['hit'][way] - x['hit'][way[0], 'any'] for x in group]) if way[1] != 'any' else ['', '', '']
            yield [source, kind, name(way), len(group), pct(expected), pct(actual), round(gap, 4), pct([x['possible'][way] for x in group]), *against_any]
        yield [source, kind, 'most_likely_pattern', len(group), pct([x['top'] for x in group]), '', '', '', '', '', '']


def parts_rows(source, rows):
    for kind in KINDS:
        for style in STYLES[1:]:
            for k, part in enumerate(('total', 'avoiding_circuits_ruled_out_by_replay', 'choice_among_circuits_still_possible')):
                yield [source, kind, f'match/{style}', part, len(of(rows, kind)), *difference([x['parts'][style][k] for x in of(rows, kind)])]


def main():
    began, out = time.time(), HERE / 'supplement'
    processes = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    log = [f'python {platform.python_version()} ({platform.system()} {platform.machine()})', f'python3.12 run_supplement.py {processes}',
           f'主シードの履歴を読んだファイル: main/history_raw.csv  SHA-256 {digest(HERE / "main" / "history_raw.csv")}']
    out.mkdir(exist_ok=True)
    first = [brief(h) for h in saved_main()]
    with Pool(processes) as pool:
        each = pool.map(one_seed, EXTRA_SEEDS, chunksize=1)
    pooled = [x for rows in each for x in rows]
    sources = ('main seed', first), ('ten extra seeds', pooled)
    both = lambda table: [row for source, rows in sources for row in table(source, rows)]
    write_csv(out / 'supplement_looks.csv', 'proposals histories_used left right by_look histories left_pct right_pct mean_difference_points'.split() + CI, looks_rows(first))
    write_csv(out / 'supplement_change.csv', 'source proposals by_look histories gain_under_match_points gain_under_replay_points reduction_points'.split() + CI, both(change_rows))
    write_csv(out / 'supplement_seeds.csv', 'seeds proposals by_look left right left_only right_only histories mean_difference_points'.split() + CI,
              [row for (a, b), rows in zip(EXTRA_SEEDS, each) for row in seeds_rows(f'{a}/{b}', rows, MAIN_PAIRS, (8,))] + list(seeds_rows('all ten', pooled, SIX_PAIRS, (6, 8))))
    write_csv(out / 'supplement_after_a_miss.csv', 'source proposals way missed_at_look_6 circuits_left_before_look_7 look_7_pct by_look_8_pct'.split(), both(after_a_miss_rows))
    write_csv(out / 'supplement_both_missed.csv', 'source proposals former latter both_missed_at_look_6 former_circuits_left latter_circuits_left former_look_7_pct latter_look_7_pct latter_minus_former_points'.split() + CI, both(both_missed_rows))
    write_csv(out / 'supplement_first_look.csv', 'source proposals way histories expected_pct actual_pct actual_minus_expected_in_standard_errors chooses_circuit_left_under_replay_pct expected_minus_any_points'.split() + CI, both(first_look_rows))
    write_csv(out / 'supplement_parts.csv', 'source proposals way part histories points'.split() + CI, both(parts_rows))
    log += [f'主シードの採用履歴 {len(first)} 件、追加10組の採用履歴 {len(pooled)} 件', f'確率の合計が1、h0 = c0 × a、h - h0 の分解は、{len(first) + len(pooled)} 件すべてで分数のまま成り立った']
    log += [f'{digest(path)}  supplement/{path.name}' for path in sorted(out.glob('*.csv'))]
    log.append(f'かかった時間 {time.time() - began:.0f} 秒')
    (out / 'run_log.txt').write_text('\n'.join(log) + '\n', encoding='utf-8')
    print('\n'.join(log))


if __name__ == '__main__':
    main()
