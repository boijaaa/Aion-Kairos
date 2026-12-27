"""results/ から wishes.png を描く。matplotlib と日本語フォントを使う。"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

HERE = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': ['Noto Sans CJK JP', 'Yu Gothic', 'Hiragino Sans', 'IPAexGothic'], 'font.size': 10, 'axes.titlesize': 11, 'axes.titlelocation': 'left', 'axes.labelsize': 11,
                     'xtick.labelsize': 9, 'ytick.labelsize': 9, 'legend.frameon': False, 'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 220, 'savefig.bbox': 'tight'})
INK, BLUE, ORANGE, PALE, GREY = '#222222', '#1F5FA8', '#C2571A', '#DDDDDD', '#6B6B6B'
ROWS = {}
for name in ('groups', 'followup'):
    with (HERE / 'results' / f'{name}.csv').open(encoding='utf-8', newline='') as f:
        ROWS.update({(r['part'], r['group'], r['people'], r['silent'], r['when_not_split']): r for r in csv.DictReader(f)})


def value(column, part, group, people, silent='no', ask='open'):
    return float(ROWS[part, group, str(people), silent, ask][column])


SAME, ONE, LAST, SOME, EVEN = 'A same wish', 'B one above', 'F one above, choosing last', 'C some above', 'G most even split'
BARS = [('「正しくありたい」同士', SAME, 'right', 'no'), ('「優れていたい」対「正しくありたい」', ONE, 'above + right', 'no'), ('いつも、あとから選べる場合', LAST, 'above + right', 'no'),
        ('「優れていたい」同士', SAME, 'above', 'no'), ('「優れていたい」対「負けたくない」', ONE, 'above + unbeaten', 'no'), ('自分の答えを黙っている場合', ONE, 'above + unbeaten', 'yes'),
        ('「負けたくない」同士', SAME, 'unbeaten', 'no')]
fig, (a, b) = plt.subplots(2, 1, figsize=(6, 9), layout='constrained')
for y, (_, part, group, silent) in enumerate(BARS):
    won, lost = (value(c, part, group, 2, silent) for c in ('first_top_pct', 'first_beaten_pct'))
    a.barh(y, won, color=BLUE, height=.68)
    a.barh(y, 100 - won - lost, left=won, color=PALE, height=.68)
    if lost > 0:
        a.barh(y, lost, left=100 - lost, color='white', edgecolor=ORANGE, hatch='////', height=.68, lw=1)
        a.text(100 - lost / 2, y, f'{lost:.0f}', ha='center', va='center', color=INK, bbox=dict(fc='white', ec='none', pad=.8))
        a.text(won / 2, y, f'{won:.0f}', ha='center', va='center', color='white')
a.set(xlim=(0, 100), xlabel='正解が決まるまでの回の割合(%)')
a.set_yticks(range(len(BARS)), [bar[0] for bar in BARS])
a.invert_yaxis()
a.tick_params(axis='y', length=0)
a.legend(handles=[Patch(color=BLUE, label='左の人が優れている'), Patch(color=PALE, label='同点'), Patch(fc='white', ec=ORANGE, hatch='////', label='左の人が負けている')],
         loc='upper center', bbox_to_anchor=(.15, -.2), ncols=3, columnspacing=1.2, handlelength=1.4)
a.set_title('優れていたい人は、優れる回も、負ける回も増える(2人)', x=-.72)

count = range(6)
for part, others, style, face, colour, label in ((SOME, 'unbeaten', 'o-', ORANGE, ORANGE, 'ほかは「負けたくない」。割れている所を無作為に聞く'), (SOME, 'right', 's-', BLUE, BLUE, 'ほかは「正しくありたい」。割れている所を無作為に聞く'),
                                                 (EVEN, 'right', '^--', 'white', BLUE, 'ほかは「正しくありたい」。いちばん割れている所を聞く')):
    b.plot(count, [value('questions', part, f'{k} above + {others}', 5) for k in count], style, color=colour, mfc=face, label=label)
b.plot([0], [value('questions', SAME, 'right', 5, ask='careful')], 'D', color=INK, ls='none', label='全員「正しくありたい」。不確かな所を選んで聞く')
b.axhline(float(ROWS['reference', 'question chosen without anyone: planner', '', 'no', 'planner']['questions']), color=GREY, lw=1.2, ls=':', label='人の答えを使わず、候補をいちばん半分に分ける所を聞く')
b.set(xlim=(-.3, 5.3), ylim=(7.6, 10.05), xticks=count, xlabel='5人のうち「優れていたい」人の数', ylabel='正解が決まるまでの質問の数')
b.yaxis.grid(True, color='#EEEEEE')
b.set_axisbelow(True)
b.legend(loc='upper center', bbox_to_anchor=(.15, -.2), handlelength=2.4)
b.set_title('1人混ざるだけで、質問が減る(5人)', x=-.72)
fig.savefig(HERE / 'wishes.png')
