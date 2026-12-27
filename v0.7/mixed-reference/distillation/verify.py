"""検算。本体の world.py、search.py、run_main.py、run_supplement.py は読み込まない。

    python3.12 verify.py [同時に使うプロセスの数。省略すると2]      記録は verify_log.txt にも残る

本体は、残っている回路を1本ずつ調べて絞る。ここでは480回路の集合を480ビットの整数で持ち、
「棄却案 p で箇所 q と言われ得るのは、正解がどの回路のときか」という集合を先に作って、その共通部分を取る。
指摘し得る箇所も、その集合に正解が入るかどうかから逆に求める。
"""
import csv
import hashlib
import math
import platform
import random
import sys
import time
from itertools import islice, zip_longest
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
KINDS, RULES, STYLES, LOOKS = ('alike', 'scattered'), ('match', 'replay'), ('any', 'near', 'far', 'wiring_far'), (6, 7, 8)
WAYS = [f'{rule}/{style}' for rule in RULES for style in STYLES]
EXTRA_SEEDS = [(1000 + i, 2000 + i) for i in range(1, 11)]
FOUR = [('replay/any', 'match/any'), ('replay/wiring_far', 'replay/any'), ('match/wiring_far', 'match/any'), ('replay/near', 'replay/far')]
SIX = FOUR + [('replay/far', 'replay/any'), ('replay/near', 'replay/any')]
HEADER = 'set,proposals,target,centre,first,five,kept,told,match_circuits_left,match_patterns_left,replay_circuits_left,replay_patterns_left,u6,v6,u7,v7,u8,v8'.split(',')
HEADER += [way.replace('/', '_') + tail for way in WAYS for tail in ('_looked', '_told', '_left_before', '_arrived_at')]

# ============================================================ 回路。番号 = 80×(第1の入力の組) + 8×(第2の入力の組) + (種類3ビット)
TWO_OF = {n: [(a, b) for a in range(n) for b in range(a + 1, n)] for n in (4, 5)}


def unpack(number):
    rest, kinds = divmod(number, 8)
    first, second = divmod(rest, 10)
    return TWO_OF[4][first], TWO_OF[5][second], kinds


def answers(number):
    """AND は小さいほう、OR は大きいほうとして計算する。第2ゲートだけの反転が効くのは、第1ゲートの出力が第3ゲートの種類と違うとき。"""
    (a, b), (c, d), kinds = unpack(number)
    gate = lambda kind, x, y: max(x, y) if kind else min(x, y)
    usual, moved = [], []
    for x in range(16):
        wires = [x >> 3 & 1, x >> 2 & 1, x >> 1 & 1, x & 1]

        def last(g1):
            five = wires + [g1]
            return gate(kinds & 1, g1, gate(kinds >> 1 & 1, five[c], five[d]))
        g1 = gate(kinds >> 2, wires[a], wires[b])
        usual.append(last(g1))
        moved.append(int(g1 != kinds & 1 or last(1 - g1) != last(g1)))
    return usual + moved


def wire_masks(number):
    first, second, kinds = unpack(number)
    return sum(1 << i for i in first), sum(1 << i for i in second), kinds


ALL = (1 << 480) - 1
ROWS = [answers(j) for j in range(480)]
HAS = [[sum(1 << j for j in range(480) if ROWS[j][q] == value) for value in (0, 1)] for q in range(32)]
OPEN = [q for q in range(32) if HAS[q][0] and HAS[q][1]]
FIT = [[HAS[q][ROWS[p][q]] for q in range(32)] for p in range(480)]                       # 問い q で p と同じ答えの回路の集合
CROWD = [[x.bit_count() for x in FIT[p]] for p in range(480)]
ORDER = [sorted(OPEN, key=CROWD[p].__getitem__) for p in range(480)]                       # 同じ答えの回路が少ない順
TWINS = []                                                                                 # 32問とも同じ答えの回路の集合
for p in range(480):
    same = ALL
    for fit in FIT[p]:
        same &= fit
    TWINS.append(same)
