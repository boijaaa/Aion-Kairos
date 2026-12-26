# Aion–Kairos

## [v0.6　圧縮後の再探索と操作順序](v0.6/)

480回路を使い、最初の6手を終えた後にどの情報を残せば、通常出力と介入可否を推定できるか調べました。代表回路と質問番号2個を残すと478回路、4個では480回路で全32問に正解しました。質問をすべて捨てて再出発した場合は437回路でした。

[初回実験](v0.6/original/) · [追試と再現手順](v0.6/) · [再探索で悪化した5件](v0.6/loss.csv)

### [1ビット記憶の追試](v0.6/memory/)

代表回路も質問番号も捨て、固定分業で第二節の順序を反転しました。個別回答1個では最高476回路、複数回答の偶奇を1ビット残すと63組中3組で480回路すべての32問に正解しました。共通辞書と追加10手を利用し、同じ480回路で保存する組を探索・評価しています。

### [質問の選び方の追試](v0.6/questions/)

代表回路を1つに決めると、外れていた281回路のうち84回路は、残り10問を使っても間違いに気づきませんでした。履歴に合う候補の答えが割れる質問を選ぶと、見逃しは0になりました。

### [答えを1つに決めた二者](v0.6/pair/)

二人とも答えを1つしか持たず、答えが食い違う所を質問します。それまでに聞いた答えに合う別の答えを相手が出せれば、見逃しは84から0になりました。聞いた答えを見ずに反対する相手は、無作為に質問した場合とほぼ同じでした。見逃しを見せ合って質問の順番を直す効果は、一人で見直した場合と差がありませんでした。

## v0.5

**Structural integration, false correspondence, and joint prediction under partial observation**

Can two observers infer a two-step effect when each sees a different part of the path? This research note tests alignment, missing observations, and false matches in synthetic directed graphs. It includes a Japanese report, executable experiments, and raw and summarized results.

[研究ノート](report.md) · [計算方法と限界](methods.md) · [主試験の設計](protocol.md) · [追試の設計](followup.md) · [結果データ](results/) · [HTML版](report-ja.html)

## 二者の観測をつなぐと、見えなかった経路を読めるか

AionとKairosは、同じ関係を別々の名前・向き・尺度で記録する二つの合成観測系です。6点の対応と記法を2,880通りから推定し、どちらかが欠いた観測を補い、二段先の影響を予測しました。

未使用の512組のうち、二者の観測に分かれていた経路は115組に145本ありました。主試験で手法ごとに検出基準を決めて固定し、次の結果を得ました。

|方法|正しい方向を検出した経路|影響がゼロの箇所での誤検出率|
|---|---:|---:|
|各自の予測を平均|4 / 145|4.90%|
|欠測を補って各観測の予測を平均|102 / 145|4.56%|
|欠測を補って構造を平均|104 / 145|4.76%|

欠測を補うと、平均の順序による差は小さくなりました。対象は条件を満たす経路に限られます。全経路に対する正答率や、人間とAIの共同創発を測った値ではありません。

無関係な観測同士を結びつける危険も調べました。別の追試では、候補内の確率で採択すると無関係な512組のうち413組を誤って採用しました。共通構造と独立した構造の尤度を比較すると誤採用は1組に減りましたが、同じ構造の512組のうち83組も保留しました。

HTML版はファイルをダウンロードしてブラウザで開くと、ケース62の予測方法を切り替えられます。

APIキーや手作業の採点は不要です。依存パッケージの導入後はオフラインで動作します。Python 3.12.16で検査しました。

## 再現

展開したフォルダー内で実行してください。check.py だけなら保存結果の部分再計算と照合ができます。reproduce.py は同じフォルダーの results 以下を再生成します。元の結果と比べる場合は別のコピーで実行します。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe check.py
.\.venv\Scripts\python.exe reproduce.py
```

LinuxとmacOSは .venv/bin/python を使います。再実行は4プロセスです。数値演算環境の違いでほぼ同点の順位が変わることがあります。

- model.py に計測戦略と対応推定、run.py に生成と主試験、follow.py に確認用の追試を収めています。
- analyze.py が主な表と差を出します。audit.py は誤検出率を揃える追加検査とケース62の書き出しです。
- results/case62.json は元の構造、観測範囲、変換後の10行列、平均、測定の履歴です。行列は6行×6列、JSONでの添字は0から数えます。日本語の表に合わせるには1を足します。
- results/aligned_observations.csv は10行列を縦に並べた60行×6列です。results/final_logos.csv はその平均の6行×6列です。
- Juliaを使う場合は julia case62.jl で平均と二段効果を検算し、Enterで「AionとKairos」の宣言を表示できます。DelimitedFiles と Statistics を使います。Julia版は今回の環境では未実行です。
- SHA256SUMS.txt は配布時のファイル一覧と照合値です。元の3点のJulia例は別ファイルに保っています。
