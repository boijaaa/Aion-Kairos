"""Draw order.png from results/. Needs matplotlib and a Japanese font."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': ['Noto Sans CJK JP', 'Yu Gothic', 'Hiragino Sans', 'IPAexGothic'], 'font.size': 11, 'axes.titlesize': 11, 'legend.fontsize': 10,
                     'xtick.labelsize': 9, 'ytick.labelsize': 9, 'axes.titlelocation': 'left', 'axes.spines.top': False, 'axes.spines.right': False,
                     'legend.frameon': False, 'savefig.dpi': 220, 'savefig.bbox': 'tight'})


def table(name):
    with (HERE / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


COURSE, BORROWED = table('course'), table('borrowed')
STEPS = [r['speaker'].replace('start', '始') for r in COURSE[:20]]
HANDS = [i for i, x in enumerate(STEPS) if x in 'AB' and x != 'AB']
FOCUS, GREY = '#C2451E', '#6B6B6B'


def column(condition, key):
    return [float(r[key]) for r in COURSE if r['condition'] == condition]


def two(ax, key, title, top=106):
    ax.plot(column('own/stay', key), color=GREY, ls=(0, (4, 2)), marker='o', ms=3.2, lw=1.4, label='そのまま続ける')
    ax.plot(column('own/reopen', key), color=FOCUS, marker='s', ms=3.6, lw=2, label='ABの直後に1回開く')
    ax.set_title(title)
    ax.set_ylim(-.06 * top if top > 10 else 0, top)


fig, ax = plt.subplots(4, 1, figsize=(4.6, 8.2), sharex=True, gridspec_kw=dict(height_ratios=[1.7, 1, 1, 1], hspace=.42))
for a in ax:
    for i, x in enumerate(STEPS):
        if x == 'AB':
            a.axvspan(i - .5, i + .5, color='#F0E6D2', lw=0, zorder=0)
two(ax[0], 'both_wrong', '二人とも間違っている所(32問中。食い違わないので見えない)', 6.6)
ax[0].set_yticks([0, 2, 4, 6])
ax[0].legend(loc='upper right')
ax[0].text(7, 5.42, 'ABで増える', ha='center', fontsize=10)
ax[0].annotate('直後のBの一手で\nいちばん減る', xy=(7.9, 3.42), xytext=(3.3, 1), ha='center', fontsize=10, arrowprops=dict(arrowstyle='-', color=GREY, lw=.9))
two(ax[1], 'shared_errors_known_to_one_pct', 'structure:最初どちらの頭にもなかった正解が出た割合(%)')
ax[2].plot(HANDS, [0] * 6 + [100] * 6 + [100, 100, 0, 0], ls='none', marker='o', ms=5.5, mfc='white', mec=GREY, mew=1.2, label='入れ替わる場合の予想')
ax[2].plot(HANDS, [float(r['partner_kind_pct']) for r in BORROWED if r['condition'] == 'free/reopen'], ls='none', marker='s', ms=4, color=FOCUS, label='実際(強制なし)')
ax[2].set_title('operators:相手の聞き方を使った手の割合(%)')
ax[2].set_ylim(-10, 110)
ax[2].legend(loc='center left', bbox_to_anchor=(0, .55), handletextpad=.3)
two(ax[3], 'answers_differ_pct', 'branches:二人の答えが食い違っている割合(%)')
for a in ax[1:]:
    a.set_yticks([0, 50, 100])
ax[3].set_xticks(range(20), STEPS)
ax[3].set_xlim(-.6, 19.6)
ax[3].set_xlabel('話す順番(色つきの列はAB)')
fig.savefig(HERE / 'order.png')
