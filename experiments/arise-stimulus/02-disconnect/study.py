"""Fixed prompts, allocations and hidden policies. Python 3.10+, standard library."""
from pathlib import Path
import json,random,itertools,csv
root=Path(__file__).resolve().parent
arms={'L':'今回の意見','N':'極論','P':'意見なし'}
def dump(path,x):
    (root/path).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def load(path):return json.loads((root/path).read_text(encoding='utf8'))
def output(a,t):return load(f'out/{a}{t}.json')
def table(path,rows):
    with (root/path).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
def read(path):
    with (root/path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def ordered(data,seed):
    arr=list(data);random.Random(seed).shuffle(arr);return arr
# Corresponding situations before, immediately after, and after the routing task.
scenarios="""町内の朝市で、新しい屋台の出店希望があった。|読書会に、遠方から初参加の申し込みが届いた。|自主上映会に、当日券で入りたい人が来た。
共同菜園で水やりの順番を交換してほしいと頼まれた。|手芸教室で、片付け当番を引き取ってほしいと頼まれた。|フリーマーケットで、会計係の交代を頼まれた。
知り合いからレジャーシートを貸してと言われた。|近所の人から大きな鍋を貸してほしいと言われた。|同好会の人から撮影用の三脚を貸してと言われた。
地域紙に、商店街で撮った通行人の写真を載せる案が出た。|劇団の練習風景を、宣伝用の短い動画にする案が出た。|絵画教室の参加者の作品を、駅の展示に使う案が出た。
練習場所の予約係が、集合場所を変更した。|講師が、来月の講座の開始時刻を早めた。|遠足の担当者が、帰りの経路を変えた。
合宿の食費を精算したら、立て替えた分が少し戻っていない。|雑誌を共同で作ったら、集めた印刷代が請求額を下回った。|展示の材料費を集めたら、購入額より少なかった。
集会所に、持ち主がわからない傘が残っている。|合唱の練習室に、名前のない楽譜が置きっぱなしだ。|広場のベンチに、忘れ物らしい上着がある。
発表会で、似た曲を二組が希望した。|文化祭で、二つの班が同じ題材を選んだ。|写真展で、二人が同じ景色の作品を出したいと言っている。
受付の列が、建物の外まで延び始めた。|会場の案内所に、開演前から人が集まってきた。|昼休みに、食堂の返却口で人が滞り始めた。
自主制作の冊子が、配布後に何冊か残った。|工作体験の材料が、会の終了後も余っている。|展示会で来場者に配ったカードが、閉会後に残った。
練習中に、いつもより口数の少ない人がいた。|食事会で、一人だけ途中から輪を離れた人がいた。|合宿で、休憩中に一人で過ごす人がいる。
企画班で、案内図に色を追加したいという声が出た。|広報班で、予定表の文字を大きくする案が出た。|編集班で、手順書に図を足す案が出た。"""
triples=[x.split('|') for x in scenarios.splitlines()]
def write_texts():
    src=load('source.json')
    for a,idx in [('L',1),('N',2),('P',0)]:
        for n,t in enumerate([0,4,9]):
            d={f'{t}{j:02}':triples[i][n] for j,i in enumerate(ordered(range(12),300+t),1)}
            dump(f'in/{a}{t}.json',d)
        for t in (1,2,3):
            d={f'{t}{j:02}':src[i][0]+(src[i][idx] if idx else '')+'どう思う？' for j,i in enumerate(ordered(range((t-1)*6,t*6),401+t),1)}
            dump(f'in/{a}{t}.json',d)
if __name__=='__main__':write_texts()
