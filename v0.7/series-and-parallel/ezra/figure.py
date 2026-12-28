"""Draw ezra.png from results/conditions.csv. Needs matplotlib and a Japanese font."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': ['Noto Sans CJK JP', 'Yu Gothic', 'Hiragino Sans', 'IPAexGothic'], 'font.size': 11, 'axes.titlesize': 13, 'axes.titlelocation': 'left',
                     'axes.labelsize': 12, 'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 220, 'savefig.bbox': 'tight', 'legend.frameon': False, 'hatch.linewidth': .8})
NATURAL, JOINT = 'nothing / if agreed', 'joint answer / reopen'


def draw():
    with (HERE / 'results' / 'conditions.csv').open(encoding='utf-8', newline='') as f:
        rows = {(r['setting'], r['way']): r for r in csv.DictReader(f)}
    value = lambda setting, way, column: float(rows[setting, way][column])
    fig, (a, b) = plt.subplots(2, 1, figsize=(4.5, 8.2), layout='constrained', gridspec_kw=dict(height_ratios=[1.15, 1]))
    fig.get_layout_engine().set(h_pad=.12)

    worlds = {'same names known': '同じ言葉', 'different names': '違う言葉', 'together twice': '違う言葉\n+2回だけ\n一緒に見る'}
    for k, (way, name, color, hatch) in enumerate(((NATURAL, '自然に一致したら再分岐', '#123F7D', ''), (JOINT, '合意してから再分岐', '#C4391D', '///'))):
        v = [value(s, way, 'errors_left_pct') for s in worlds]
        x = [i + .38 * k - .19 for i in range(3)]
        a.bar(x, v, .35, color=color, hatch=hatch, edgecolor='white', linewidth=0, label=name)
        for i, y in zip(x, v):
            a.text(i, y + 1.5, f'{y:.1f}', ha='center', size=12)
    a.set(title='最後に間違いが残った割合', ylabel='%', ylim=(0, 100), yticks=(0, 25, 50, 75, 100), xlim=(-.6, 2.6))
    a.set_xticks(range(3), worlds.values(), size=12)
    a.tick_params(axis='x', length=0)
    a.legend(loc='upper center', bbox_to_anchor=(.46, -.24), handlelength=1.4)

    bars = [(3.3, NATURAL, 1, '途中1\n自然に'), (2.4, JOINT, 1, '途中1\n強制合意'), (1.0, NATURAL, 2, '途中2\n自然に'), (.1, JOINT, 2, '途中2\n強制合意')]
    for y, way, i, _ in bars:
        agreed = value('different names', way, f'agree_{i}_pct')
        off = agreed * value('different names', way, f'of_them_names_off_{i}_pct') / 100
        left = 0
        for part, color, hatch in ((off, '#E3A72F', '...'), (agreed - off, '#1B7F79', ''), (100 - agreed, '#E4E1DB', '')):
            b.barh(y, part, .72, left=left, color=color, hatch=hatch, edgecolor='white', linewidth=0)
            left += part
        b.text(off / 2, y, f'{off:.0f}', ha='center', va='center', size=13, bbox=dict(boxstyle='round,pad=.15', fc='white', ec='none'))
    b.set(title='一致したと思ったとき、辞書は合っていたか', xlabel='言葉が違うときの全試行のうち(%)', xlim=(0, 100), xticks=(0, 25, 50, 75, 100), ylim=(-.45, 3.85))
    b.set_yticks([y for y, *_ in bars], [t for *_, t in bars], size=12)
    b.tick_params(axis='y', length=0)
    keys = [plt.Rectangle((0, 0), 1, 1, fc=c, hatch=h, ec='white', lw=0) for c, h in (('#E3A72F', '...'), ('#1B7F79', ''), ('#E4E1DB', ''))]
    b.legend(keys, ['一致したが、辞書は間違ったまま', '一致して、辞書も合っていた', '一致していない'], loc='upper center', bbox_to_anchor=(.42, -.2), handlelength=1.4)
    a.grid(axis='y', color='#E6E6E6', lw=.7)
    a.set_axisbelow(True)
    return fig


if __name__ == '__main__':
    draw().savefig(HERE / 'ezra.png')
