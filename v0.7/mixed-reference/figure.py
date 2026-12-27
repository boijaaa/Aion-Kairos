"""Draw keep.png from results/. Needs matplotlib and a Japanese font."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': ['Noto Sans CJK JP', 'Yu Gothic', 'Hiragino Sans', 'IPAexGothic'], 'font.size': 11, 'axes.titlesize': 13, 'axes.titlelocation': 'left',
                     'axes.labelsize': 12, 'legend.frameon': False, 'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 220, 'savefig.bbox': 'tight'})
RED, BLUE, GREY, PALE, INK = '#C4391D', '#2A5CAA', '#6B6B6B', '#C9C4BB', '#1A1A1A'


def table(name):
    with (HERE / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


Z = {(r['version'], r['proposals'], r['told'], r['next'], r['target']): float(r['reached_pct']) for r in table('outcomes')}
NEXT = ('like the rejected', 'any', 'unlike the rejected')
START = {'none': ('案なし', (0, (4, 1.8)), 's'), 'alike': ('似た5本', '-', 'o'), 'scattered': ('ばらばら5本', '-', '^')}
WAY = {'make': ('next look by wiring', 'fits', 'rarest told, unlike'), 'all': ('main', 'fits', 'unlike the rejected'), 'rare': ('main', 'fits', 'rarest told, unlike'), 'old': ('main', 'wrong', 'any')}
MARK = {'all': dict(marker='o', ms=7.5, mfc='white', mec=RED, mew=1.7), 'rare': dict(marker='o', ms=7.5, mfc='#E9A08C', mec=RED, mew=1.4), 'make': dict(marker='D', ms=7.5, color=RED)}


def z(way, start, target='all'):
    version, told, after = WAY[way]
    return Z[version, start, told, after, target]


fig = plt.figure(figsize=(4.56, 12.6))
a, b, c = fig.add_axes([.125, .672, .86, .252]), fig.add_axes([.265, .408, .715, .115]), fig.add_axes([.265, .045, .715, .265])
white = dict(fc='white', ec='none', pad=.8)
for told, col in (('wrong', BLUE), ('fits', RED)):
    for st, (_, ls, mk) in START.items():
        a.plot(range(3), [Z['main', st, told, x, 'all'] for x in NEXT], color=col, ls=ls, lw=2, marker=mk, ms=6.5, mfc='white' if st == 'none' else col, mew=1.6, zorder=3)
a.set(xlim=(-.24, 2.42), ylim=(-8, 115), yticks=range(0, 101, 25), xlabel='ネットで次に見るもの(蹴ったものとくらべて)', ylabel='8本見て着いた割合(%)')
a.set_xticks(range(3), ['似たもの', '気にしない', '似ていないもの'], fontsize=12)
a.text(-.17, 107.3, '違う所を言う', color=BLUE, size=13, va='center', bbox=white, zorder=2.5)
a.text(-.17, -.6, '合っている所を残す', color=RED, size=13, va='center', bbox=white, zorder=2.5)
a.plot(2, 27.6, 'o', ms=23, mfc='none', mec=RED, mew=1.6, zorder=4)
a.text(2.38, 11, 'ほかを全部替える', color=RED, size=12, ha='right', va='center')
a.text(.98, 76.5, '1つ目の実験', color=BLUE, size=12, ha='right', va='center')
fig.text(.006, .985, '残す所(言う所)が無作為のとき', size=13, va='center')
fig.legend([plt.Line2D([], [], color=GREY, ls=ls, lw=2, marker=mk, ms=6, mfc='white' if st == 'none' else GREY) for st, (_, ls, mk) in START.items()], [v[0] for v in START.values()],
           loc='center left', bbox_to_anchor=(-.012, .957), ncols=3, handlelength=2, handletextpad=.35, columnspacing=1, borderaxespad=0)
rows = ('alike', 'scattered', 'none')
for y, st in enumerate(rows):
    b.plot([z('all', st), z('make', st)], [y, y], color=PALE, lw=2.4, zorder=2)
    for w, m in MARK.items():
        b.plot(z(w, st), y, ls='', zorder=3, **m)
    b.plot([z('old', st)] * 2, [y - .33, y + .33], color=BLUE, lw=3, zorder=2.5, solid_capstyle='butt')
b.set_ylim(2.6, -.6)
b.set_yticks(range(3), [START[s][0] for s in rows])
fig.text(.006, .594, '残す所と、替えるものを選ぶと', size=13, va='center')
fig.legend([plt.Line2D([], [], ls='', **m) for m in MARK.values()] + [plt.Line2D([], [], marker='|', ls='', ms=12, mew=3, color=BLUE)],
           ['無作為の所・全部替える', '目立つ所・全部替える', '目立つ所・作りを替える', '1つ目の実験'], loc='center left', bbox_to_anchor=(-.012, .554), ncols=2, handletextpad=.1, columnspacing=.8, borderaxespad=0, fontsize=11)
y, ticks = 0, []
for w, head, col in (('make', '目立つ所を残して、作りを替える', RED), ('all', '無作為の所を残して、全部替える', RED), ('old', '1つ目の実験(違う所を言う)', BLUE)):
    c.text(-.36, y, head, transform=c.get_yaxis_transform(), color=col, size=12, fontweight='bold' if w == 'make' else 'normal', va='center', bbox=white, zorder=5)
    for st in ('alike', 'scattered'):
        y += 1
        i, o = z(w, st, 'inside'), z(w, st, 'outside')
        c.plot([i, o], [y, y], color=PALE, lw=2.4, zorder=2)
        c.plot(i, y, 'o', ms=7.5, color=INK, zorder=3)
        c.plot(o, y, 'D', ms=6.6, mfc='white', mec=INK, mew=1.7, zorder=3)
        ticks.append((y, START[st][0]))
    y += 1.35
c.set_ylim(y - .75, -.65)
c.set_yticks(*zip(*ticks))
fig.text(.006, .337, '正解がClaudeの240本の中か外か', size=13, va='center')
fig.legend([plt.Line2D([], [], marker='o', ls='', ms=7.5, color=INK), plt.Line2D([], [], marker='D', ls='', ms=6.6, mfc='white', mec=INK, mew=1.7)], ['中', '外'],
           loc='center left', bbox_to_anchor=(.70, .337), ncols=2, handletextpad=.1, columnspacing=.9, borderaxespad=0)
a.grid(axis='y', color='#E4E1DA', lw=.8)
a.set_axisbelow(True)
for ax in (b, c):
    ax.set(xlim=(-3, 103), xticks=range(0, 101, 25), xlabel='8本見て着いた割合(%)')
    ax.grid(axis='x', color='#E4E1DA', lw=.8)
    ax.set_axisbelow(True)
    ax.spines['left'].set_visible(False)
    ax.tick_params(axis='y', length=0)
fig.savefig(HERE / 'keep.png')
