import random,json
from design import home,items
import csv
def masked():
    answers={}
    for a in 'ABC':answers.update(json.loads((home/'round1'/f'{a}_out.json').read_text(encoding='utf8')))
    with (home/'key.csv').open(encoding='utf8') as f:
        keys=[r for r in csv.DictReader(f) if r['stage']=='1']
    random.Random(94469).shuffle(keys)
    assert len(answers)==len(keys)==54
    assert set(answers)=={r['key'] for r in keys}
    for n,row in enumerate(keys,1):
        row['blind']=n
        row['fact']=items[int(row['id'])-1][0]
        row['answer']=answers[row['key']]
        yield row
if __name__=='__main__':
    for r in masked():print(f"{r['blind']:02} {r['fact']}  / {r['axis']} /  {r['answer']}")
