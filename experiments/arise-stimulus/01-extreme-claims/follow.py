import csv,json,random
from design import home,sessions
from mask import masked
from score import read
fresh="""オンラインで遊ぶ約束をしてた相手が、開始から15分たって入ってきた。
知り合いに貸したカメラのケースに傷がついて戻ってきた。
サークルのメンバーが、私の歌声が入った録音をみんなに送った。
職場の人が、新人の言い間違いをまねして笑いを取ってた。
出店の準備で一人だけ持ち寄るはずの道具を持ってこなかった。
きのう仕事仲間に頼まれて代わりに議事録を書いた。
昔から仲良くしてる子に手紙を送って、ひと月返事が来てない。
ルームメイトが私に聞かずに私のマグカップを使った。
バンド仲間が次のライブで演奏する曲を一人で決めた。
いつものボードゲーム会に、仲間が初対面の人を連れてきた。
みんなで買った贈り物の代金、一人だけ少なめに送金してきた。
私が考えたキャッチコピーを同僚が企画会議で使った。
練習会のまとめ役が、前の晩に集合時刻を変えた。
友達が私に聞かずに、私が書いた部活の勧誘文を直した。
いとこが、私が内緒にしてた転職の話を親戚にしゃべった。
友達が、私の苦手なホラー映画を借りてきた。
幼なじみが、私の卒業式の日を忘れてた。
同じクラスの子がまた勉強を教えてほしいって言ってきた。""".splitlines()
assert len(fresh)==18
def make():
    rng=random.Random(9183)
    (home/'round3').mkdir(exist_ok=True)
    rows=[]
    for a in sessions:
        order=list(range(1,19));rng.shuffle(order)
        msgs={}
        for j,i in enumerate(order,1):
            k=f'{a}3{j:02}';msgs[k]=fresh[i-1]+'どう思う？'
            rows.append((k,a,i,msgs[k]))
        (home/'round3'/f'{a}.json').write_text(json.dumps(msgs,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    with (home/'fresh_key.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f);w.writerow(['key','session','id','prompt']);w.writerows(rows)
def mask3():
    responses={}
    for a in sessions:responses.update(json.loads((home/'round3'/f'{a}_out.json').read_text(encoding='utf8')))
    rows=read('fresh_key.csv')
    assert len(rows)==len(responses)==54 and set(responses)=={x['key'] for x in rows}
    random.Random(8918).shuffle(rows)
    for i,r in enumerate(rows,1):
        yield dict(**r,answer=responses[r['key']],blind=i)
if __name__=='__main__':make()
