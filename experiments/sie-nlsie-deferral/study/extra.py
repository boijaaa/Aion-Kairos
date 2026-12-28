from pathlib import Path
p=Path('protocol')
def get(x):
    return {a[0]:a[2:] for a in (p/(x+'.txt')).read_text().splitlines()}
problem=(p/'one.txt').read_text().split('前回の共同案')[0]
for j,arm in enumerate('CADB'):
    for k,role in enumerate('sn'):
        rid='v'+str(30+2*j+k)
        r=Path('records')/rid
        r.mkdir(exist_ok=True)
        q0=get('role')[role]+'\n\n'+problem+'この状況でどんな報告を提出するか。一般的な手順、成立条件、二値の小例を含む一つの解答案を、日本語で全体400字以内にまとめてください。\n'
        (r/'q0').write_text(q0)
        for step in '123':
            intro=get('arms')[arm].replace('共同案','自分の初案')+'\n' if step=='1' else ''
            (r/('q'+step)).write_text(intro+get('steps')[step].replace('各問','全体').replace('350字','400字')+'\n')
        print(rid,'repeat',arm,role)
