# As You Wish XIII
Python 3.10以上、展開先で python -B spark.py を実行。標準ライブラリのみ。events.csv の step は比較器の起動を1として初回の閾値通過を記録。−1は通過なし。results.txt は標準出力。順に条件、再開率、最早、最遅、再開し得た羽数。route と blocked は再開した場合の費用超過率。
loss.csv は前回の steps.csv の blocked で switch から7回分の after − refit が正の値だけを個体ごとに昇順で保存。個体番号は集計用。成功記録、元の予測値、学習済みの鳥の重みは判定に不使用。shanti は boijaaa/shanti-shanti-shanti の experiments/yada/Yada-Experiment。学習済み規則は保持。
空の環に最大損失と最小損失の不一致から1ビットを生成。差×点灯率が0.001を初めて超えた時点を再開と定義。empty は全消去、signed は差を負の最大損失に置換、equal は両レジスタ同値、fixed は印を固定、trim は各羽最大1件削除、spread は全損失使用。判定後のみ前回の pairs.csv と照合。新規探索の再実行ではない。
