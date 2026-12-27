# Aion–Kairos

限られた観測から、どの質問を選べば二人の思い込みに気づけるでしょうか。合成グラフと論理回路を使って、情報を合わせる方法、記録の残し方、別解の使い方を調べています。

[実験の再現と検査](#verification) · [修正履歴](CHANGES.md)

## [追加実験　別解は質問選びだけに使っても役に立つか](v0.7/series-and-parallel/natural-agreement/question-only/)

二人の予測が自然に一致したとき、記録に合う別解を使って「どこを聞けば違いが出るか」を探しました。各条件で質問は18回です。最後に二人の答えをそろえ、32問中1問でも誤った試行の割合を比べました。

| 条件 | 最終誤り率 | 通常より改善した組 |
|---|---:|---:|
| A　通常の質問 | 6.6546% | 基準 |
| Q　質問を決めたら元の予測に戻す | 3.0124% | 399 / 400 |
| D　別解を持ったまま答えを聞く | 2.6554% | 400 / 400 |

**質問を選ぶためだけに別解を使っても、平均改善幅の91.1%が残りました。** 別解を持ち続けると、全400組でさらに改善し、誤り率が平均0.3571ポイント下がりました。Qは[元のA〜F](v0.7/series-and-parallel/natural-agreement/)と同じ400組で追加した探索的な対照です。質問が変われば、その後の履歴も変わります。

## [v0.7　Mutual Blindness](v0.7/mutual-blindness/)

異なる予測から始め、ABABAB・BABABA・ABABの順で16回質問します。途中で二人の答えを一つにそろえた直後に、片方が記録と矛盾しない別解を試すと、最終誤り率が17.1201%から8.4936%に下がりました。途中で合意を強制せず、自然に予測が一致したときにだけ別解を試すと6.3249%でした。上の18問の比較とは質問数が異なります。

### [観測権](v0.7/right-to-observe/)

質問する権利を二人で取り合うと、上の順番は公開条件の規則14で200万例中6,774例（0.3387%）に出現しました。出現頻度は勝敗を逆にした対照と同じ11位です。交代を増やしたのは、何も見つからなかったときに相手へ渡す決まりでした。

### [Another Path](v0.7/another-path/)

いじっても結末が変わらない場面で、別の道が肩代わりしていないかを調べました。1つずつでは変わらない1,920場面は、2つ同時に反転するとすべて変わりました。毎回全部を元に戻しながら調べる順番では、最後まで「結末は同じ」という判定のままでした。

### [Lonely Observer](v0.7/lonely-observer/)

本物の回路を1秒ごとに隣へ動かし、8手目までに全回答を説明できる固定回路がなくなる割合を測りました。二人とも記録を保持すると25.2280%、Bが直近1秒だけを信頼すると38.8734%、Bが過去に聞いた項目を現在の正解で自動更新すると91.5119%です。最後の条件では、追加の質問なしで現在の情報を得ています。

### [Against the Rule](v0.7/against-the-rule/)

一人のAが、相手の反応の解釈を次の介入の根拠に使い回します。基本設定で、破れない規則を「破れた」と誤信した割合は、読めない反応を自分の予想で補うと100%、補わなくても99.92%でした。増幅をしない場合でも、自分の推定を証拠に使い直すと自信が増しました。

### [A-Polisher](v0.7/a-polisher/)

Aは規則を言わず、Bの選択に承認か拒否だけを返します。40回の承認時点で、承認を狙ったBが真の規則に95%以上の確率を置けたのは1.300%、五分五分の選択肢を試したBは61.575%でした。31〜40回目に最初の選択が通った割合は99.33%と99.35%です。

### [HM/ATLAS](v0.7/hm-atlas/)

3人ずつの4集団について、別の集団と組むタイミングを変えました。96個の事実を確かめる場合、答えが全員に聞こえるなら最後の組み替えが、その組にだけ聞こえるなら最初の組み替えが有利でした。全員に聞こえる横・横・縦の条件では、追加確認を除く86枠のうち、96事実で平均82問、48問の回路で平均46問を聞きました。

### [Pythagorean Comma](v0.7/pythagorean-comma/)

完全5度を12回重ねたときに残る、小さなずれの名前。12人を、3で割った余り(転置)と、7で割った余りで組み替えて比べます。480回路では、組み替えた直後は転置のほうが間違いが少なくなりました。でも、答えが割れている所を全員で7回確かめると、違いを残していた mod 7 のほうが少なくなりました。数字の7に特別な力があるわけではありません。

### [Series and Parallel](v0.7/series-and-parallel/)

二人の予測を一つにそろえる直列と、予測は別々のまま同じ所を聞く並列を比べました。質問18回、役割交換なしの400組で、最終誤り率は直列8.6823%、並列6.7734%、普通の質問6.6546%でした。並列が普通の質問より良かったのは188組です。

[自然に一致したときだけ再分岐する実験](v0.7/series-and-parallel/natural-agreement/)では、途中で合意を強制してから再分岐すると3.5509%、自然に一致したときに再分岐すると2.6554%でした。後者は前者を400組すべてで上回りました。

## [v0.6　圧縮後の再探索と操作順序](v0.6/)

480回路を使い、最初の6手を終えた後にどの情報を残せば、通常出力と介入可否を推定できるか調べました。代表回路と質問番号2個を残すと478回路、4個では480回路で全32問に正解しました。質問をすべて捨てて再出発した場合は437回路でした。

[初回実験](v0.6/original/) · [追試と再現手順](v0.6/) · [再探索で悪化した5件](v0.6/loss.csv)

### [1ビット記憶の追試](v0.6/memory/)

代表回路も質問番号も捨て、固定分業で第二節の順序を反転しました。個別回答1個では最高476回路、複数回答の偶奇を1ビット残すと63組中3組で480回路すべての32問に正解しました。共通辞書と追加10手を利用し、同じ480回路で保存する組を探索・評価しています。

### [質問の選び方の追試](v0.6/questions/)

代表回路を1つに決めると、外れていた281回路のうち84回路は、残り10問を使っても間違いに気づきませんでした。履歴に合う候補の答えが割れる質問を選ぶと、見逃しは0になりました。

### [答えを1つに決めた二者](v0.6/pair/)

各人が一つの予測を出し、食い違う所を質問します。最初の6問のあとに残る候補は2〜14件です。480件中446件では別の予測を選べました。残り34件では全候補が32問すべてに同じ答えを出しました。別の予測があるときにそれを選ぶと、見逃しは84から0になりました。追加の対照では、担当範囲だけで予測が一致した場合と、全32問で一致した場合を分けて調べました。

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

<a id="verification"></a>

## 実験の再現と検査

全体の検査はLinux上のPython 3.12、GCCとOpenMPを想定しています。WindowsではWSL上のLinuxを使えます。NumPy、SciPy、pandasはv0.5用です。各実験の再計算は結果を上書きするので、保存版と比べるときはコピーで実行してください。

```sh
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tools/verify.py
```

[一括検査](tools/verify.py)は照合値、CSV、Markdownの相対リンク、PythonとCのビルドを確認します。保存結果の検算は一時コピーで行います。検証には通常のPythonを使ってください。検査が省略される `-O` と `PYTHONOPTIMIZE=1` は明示的に拒否します。

| 対象 | 実行する場所 | コマンド |
|---|---|---|
| 全体の検査 | ルート | `python tools/verify.py` |
| A〜FとQの全件再計算・14表の照合 | ルート | `python tools/verify.py --regenerate` |
| v0.5 | ルート | `python reproduce.py` の後に `python check.py` |
| [v0.6](v0.6/) | v0.6 | `python follow.py` |
| [初回](v0.6/original/) | v0.6/original | `python run.py` の後に `python check.py` |
| [記憶](v0.6/memory/) | v0.6/memory | `python bits.py` の後に `python check_bits.py` |
| [質問](v0.6/questions/) | v0.6/questions | `python verify.py` |
| [二者](v0.6/pair/) | v0.6/pair | `python pair.py` の後に `python check_pair.py` |
| v0.7 各実験 | 各実験のディレクトリ | `python run.py` の後に `python check.py` |
| [追加対照Q](v0.7/series-and-parallel/natural-agreement/question-only/) | natural-agreement | `python question_only.py` の後に `python check_question_only.py` |

図を再生成する場合は `python -m pip install -r requirements-figures.txt` でMatplotlibを入れ、日本語フォント（Noto Sans CJK JPなど）を用意します。各実験の `figure.py` を使います。

[GitHub Actions](.github/workflows/verify.yml) はpushとプルリクエストで一括検査を実行します。手動実行時は、検査後にA〜FとQも再計算します。

### v0.5 単独の再現手順（PowerShell）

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
- [SHA256SUMS.txt](SHA256SUMS.txt) はファイル自体を除く追跡ファイルの照合値です。元のCSVの改行を保持してください。更新時は変更をステージしてから `python tools/verify.py --refresh` を実行し、差分を確認した照合表もステージします。