BITS = [sum(value << q for q, value in enumerate(row)) for row in ROWS]
GAP = [[(x ^ y).bit_count() for y in BITS] for x in BITS]
MASKS = [wire_masks(j) for j in range(480)]
MADE = [[(x[0] & ~y[0]).bit_count() + (x[1] & ~y[1]).bit_count() + (x[2] ^ y[2]).bit_count() for y in MASKS] for x in MASKS]


# ============================================================ 絞り込み
def sayable(p, told):
    """箇所 q ごとに、「p を棄却して q と言われ得る」のは正解がどの回路のときか、その集合を返す。
    q が未指摘なら、q より少数派の未指摘の箇所では、正解は p と食い違っている。
    q が既出なら、未指摘の箇所では全部食い違い、q より少数派の既出の箇所でも食い違っている。"""
    sets, unsaid = {}, 0
    for already in (False, True):
        lower, level, pending = unsaid, None, 0
        for q in ORDER[p]:
            if (q in told) == already:
                if CROWD[p][q] != level:
                    lower, level, pending = lower | pending, CROWD[p][q], 0
                pending |= FIT[p][q]
                sets[q] = FIT[p][q] & ~lower
        unsaid = lower | pending
    return sets


def places_for(target, sets):
    return sorted(q for q, circuits in sets.items() if circuits >> target & 1)


def members(circuits):
    return [j for j, bit in enumerate(reversed(bin(circuits)[2:])) if bit == '1']


def patterns(circuits):
    return len({TWINS[j] for j in members(circuits)})


def last_three(rule, style, left, five, told, target, numbers):
    table, sign = {'any': (None, 0), 'near': (GAP, 1), 'far': (GAP, -1), 'wiring_far': (MADE, -1)}[style]
    score = {j: sign * sum(table[p][j] for p in five) if table else 0 for j in members(left)}      # 小さいほど先に選ぶ。棄却のたびに足していく
    looked, later, sizes, arrived, leaders = [], [], [], 0, None
    for look, (u, v) in zip(LOOKS, numbers):
        sizes.append(left.bit_count())
        lowest = min(score.values())
        group = [j for j in sorted(score) if score[j] == lowest]
        leaders = leaders or group
        j = group[math.floor(u * len(group))]
        looked.append(j)
        if TWINS[target] >> j & 1:
            arrived = look
            break
        if look < 8:
            sets = sayable(j, set(told + later))
            places = places_for(target, sets)
            q = places[math.floor(v * len(places))]
            left &= (sets[q] if rule == 'replay' else FIT[j][q]) & ~TWINS[j]
            score = {i: x + (sign * table[j][i] if table else 0) for i, x in score.items() if left >> i & 1}
            later.append(q)
    return {'looked': looked, 'told': later, 'left_before': sizes, 'arrived_at': arrived, 'leaders': leaders}


def walk(seed_first, seed_later, sets=2500):
    r, s = random.Random(seed_first), random.Random(seed_later)
    for number in range(sets):
        target = r.randrange(480)
        centre = r.randrange(480)
        noise = [r.random() for _ in range(480)]
        nearby = sorted(range(480), key=lambda j: (GAP[centre][j], noise[j]))[:240]
        first = r.choice(nearby)
        for kind in KINDS:
            five, taken, closest = [first], TWINS[first], {j: GAP[first][j] for j in nearby}
            while len(five) < 5:
                free = [j for j in nearby if not taken >> j & 1]
                noise = {j: r.random() for j in free}
                pick = min(free, key=lambda j: (GAP[first][j] if kind == 'alike' else -closest[j], noise[j]))
                five.append(pick)
                taken |= TWINS[pick]
                closest = {j: min(d, GAP[pick][j]) for j, d in closest.items()}
            r.shuffle(five)
            h = {'set': number, 'proposals': kind, 'target': target, 'centre': centre, 'first': first, 'five': five, 'kept': 1 - (taken >> target & 1)}
            if h['kept']:
                told, left, steps = [], {'match': ALL, 'replay': ALL}, []
                for p in five:
                    sets_by_place = sayable(p, set(told))
                    q = r.choice(places_for(target, sets_by_place))
                    left['match'] &= FIT[p][q] & ~TWINS[p]
                    left['replay'] &= sets_by_place[q] & ~TWINS[p]
                    told.append(q)
                    steps.append(list(sets_by_place.values()))
                if not left['replay'] >> target & 1 or left['replay'] & ~left['match']:
                    raise RuntimeError('検算側で、正解が消えたか、replay の候補が match からはみ出した')
                numbers = [(s.random(), s.random()) for _ in LOOKS]
                h.update(told=told, left=left, steps=steps, numbers=numbers, ways={f'{rule}/{style}': last_three(rule, style, left[rule], five, told, target, numbers) for rule in RULES for style in STYLES})
            yield h


