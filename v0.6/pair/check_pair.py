"""Replay results/steps.csv with plain lists, without pair.py or its bit sets. Python 3.10+."""
import csv
import sys
from itertools import groupby
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'memory'))
from bits import R

ANSWERS = [r[:32] for r in R]


def table(name):
    with (HERE / 'results' / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


cases = {(r['strict'], r['id']): r for r in table('finals.csv')}
perfect, noticed, wrong_first = {'0': 0, '1': 0}, 0, 0
for key, group in groupby(table('steps.csv'), key=lambda r: (r['strict'], r['id'])):
    steps = list(group)
    truth = ANSWERS[int(key[1])]
    record = {int(q): truth[int(q)] for q in cases[key]['first_questions'].split()}
    assert len(record) == 6 and len(steps) == 10
    guess0, contradicted = ANSWERS[int(steps[0]['guess_a'])], False
    for s, role in zip(steps, (1, 0) * 3 + (0, 1) * 2):
        a, b, q = ANSWERS[int(s['guess_a'])], ANSWERS[int(s['guess_b'])], int(s['question'])
        assert q not in record and int(s['answer']) == truth[q]
        if s['reopened'] == '0':
            # Both single guesses fit every answer so far, and the question is one on which they differ, if this role has any.
            assert all(a[k] == b[k] == v for k, v in record.items())
            differ = [k for k in range(16 * role, 16 * role + 16) if k not in record and a[k] != b[k]]
            assert not differ or q == min(differ)
            contradicted |= a[q] != truth[q]
        record[q] = truth[q]
    if guess0 != truth:
        wrong_first += 1
        noticed += contradicted
    perfect[key[0]] += cases[key]['final_answers'] == ''.join(map(str, truth))
assert wrong_first == noticed == 2 * 281 and all(v >= 479 for v in perfect.values())
print('Every step replayed. Perfect', perfect, '| wrong first guesses', wrong_first, 'all contradicted')
