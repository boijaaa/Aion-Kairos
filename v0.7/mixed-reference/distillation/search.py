"""探す側と指摘する側を分けて書いた、1つの履歴の進め方(手順書の第2節から第4節)。"""
import csv
import math
import random

from world import ANSWERS, APART, EDITS, N, pointable

KINDS = ('alike', 'scattered')                                     # 似た案、ばらばらの案
RULES = ('match', 'replay')
STYLES = ('any', 'near', 'far', 'wiring_far')
WAYS = [(rule, style) for rule in RULES for style in STYLES]
LOOKS = (6, 7, 8)
MAIN_PAIRS = [(('replay', 'any'), ('match', 'any')),
              (('replay', 'wiring_far'), ('replay', 'any')),       # 主比較
              (('match', 'wiring_far'), ('match', 'any')),
              (('replay', 'near'), ('replay', 'far'))]


class Pointer:
    """正解を知っている側。返すのは、当たりかどうかと、指摘し得る箇所だけ。"""

    def __init__(self, target):
        self._target = target

    def accepts(self, proposal):
        return ANSWERS[proposal] == ANSWERS[self._target]

    def places(self, rejected, told):
        return pointable(rejected, self._target, told)


class Searcher:
    """探す側。渡されるのは、棄却された案と、そのとき指摘された箇所だけ。正解は渡されない。"""

    def __init__(self, rule):
        self.rule, self.left, self.rejected, self.told = rule, list(range(N)), [], []

    def copy(self):
        twin = Searcher(self.rule)
        twin.left, twin.rejected, twin.told = list(self.left), list(self.rejected), list(self.told)
        return twin

    def still_fits(self, circuit, rejected, place):
        if ANSWERS[circuit] == ANSWERS[rejected] or ANSWERS[circuit][place] != ANSWERS[rejected][place]:
            return False
        return self.rule == 'match' or place in pointable(rejected, circuit, self.told)

    def observe(self, rejected, place):
        self.left = [j for j in self.left if self.still_fits(j, rejected, place)]
        self.rejected.append(rejected)
        self.told.append(place)                                    # 判定が済んでから履歴に加える

    def patterns_left(self):
        return len({ANSWERS[j] for j in self.left})

    def leaders(self, style):
        """次に選ぶ対象。同率首位を全部、番号の小さい順に返す。"""
        if style == 'any':
            return self.left
        table, best = {'near': (APART, min), 'far': (APART, max), 'wiring_far': (EDITS, max)}[style]
        totals = [sum(table[p][j] for p in self.rejected) for j in self.left]
        goal = best(totals)
        return [j for j, total in zip(self.left, totals) if total == goal]


def confirm(target, searcher, plain):
    """検証用。候補を更新するたびに呼ぶ。plain は、同じ履歴を見た match。探す側には何も返さない。"""
    if target not in searcher.left or target not in plain.left:
        raise RuntimeError('正解が候補から消えた')
    if not set(searcher.left) <= set(plain.left):
        raise RuntimeError('replay の候補が、同じ履歴の match の候補からはみ出した')


def five_proposals(r, nearby, first, kind):
    five = [first]
    while len(five) < 5:
        used = {ANSWERS[p] for p in five}
        entries = []
        for j in nearby:                                           # 240本の並びのまま、候補1本につき乱数を1個使う
            if ANSWERS[j] not in used:
                distance = APART[first][j] if kind == 'alike' else -min(APART[p][j] for p in five)
                entries.append((distance, r.random(), j))
        five.append(min(entries)[2])
    r.shuffle(five)
    return five


def last_three(target, start, plain, style, numbers):
    """6本目から8本目。start は5案の履歴を見終えた探す側。"""
    pointer, searcher, plain = Pointer(target), start.copy(), plain.copy()
    out = {'looked': [], 'told': [], 'left_before': [], 'arrived_at': 0}
    for look, (u, v) in zip(LOOKS, numbers):
        choices = searcher.leaders(style)
        proposal = choices[int(u * len(choices))]
        out['left_before'].append(len(searcher.left))
        out['looked'].append(proposal)
        if pointer.accepts(proposal):
            out['arrived_at'] = look
            break
        if look < LOOKS[-1]:
            places = pointer.places(proposal, searcher.told)
            place = places[int(v * len(places))]
            searcher.observe(proposal, place)
            plain.observe(proposal, place)
            confirm(target, searcher, plain)
            out['told'].append(place)
    return out


def histories(seed_first=78, seed_later=1227, sets=2500):
    """全履歴を生成順に返す。除外した履歴も kept=False で返す。"""
    r, s = random.Random(seed_first), random.Random(seed_later)
    for number in range(sets):
        target = r.randrange(480)
        centre = r.randrange(480)
        ranked = sorted((APART[centre][j], r.random(), j) for j in range(N))
        nearby = [j for _, _, j in ranked[:240]]
        first = r.choice(nearby)
        for kind in KINDS:
            five = five_proposals(r, nearby, first, kind)
            h = {'set': number, 'proposals': kind, 'target': target, 'centre': centre, 'first': first, 'five': five,
                 'kept': all(ANSWERS[p] != ANSWERS[target] for p in five)}
            if h['kept']:
                pointer, start = Pointer(target), {rule: Searcher(rule) for rule in RULES}
                for p in five:
                    place = r.choice(pointer.places(p, start['match'].told))
                    for searcher in start.values():
                        searcher.observe(p, place)
                    confirm(target, start['replay'], start['match'])
                h['told'] = start['match'].told
                h['left'] = {rule: (len(x.left), x.patterns_left()) for rule, x in start.items()}
                h['numbers'] = [(s.random(), s.random()) for _ in LOOKS]
                h['ways'] = {(rule, style): last_three(target, start[rule], start['match'], style, h['numbers']) for rule, style in WAYS}
                h['start'] = start
            yield h


def reached(way_result, last=8):
    """last 本目までに着いたら1、着かなければ0"""
    return int(0 < way_result['arrived_at'] <= last)


def difference(d):
    """平均差と近似95%信頼区間。ポイント単位、最後に小数第4位まで丸める。標準偏差は n-1 で割る。"""
    n = len(d)
    centre = math.fsum(d) / n
    spread = math.sqrt(math.fsum((x - centre) ** 2 for x in d) / (n - 1))
    half = 1.96 * spread / math.sqrt(n)
    return [round(100 * x, 4) for x in (centre, centre - half, centre + half)]


def write_csv(path, header, rows):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(header)
        out.writerows(rows)
