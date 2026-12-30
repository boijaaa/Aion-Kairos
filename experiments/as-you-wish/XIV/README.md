As You Wish XIV
Python 3.10以上で python -B test14.py を実行。標準ライブラリのみ。events.csv に規則別初回通過（未通過 −1）、summary.csv に重み付き集計、標準出力に実測と定数で判定の異なる割合。入力はXIIIのloss.csv（既存の昇順のまま、各羽の悪化量だけ）、XIIのpairs.csv（判定後の参考計算のみ）、boijaaa/shanti-shanti-shanti の experiments/yada/Yada-Experiment の検算コードと規則頻度。route_net と blocked_net は過去の対応試行の改善量から費用を引いた全個体平均。今回新たに課題を解いた値ではない。
blank 全消去、isolated 判定欄を保護、signed 符号絶対値、twos 出力のみ2の補数、reverse 出力符号反転、constant 各損失を0.000001に置換、single 非空なら同じ定数1件。各損失を負の効用として16ビットで下位から格納。初期記録は最大112ビット。読み出し位置は0起点。数値単位は百万分の1。外部入力、乱数、比較器、差への報酬、再試行なし。費用閾値と読み出し規則は人為的。内部からこの読み方を学ぶ機能はない。
