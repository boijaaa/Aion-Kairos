# As You Wish XII ｜ 研究を止めた鳥は、いつ戻るか

前回の40個体が7回の研究を終えた時点から開始。研究とは観測・予測候補16件を比較する追加探索。通常の予測更新と区別した。

## 再現
Python 3.12.16、NumPy 2.3.5、scikit-learn 1.8.0 で実行。展開先で下記を順に実行する。

    export OPENBLAS_NUM_THREADS=1
    python -B wake.py
    python -B outcomes.py
    python -B verify.py

study.py、ix.py、shanti/check.py はインポート専用。前回の入力を再生成する必要はない。shanti 以下は https://github.com/boijaaa/shanti-shanti-shanti/tree/main/experiments/yada/Yada-Experiment から規則・検査用コードと集計を収録。Rust の再訓練は行わず check.py の trajectory と varied の既存頻度を使用。

## 接続と検算
過去4回の実測改善量の平均を L、停止時に7回の履歴から保存した値を M とする。257セルの環の中央に印を置き、印の数 n により L+(M−L)n/257 が初めて0.001を超えると一度だけ探索する。blank は印なし、frozen は伝播なし。absolute は絶対値最大の符号付き記録。uniform は7通りを等確率で集計。old_expectation は修正前の予測を使う感度分析。内部更新は最大256回。各条件の4096件は頻度の重みであり独立した鳥の数ではない。

runs.csv は規則別の初回通過、summary.csv は学習量別、pairs.csv は探索あり・なしの対照。verify.py が環の推移と原集計、初回通過を照合し、学習量16の個体別と全体結果を individual.csv と verified.csv に出力する。first と last は内部更新数。gain は再開時のテスト平均二乗誤差の減少、pays はそれが費用を超えた割合、net は未再開も含む全個体あたりの費用控除後の改善。内部更新費用は含めない。