# ============================================================ 1　生データを先頭から比べる
def first_difference(row, h):
    """1行を比べて、最初にずれた所(条件と手)を返す。同じなら None。"""
    listed = lambda values: ' '.join(map(str, values))
    for column in ('set', 'proposals', 'target', 'centre', 'first', 'five', 'kept'):
        mine = listed(h[column]) if column == 'five' else str(h[column])
        if row[column] != mine:
            return '初期案', column, row[column], mine
    if not h['kept']:
        rest = [column for column in HEADER[7:] if row[column] != '']
        return ('除外した行', rest[0], row[rest[0]], '空欄') if rest else None
    said = row['told'].split()
    for step, (saved, mine) in enumerate(zip_longest(said, map(str, h['told'])), 1):
        if saved != mine:
            return '初期案', f'{step}案目の指摘', saved, mine
    for rule in RULES:
        for column, mine in ((f'{rule}_circuits_left', h['left'][rule].bit_count()), (f'{rule}_patterns_left', patterns(h['left'][rule]))):
            if row[column] != str(mine):
                return rule, f'5案後の {column}', row[column], str(mine)
    for look, pair in zip(LOOKS, h['numbers']):
        for letter, x in zip('uv', pair):
            if row[f'{letter}{look}'] != repr(x):
                return '乱数', f'{letter}{look}', row[f'{letter}{look}'], repr(x)
    for way, mine in h['ways'].items():
        columns = [(tail, row[way.replace('/', '_') + '_' + tail].split(), list(map(str, mine[tail]))) for tail in ('left_before', 'looked', 'told')]
        for i, look in enumerate(LOOKS):
            for tail, saved, own in columns:
                a, b = (x[i] if i < len(x) else None for x in (saved, own))
                if a != b:
                    return way, f'{look}本目の {tail}', a, b
        if row[way.replace('/', '_') + '_arrived_at'] != str(mine['arrived_at']):
            return way, '到達した手', row[way.replace('/', '_') + '_arrived_at'], str(mine['arrived_at'])
    return None


def compare_raw(saved, own):
    """先頭から比べ、最初にずれた所で止まる。"""
    seen = {'rows': 0, 'kept': 0, 'looks': 0}
    for row, h in zip_longest(saved, own):
        if row is None or h is None:
            return (seen['rows'], '-', '行数', 'どちらかが足りない', row and row['set'], h and h['set']), seen
        found = first_difference(row, h)
        if found:
            return (h['set'], h['proposals'], *found), seen
        seen['rows'] += 1
        seen['kept'] += h['kept']
        seen['looks'] += sum(len(x['looked']) for x in h['ways'].values()) if h['kept'] else 0
    return None, seen


