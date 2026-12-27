"""Draw order.png: where the outcome changes and which J notices, from results/orders.csv. Needs matplotlib and a Japanese font."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch

HERE = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': ['Noto Sans CJK JP', 'Yu Gothic', 'Hiragino Sans', 'IPAexGothic'], 'savefig.dpi': 220, 'savefig.bbox': 'tight'})
FOCUS, GREY = '#C2451E', '#6B6B6B'
with (HERE / 'results' / 'orders.csv').open(encoding='utf-8', newline='') as f:
    ROWS = {r['order']: r for r in csv.DictReader(f) if r['b_picks'] == 'untried' and r['situation_kind'] == 'double'}


def cell(ax, x, y, symbol, hot):
    if symbol == 'J':
        ax.add_patch(Circle((x, y), .4, fc='white', ec=FOCUS if hot else GREY, lw=2.2 if hot else 1.2, ls='-' if hot else (0, (2, 1.5))))
        color = FOCUS if hot else GREY
    else:
        ax.add_patch(FancyBboxPatch((x - .36, y - .36), .72, .72, boxstyle='round,pad=0.02,rounding_size=.12',
                                    fc=FOCUS if hot else '#E9E4DA' if symbol == 'B' else 'white', ec=FOCUS if hot else GREY))
        color = 'white' if hot else 'black'
    ax.text(x, y - .02, symbol, ha='center', va='center', fontsize=11, color=color, weight='bold' if hot else 'normal')


def order(ax, top, title, name, sections):
    change = int(ROWS[name]['first_change_at_symbol_pct'].split(':')[0])
    notices, t = iter(ROWS[name]['each_j_noticed_pct'].split()), 0
    ax.text(-.5, top + 1, title, va='center', fontsize=11)
    for r, s in enumerate(sections):
        for x, symbol in enumerate(s):
            t += 1
            cell(ax, x, top - r, symbol, float(next(notices)) > 0 if symbol == 'J' else t == change)


fig, ax = plt.subplots(figsize=(4.6, 6.9))
ax.axis('off')
ax.set(xlim=(-.6, 8.4), ylim=(-12.3, 1.4), aspect='equal')
ax.set_title('一つずついじっても結末が変わらない1,920場面', fontsize=11, loc='left')
order(ax, 0, 'この順番', 'this_order', ['ABAJ', 'ABJJ', 'ABABAB', 'ABJ', 'ABBABAB'])
order(ax, -7.2, 'Aion–Kairosの順番(同じ規則で)', 'aion_kairos', ['ABABABJ', 'BABABAJ', 'ABABJ'])
ax.annotate('結末が変わるのはここだけ。\nこのあとJはもう来ない', xy=(2, -4.42), xytext=(2.9, -5.1), va='center', fontsize=10, arrowprops=dict(arrowstyle='-', color=GREY, lw=.9))
ax.text(-.45, -10.35, 'Jをはさんで B が続くので変わり、次のJが気づく', va='center', fontsize=10)
for x, symbol, hot, label in ((-.05, 'B', True, '結末が変わる'), (3.55, 'J', True, '気づく'), (6.05, 'J', False, '気づかない')):
    cell(ax, x, -11.7, symbol, hot)
    ax.text(x + .55, -11.72, label, va='center', fontsize=9)
fig.savefig(HERE / 'order.png')
