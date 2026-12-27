"""Draw align.png from results/conditions.csv and results/course.csv. Needs matplotlib and a Japanese font."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': ['Noto Sans CJK JP', 'Yu Gothic', 'Hiragino Sans', 'IPAexGothic'], 'font.size': 11, 'axes.titlesize': 13, 'axes.titlelocation': 'left',
                     'axes.labelsize': 12, 'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 220, 'savefig.bbox': 'tight'})
RED, BLUE, GREY, GOLD, DARK = '#C4391D', '#2A5CAA', '#6B6B6B', '#E3A72F', '#3A3A3A'
ORDER = [('ab+2', '直列\n(AB)', RED), ('ab_reopen+2', '直列+\n開き直す', BLUE), ('question', '普通の\n質問', GREY), ('together', '並列\n(一緒に聞く)', GOLD)]


def table(name):
    with (HERE / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


left = {r['condition']: float(r['errors_left_pct']) for r in table('conditions')}
# one time line for all: hands 1-6, the first middle (question, AB), hands 7-12, the second middle, hands 13-16, the last AB
place = {'start': 0, 'middle 1 question': 7, 'middle 1 AB': 8, 'middle 2 question': 15, 'middle 2 AB': 16, 'last AB': 21}
place.update({f'hand {i}': i + 2 * (i > 6) + 2 * (i > 12) for i in range(1, 17)})
course = {}
for r in table('course'):
    course.setdefault(r['condition'], {})[place[r['what']]] = float(r['both_wrong'])
line = {k: [v[max(i for i in v if i <= x)] for x in range(22)] for k, v in course.items()}

fig, (a, b) = plt.subplots(2, 1, figsize=(4.56, 8.3), layout='constrained', gridspec_kw=dict(height_ratios=[1, 1.35]))
fig.get_layout_engine().set(h_pad=.09)
for i, (k, _, color) in enumerate(ORDER):
    for d, swap in ((-.2, ''), (.2, '/swap')):
        v = left[k + swap]
        a.bar(i + d, v, .36, color='white' if swap else color, edgecolor=color, linewidth=1.4, hatch='////' if swap else '')
        a.text(i + d, v + .18, f'{v:.1f}', ha='center', size=12)
a.set_xticks(range(4), [x[1] for x in ORDER])
a.set(title='間違いが残って終わった割合', ylabel='%(質問はどれも18回)', ylim=(0, 11.9), yticks=(0, 5, 10))
a.text(3.42, 10.9, '塗り: 入れ替えない  斜線: 入れ替える', ha='right', color=GREY)
for x in (7, 15):
    b.axvspan(x - .5, x + 1.5, color='#EFECE6', lw=0, zorder=0)
b.plot(line['together'], color=GOLD, lw=6, solid_capstyle='round', zorder=2)
b.plot(line['question'], color=DARK, lw=1.8, ls='--', zorder=3)
b.plot(line['ab+2'], color=RED, lw=2.3, marker='o', ms=4, zorder=4)
b.plot(line['ab_reopen+2'], color=BLUE, lw=2.3, marker='s', ms=4, zorder=5)
b.plot([16.95, 17], [2.06, .52], color=BLUE, lw=.9)
b.plot([2.7, 8.7], [1.72, 2.84], color=GREY, lw=.9)
for x, y, s, color, size in ((9.4, 4.12, '直列', RED, 13), (13.7, 2.12, '直列+開き直す', BLUE, 12), (.6, 1.45, '並列', '#8A6100', 12), (.6, .5, '普通の質問(点線)', DARK, 12)):
    b.text(x, y, s, color=color, size=size)
b.set(title='二人とも間違えている所の数', ylabel='32問中', xlabel='1手ごとの経過', ylim=(0, 6.3), xlim=(-.9, 21.9))
b.set_xticks([.6, 7.5, 15.5, 20.6], ['はじめ', '途中1', '途中2', '最後'])
for q in (a, b):
    q.tick_params(axis='x', length=0)
    q.grid(axis='y', color='#E6E6E6', lw=.7)
    q.set_axisbelow(True)
fig.savefig(HERE / 'align.png')