def can_it_find(saved, own):
    """わざと1か所ずらした生データを渡して、その場所を言い当てられるかを見る。"""
    rows, own = saved[:200], own[:200]
    index = lambda way, looks: next(i for i, h in enumerate(own) if i > 20 and h['kept'] and len(h['ways'][way]['looked']) >= looks)

    def shift(column, position, by):
        def change(row):
            values = row[column].split()
            values[position] = str(int(values[position]) + by)
            row[column] = ' '.join(values)
        return change
    kept = index('match/any', 1)
    trials = [(kept, shift('told', 2, 1), '初期案', '3案目の指摘'), (kept, shift('replay_circuits_left', 0, -1), 'replay', '5案後の replay_circuits_left'),
              (index('match/far', 3), shift('match_far_looked', 2, 1), 'match/far', '8本目の looked'), (index('replay/near', 2), shift('replay_near_told', 0, 1), 'replay/near', '6本目の told'),
              (index('match/any', 2), shift('match_any_left_before', 1, 1), 'match/any', '7本目の left_before'), (index('replay/wiring_far', 1), shift('replay_wiring_far_arrived_at', 0, 1), 'replay/wiring_far', '到達した手')]
    right = 0
    for at, change, condition, place in trials:
        spoiled = [dict(row) for row in rows]
        change(spoiled[at])
        found, _ = compare_raw(spoiled, own)
        right += found is not None and found[:4] == (own[at]['set'], own[at]['proposals'], condition, place)
    return right, len(trials)


# ============================================================ 2　表を別の式で作り直す
def summary(values):
    """平均と近似95%区間(ポイント)。偏差からではなく、和と二乗和から求める。"""
    n, total, squares = len(values), math.fsum(values), math.fsum(x * x for x in values)
    half = 1.96 * math.sqrt((squares - total * total / n) / (n - 1) / n)
    return [100 * total / n, 100 * (total / n - half), 100 * (total / n + half)]


def rate(values):
    return 100 * math.fsum(values) / len(values)


def digest(h):
    """補足の表に要る分。6本目の確率は、正解が t だったときにこの指摘が出る確率を t ごとに掛け合わせて求める。"""
    could = members(h['left']['replay'])
    weight = {t: 1 / math.prod(sum(circuits >> t & 1 for circuits in step) for step in h['steps']) for t in could}
    total = math.fsum(weight.values())
    chance = {t: math.fsum(weight[i] for i in could if TWINS[t] >> i & 1) / total for t in could}
    mean = lambda values: math.fsum(values) / len(values)
    return {'kind': h['proposals'], 'patterns': {rule: patterns(h['left'][rule]) for rule in RULES}, 'at': {way: x['arrived_at'] for way, x in h['ways'].items()},
            'before_7': {way: x['left_before'][1] if len(x['left_before']) > 1 else None for way, x in h['ways'].items()},
            'hit': {way: mean([chance.get(j, 0) for j in x['leaders']]) for way, x in h['ways'].items()},
            'inside': {way: mean([j in weight for j in x['leaders']]) for way, x in h['ways'].items()}, 'top': max(chance.values())}


def digests(seeds):
    return [digest(h) for h in walk(*seeds) if h['kept']]


