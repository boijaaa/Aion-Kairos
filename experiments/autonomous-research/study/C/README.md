# 系列C　1ビットの記憶が反転したときの質問と訂正

Aion-Kairos の固定版 の README.md と v0.6/memory/README.md を参照しました。同版の v0.6/memory/bits.py を変更せず bits.py として同梱しました。Git blob ID は efc7d37ea97751ca3bc0817d52de9b0d83c245fb です。

## 手順

Python 3.10 以上、標準ライブラリのみで動きます。確認環境は Python 3.12.16 です。このフォルダーで、未使用の出力先を指定します。

```sh
python3 -B e1.py replay
python3 -B e2.py replay
python3 -B e3.py replay
for n in 1 2 3; do cmp "summary$n.csv" "replay/summary$n.csv" || exit 1; done
```

一致すると cmp は何も出力しません。二度目は replay を別の名前に変えてください。既存CSVへの書き込みは拒否します。計画と結果の文書は再計算の対象外です。bits.py は入力生成用に読み込みます。単体での実行は不要です。

## 入力と指標

- bits.py の R は480回路の表です。最初の32列は16入力に対する通常出力と内部ゲートの反転で出力を変えられるかどうかです。全32問に正解すれば成功とします。回路は等重みで、同じ答えになる別配線を含みます。
- 第一節は通常出力を聞くAと介入可否を聞くBがABを3回繰り返します。mask は左から第1〜6回答のうち偶奇計算に使う位置が1、000000は保存なしです。元研究が正常時に成功と報告した3組を使いました。反転は偶奇を保存した後の1ビットにだけ施します。
- 第二節はBAを3回、ABを2回で最大10手です。質問は担当内の未質問から選び、同点は小さい番号を優先します。候補が全32問で一致した時点で第1回と第3回は終了し、第2回は点検に移ります。多数決の同点は0です。
- summary1.csv は正常（flip=0）と反転（1）ごとの全問正解数 perfect、矛盾検出数 detected、未検出の誤答数 miss を示します。queries は第二節の延べ質問数です。1行は480件です。
- summary2.csv は先頭の質問（first）と逆の候補のうち元の予測と食い違う数が最多の質問（disagree）を比較します。detected は全検出数、audit_queries は点検の延べ質問数、audited は点検できた件数、newly_detected は点検で追加検出した件数です。各行480件です。
- summary3.csv は assumed_pct を想定反転率として、正常時と反転時の全問正解数を perfect_clean と perfect_flip に示します。各480件です。実際の反転率を r% と置いた期待全問正解率（%）は ((100−r) × perfect_clean + r × perfect_flip) / 480 です。候補の合計重みの差が最小になる質問を毎手選びます。重みゼロの候補しか残らない場合は失敗です。50%では両群が等重みで、記憶を使いません。
- plan1.md から plan3.md は各回の事前計画で、result1.md から result3.md は結果です。plan4.md は未実行の案です。実験はすべて決定的です。
