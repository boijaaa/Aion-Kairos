# As You Wish IV　選ばれなかった情報を読む

Python 3.10以上、標準ライブラリ。展開先で次の順に実行。出力CSVは上書きされる。

    python recover.py
    python limits.py
    python stress.py
    python verify.py

入力は前回の dossiers.csv と previous.csv（III の games.csv）。前回の生成器 sources.py と circuit.py を同梱。必要なら別ディレクトリで python sources.py を実行し、games.csv を previous.csv と比較する。III の summary.csv は今回の同名集計と別なので上書きに注意。解説HTMLは今回の実行時点の固定記録。

## 何を使ったか

- 回路は https://github.com/boijaaa/Aion-Kairos/blob/bf08acd847de03386cd40bd64dc56051ff712c5b/experiments/three-abilities/circuit.py の通常出力。480回路、出力表68型、16初期状態。
- Omission Observatory の ODC の制約整合性ソルバーと証明書検証を直接実行。odc_parity.py は https://github.com/boijaaa/omission-observatory/blob/main/omission-dependent-consistency/src/omission_dependent_consistency/parity.py のGit blob fb9a263c2726b3ce191790ca0989035a0ba8a96f。表の各ビットと選択条件を基準点に対する二値の等式に写し、仮説を戻して矛盾を検査する。選択可能性の計算は今回実装した列挙器。ODCによる推測の自動生成や自然言語抽出、SNR全体は使わない。
- sie_core.py は https://github.com/boijaaa/Structural-Intervention-Engine/blob/main/sie/core.py のGit blob 484dade052d040607ed6fd522985bf5c0ea1f964。Explorer.rank を実行。予測の目的変数は今回設定した仮説の保護率。辺なし、1ステップ、コスト0、既定重み。順位はこの設定では被覆数の最大化で再現でき、専用エンジンの優越性は主張しない。

## 情報の境界

真の型・前回結果・未提示の値は評価側のみ。鳥が事前に知るのは68型の有限集合、各型の収録本数、対戦規則、条件に応じた教授の選び方。各局で受け取るのは初期状態と p→1、q→0、追加候補の入力番号3件だけ。候補の値も確認しない。strict の推定関数には型IDも過去の勝者も渡さない。全候補世界を仮定してその世界での教授の資料作成を計算する。実世界への追加照会や対局中の出力観測は0。replay のみ前回既存の追加検査2件の値も使用。

IIIの教授は各型で対立する証言と3件の候補を全列挙し、旧方策の鳥の5往復後の勝敗を最小化。旧方策は候補から2入力を検査し、残った型に対し安全な手を多数決で毎回選ぶ。報告の生成規則・対称型の例外・計算順は sources.py と recover.offers 参照。旧資料の全1088組との一致を検査する。

- facts は報告された出力だけで絞る。optimal はその資料を出すことが旧方策相手に最適な仮説だけを残し、同点処理は仮定しない。exact は同点で最小の (p,q,c1,c2,c3) を使うことまで既知。仮説間で一致した値だけを確定、他は ?。11件は16入力から報告2件と候補3件を除いた集合。正解率と確定率を混同しない。
- reverse と switched は教授が同点で末尾に変えたとき。元の exact と両立しなければ facts に戻す。known_last は変更も鳥が知る別の比較。stress.py は旧方策に対する最適性を保ちつつ、optimal の新方策に最も不利な同点資料を局ごとに選び直す。全戦略に関する均衡ではない。
- 当初の比較は各手で対象仮説のうち、教授のすべての応答後にも1となる型の比率を評価。同率では各応答の平均生存率を補助指標にする。盤面ごとに再評価する。追加探索では、最初に安全な型を最多数で覆う目標を一つ選び、教授が1桁消すたびにそこを戻す。equal_target は68型同重み、target は480本での重複数による重み。使用する重みは全局共通で個別の正解や勝敗から学習しない。
- 上限の根拠。教授は最終往復まで鳥の手を毎回取り消し、同じ資料と初期状態の局を区別不能に保てる。最後に鳥が選べる一手の被覆数の最大値が上限。逆に同じ一手で目標を作り、教授の変更を毎回戻すことでその被覆数を保証できる。初期状態と資料を同じくする385組ごとに計算した。これは既知の固定選択規則・出力非観測・5往復の下での勝数の上限。

## 出力

- trials.csv は各型×初期状態×条件。copies が480回路中の重み。omitted は入力0〜15の順で - は対象外、? は不確定。original_rule と sie は鳥勝ちが1。summary.csv はこの集計。certain は全84,480項目中の確定数。identified は真の型まで一意の局数。予測は条件付きで未知の実世界に対する汎化ではない。
- targets.csv と limits.csv は目標を維持する追加探索。mask は残存仮説のビット集合。old は前回の鳥の勝敗。regained と lost は旧結果から変化した両方向を別集計。ambiguity.csv は同一資料ごとの情報上限。stress.csv は同点で選び直した場合の各局での保証。
- verify.py は前回実データの表示項目を独立に組み直し、exact の集合と復元結果、上限を照合。全目標の重み最大化と5往復の維持を別計算で検査。stress の全再列挙は別実装では照合していない。教授の意図の推定や実在の人の測定ではない。