def expected_tables(first, each):
    """表の名前 → {行の見出し: [数字, …]}"""
    by, pooled = (lambda x, way, last: int(6 <= x['at'][way] <= last)), [x for rows in each for x in rows]
    minus = lambda rows, a, b, last: [by(x, a, last) - by(x, b, last) for x in rows]
    sides = lambda d: [sum(x > 0 for x in d), sum(x < 0 for x in d), len(d)]
    t = {name: {} for name in ('looks', 'change', 'seeds', 'after_a_miss', 'both_missed', 'first_look', 'parts')}
    for kind in KINDS:
        rows = [x for x in first if x['kind'] == kind]
        for a, b in SIX:
            for which, group in (('all', rows), ('left_has_two_or_more_patterns', [x for x in rows if x['patterns'][a.split('/')[0]] > 1])):
                for last in LOOKS:
                    t['looks'][kind, which, a, b, str(last)] = [len(group), rate([by(x, a, last) for x in group]), rate([by(x, b, last) for x in group]), *summary(minus(group, a, b, last))]
        for label, rows, pairs, lasts in [(f'{a}/{b}', x, FOUR, (8,)) for (a, b), x in zip(EXTRA_SEEDS, each)] + [('all ten', pooled, SIX, (6, 8))]:
            for a, b in pairs:
                for last in lasts:
                    d = minus([x for x in rows if x['kind'] == kind], a, b, last)
                    t['seeds'][label, kind, str(last), a, b] = [*sides(d), *summary(d)]
        for source, rows in (('main seed', first), ('ten extra seeds', pooled)):
            rows = [x for x in rows if x['kind'] == kind]
            for last in (6, 8):
                m, r = (minus(rows, f'{rule}/wiring_far', f'{rule}/any', last) for rule in RULES)
                t['change'][source, kind, str(last)] = [len(rows), rate(m), rate(r), *summary([x - y for x, y in zip(m, r)])]
            for way in WAYS:
                missed = [x for x in rows if x['at'][way] in (0, 7, 8)]
                t['after_a_miss'][source, kind, way] = [len(missed), rate([x['before_7'][way] for x in missed]) / 100, rate([x['at'][way] == 7 for x in missed]), rate([x['at'][way] != 0 for x in missed])]
                own, base = [x['hit'][way] for x in rows], [x['hit'][way.split('/')[0] + '/any'] for x in rows]
                actual = [by(x, way, 6) for x in rows]
                t['first_look'][source, kind, way] = [len(rows), rate(own), rate(actual), (sum(actual) - math.fsum(own)) / math.sqrt(math.fsum(p - p * p for p in own)), rate([x['inside'][way] for x in rows]),
                                                      *(['', '', ''] if way.endswith('/any') else summary([p - q for p, q in zip(own, base)]))]
            t['first_look'][source, kind, 'most_likely_pattern'] = [len(rows), rate([x['top'] for x in rows]), '', '', '', '', '', '']
            for x, y in (('near', 'far'), ('any', 'far'), ('any', 'near'), ('any', 'wiring_far')):
                x, y = 'replay/' + x, 'replay/' + y
                both = [h for h in rows if 6 not in (h['at'][x], h['at'][y])]
                t['both_missed'][source, kind, x, y] = [len(both), *(rate([h['before_7'][way] for h in both]) / 100 for way in (x, y)), *(rate([h['at'][way] == 7 for h in both]) for way in (x, y)),
                                                        *summary([(h['at'][y] == 7) - (h['at'][x] == 7) for h in both])]
            for style in STYLES[1:]:
                h, c, h0, c0, a = ([x[k][way] for x in rows] for k, way in (('hit', f'match/{style}'), ('inside', f'match/{style}'), ('hit', 'match/any'), ('inside', 'match/any'), ('hit', 'replay/any')))
                for part, d in (('total', [i - j for i, j in zip(h, h0)]), ('avoiding_circuits_ruled_out_by_replay', [(i - j) * k for i, j, k in zip(c, c0, a)]), ('choice_among_circuits_still_possible', [i - j * k for i, j, k in zip(h, c, a)])):
                    t['parts'][source, kind, f'match/{style}', part] = [len(rows), *summary(d)]
    return t


def main_tables(saved):
    """生データの文字だけから、本実験の集計2表を作り直す。"""
    kept = [row for row in saved if row['kept'] == '1']
    won = lambda row, way: row[way.replace('/', '_') + '_arrived_at'] in ('6', '7', '8')
    results, pairs = {}, {}
    for kind in KINDS:
        rows = [row for row in kept if row['proposals'] == kind]
        for rule in RULES:
            counts = {'one_pattern_after_five': sum(row[f'{rule}_patterns_left'] == '1' for row in rows), **{f'{style}_by_look_8': sum(won(row, f'{rule}/{style}') for row in rows) for style in STYLES}}
            results.update({(kind, rule, measure): [count, len(rows), 100 * count / len(rows)] for measure, count in counts.items()})
        for a, b in FOUR:
            only = [sum(won(row, x) and not won(row, y) for row in rows) for x, y in ((a, b), (b, a))]
            n, m = len(rows), (only[0] - only[1]) / len(rows)
            half = 1.96 * math.sqrt((sum(only) - n * m * m) / (n - 1) / n)                          # d の二乗和は、左のみと右のみの件数の和
            pairs[kind, a, b] = [*only, n, 100 * m, 100 * (m - half), 100 * (m + half)]
    return results, pairs


