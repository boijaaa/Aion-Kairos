"""Draw belief.png from results/. Needs matplotlib and a Japanese font."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': ['Noto Sans CJK JP', 'Yu Gothic', 'Hiragino Sans', 'IPAexGothic'], 'font.size': 11, 'axes.titlesize': 13, 'axes.titlelocation': 'left',
                     'axes.labelsize': 12, 'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 220, 'savefig.bbox': 'tight'})
RED, BLUE, GREY = '#C4391D', '#2A5CAA', '#6B6B6B'


def rows(name):
    with (HERE / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


fig, (a, b) = plt.subplots(2, 1, figsize=(4.6, 7.4), layout='constrained')
for read, way, style, color, label, x, y in (('0.5', 'fills_in', '-o', RED, '思い込みで埋める', 1.1, 89), ('0.5', 'admits', '--s', BLUE, '読めないと\n認める', .93, 50), ('1', 'fills_in', ':^', GREY, '反応が全部読める', 1.12, 28)):
    r = [r for r in rows('endings') if r['rule'] == '1' and r['reply_readable'] == read and r['unread_reply'] == way]
    a.plot([float(z['gain']) for z in r], [float(z['falsely_sure_pct']) for z in r], style, color=color, ms=5, lw=2.2)
    a.text(x, y, label, color=color, size=12, va='center')
a.set(xlabel='増幅の係数', ylabel='%', ylim=(-3, 106), yticks=range(0, 101, 25))
a.set_title('規則が破れたと思い込んで終わった割合')
w = [r for r in rows('watching') if r['replies'] == 'nothing_readable' and r['unread_reply'] == 'fills_in' and r['gain'] == '1']
t = range(1, 21)
b.plot(t, [float(r['thinks_right_of_32']) for r in w], '-o', color=RED, ms=4.5, lw=2.2)
b.plot(t, [float(r['truly_right_of_32']) for r in w], '--s', color=GREY, ms=4, lw=1.8)
b.text(10.2, 30.5, '当たっていると思う数', color=RED, size=12)
b.text(10.2, 22.8, '本当に当たっている数', color=GREY, size=12)
b.set(xlabel='周', ylabel='32問のうち', ylim=(19, 33), yticks=range(20, 33, 4), xticks=(1, 5, 10, 15, 20))
b.set_title('反応が何も読めないとき(係数1)')
for ax in (a, b):
    ax.grid(axis='y', color='#E6E6E6', lw=.7)
    ax.set_axisbelow(True)
fig.savefig(HERE / 'belief.png')
