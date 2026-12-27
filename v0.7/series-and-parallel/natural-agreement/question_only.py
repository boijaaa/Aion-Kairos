"""Exploratory control Q. Run after run.py or with the original A–F tables present."""
import csv
import ctypes as ct
from itertools import groupby
from statistics import mean

import run

OUT = run.HERE / 'question-only' / 'results'


def save(name, fields, rows):
    with (OUT / f'{name}.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(fields.split())
        writer.writerows(rows)


def traces(events, plan):
    """Use D's 200 starting states, even if subsequent questions differ."""
    with (run.OUT / 'steps.csv').open(encoding='utf-8', newline='') as f:
        source = (r for r in csv.DictReader(f) if r['condition'] == 'D')
        for i, rows in groupby(source, key=lambda r: r['run']):
            r = next(rows)
            look, world, a0, b0 = (int(r[k]) for k in ('looks', 'true_circuit', 'first_a', 'first_b'))
            run.set_looks(look)
            trace = (ct.c_int * (5 * run.EV))()
            run.build().trace(ct.byref(plan), world, a0, b0, trace)
            for e, (what, who, _) in enumerate(events):
                why, q, v, a, b = trace[5*e:5*e+5]
                info = ('', '', '', '') if what == run.AB else (('look', 'poke')[q > 15], run.WHY[why], q, v)
                yield [i, look, world, a0, b0, who, *info, a, b]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    events, _ = run.plan(run.CONDITIONS['D'], reopen=run.QUESTION_ONLY)
    plan = run.cplan(events)
    save('steps', 'run looks true_circuit first_a first_b speaker kind why question answer head_a head_b',
         traces(events, plan))
    with (run.OUT / 'pairs.csv').open(encoding='utf-8', newline='') as f:
        base = list(csv.DictReader(f))
    if [int(r['pair']) for r in base] != list(range(len(run.LOOKS))):
        raise ValueError('A–F order IDs are missing or out of order')
    rows = []
    for i, r in enumerate(base):
        run.set_looks(i)
        t = run.sweep(plan)
        n, errors = t['n'], t['n'] - t['perfect']
        rows.append([i, n, errors, r['A'], 100 * errors / n, r['D']])
    save('pairs', 'pair weighted_cases Q_errors A_pct Q_pct D_pct', rows)

    # Use the published five-decimal A and D values, as in the exploratory comparison.
    scores = dict(zip('AQD', zip(*[list(map(float, row[3:])) for row in rows])))
    summary = []
    for x, y in ('AQ', 'AD', 'QD'):
        diff = [p - q for p, q in zip(scores[x], scores[y])]
        summary.append([x, y, mean(scores[x]), mean(scores[y]), mean(diff), run.se(diff),
                        sum(d > 0 for d in diff), sum(d == 0 for d in diff), sum(d < 0 for d in diff)])
    save('summary', 'from to from_pct to_pct gain_points paired_se_points improved tied worse', summary)
    print(f"Q {mean(scores['Q']):.6f}% on {len(rows)} pairs, fraction of gain {summary[0][4]/summary[1][4]:.6f}")


if __name__ == '__main__':
    main()