def compare_table(path, keys, mine):
    """保存した表と作り直した表を比べる。数字は、小数第4位までの丸めの分だけ違ってよい。"""
    with open(path, encoding='utf-8', newline='') as f:
        rows = list(csv.reader(f))[1:]
    if len(rows) != len(mine) or {tuple(row[:keys]) for row in rows} != set(mine):
        return (path.name, '行の見出しか行数が違う', len(rows), len(mine)), 0
    checked = 0
    for row in rows:
        for column, (saved, own) in enumerate(zip_longest(row[keys:], mine[tuple(row[:keys])]), keys + 1):
            if (saved == '') != (own == '') or saved != '' and abs(float(saved) - own) > 0.0000501:
                return (path.name, ' '.join(row[:keys]) + f' の{column}列目', saved, own), checked
            checked += saved != ''
    return None, checked


def main():
    began, processes, log, wrong = time.time(), int(sys.argv[1]) if len(sys.argv) > 1 else 2, [], 0

    def note(*words):
        log.append(' '.join(map(str, words)))
        print(log[-1], flush=True)
    note(f'python {platform.python_version()} ({platform.system()} {platform.machine()})')
    note(f'python3.12 verify.py {processes}')
    note(f'回路 {len(ROWS)}、応答列 {len(set(BITS))} 種類、答えが一定でない問い {len(OPEN)}')
    if hashlib.sha256((HERE / '予想.md').read_bytes()).hexdigest() in (HERE / 'main' / 'run_log.txt').read_text(encoding='utf-8'):
        note('予想.md は、本実験を始めた時点の記録と同じ')
    else:
        wrong += 1
        note('予想.md が、本実験を始めた時点の記録と違う')

    with open(HERE / 'main' / 'history_raw.csv', encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f)
        saved = list(reader)
    if reader.fieldnames != HEADER:
        wrong += 1
        note('生データの見出しが手順書と違う')
    found, seen = compare_raw(saved, walk(78, 1227))
    wrong += found is not None
    note(f"生データ: {seen['rows']} 行を作り直して比べた。採用 {seen['kept']} 件 × 8通り、提案 {seen['looks']} 本の回路番号・指摘・候補数・到達手")
    note('  最初にずれた所(組、初期案、条件、手、保存、検算):' if found else '  不一致なし', *(found or ()))
    right, trials = can_it_find(saved, list(islice(walk(78, 1227), 200)))
    wrong += right != trials
    note(f'わざと1か所ずらした生データ {trials} 通りのうち、ずらした組・条件・手を言い当てたもの: {right}')

    results, pairs = main_tables(saved)
    with Pool(processes) as pool:
        first, *each = pool.map(digests, [(78, 1227)] + EXTRA_SEEDS, chunksize=1)
    tables = expected_tables(first, each)
    files = [('main/history_results.csv', 3, results), ('main/history_pairs.csv', 3, pairs), ('supplement/supplement_looks.csv', 5, tables['looks']), ('supplement/supplement_change.csv', 3, tables['change']),
             ('supplement/supplement_seeds.csv', 5, tables['seeds']), ('supplement/supplement_after_a_miss.csv', 3, tables['after_a_miss']), ('supplement/supplement_both_missed.csv', 4, tables['both_missed']),
             ('supplement/supplement_first_look.csv', 3, tables['first_look']), ('supplement/supplement_parts.csv', 4, tables['parts'])]
    for path, keys, mine in files:
        found, checked = compare_table(HERE / path, keys, mine)
        wrong += found is not None
        note(f'{path}: {len(mine)} 行、数字 {checked} 個', '最初にずれた所:' if found else '不一致なし', *(found or ()))
    gaps = [abs(x[3]) for key, x in tables['first_look'].items() if x[3] != '']
    note(f'6本目の成功確率(期待値)と実際の到達率のずれ: {len(gaps)} 通りで最大 {max(gaps):.2f} 標準誤差')
    note(f'不一致の合計: {wrong}')
    note(f'かかった時間 {time.time() - began:.0f} 秒')
    (HERE / 'verify_log.txt').write_text('\n'.join(log) + '\n', encoding='utf-8')
    raise SystemExit(1 if wrong else 0)


if __name__ == '__main__':
    main()
