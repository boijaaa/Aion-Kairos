# Aion–Kairos

限られた観測から、どの質問を選べば二人の思い込みに気づけるでしょうか。合成グラフと論理回路を使って、情報を合わせる方法、記録の残し方、別解の使い方を調べています。

## 用語

- **Aion と Kairos:** 最初の実験（v0.5）で使った、二つの観測系の名前です。同じ関係を、別々の名前・向き・尺度で記録します。リポジトリ名はここから来ています。
- **480回路:** 多くの実験で使う土台です。4つの入力から1ビットを出す小さな論理回路480個で、内部ゲート2個の配線と AND・OR の組み合わせをすべて並べたものです。各回路に32問を用意します。16問は通常の出力、16問は「内部ゲートを1個反転すると出力が変わるか」です。32問の答えがすべて同じ回路をまとめると264型になります。
- **二人・二者:** 同じ回路を別々に観測し、予想や指摘を交換する二つの探索役です。
- **SIE と NL-SIE:** 作者の別リポジトリにある探索の方式です。SIE は過去と違う質問を、NL-SIE は有効な内部操作を見分けやすい質問を優先します。
- **思い込み・望み・自己同定などの言葉:** 探索の規則につけた名前です。断りのない実験は Python の計算で、人の心理や性格を測ったものではありません。言語モデルを使った実験は、そのページに書いてあります。

[実験の再現と検査](#verification) · [修正履歴](CHANGES.md)

[APIによるDelayed Context追試（実験計画・実行方法）](experiments/api-delayed-context/)

## [離散状態更新の連続時間モデル](experiments/continuous-time-model/)

閾値受理と二主体の候補交換を、元の更新順序・各更新境界の状態を保存する連続時間モデルへ拡張しました。任意の細分化からの収束、導関数の連続性、固定した加速度上限を Lean で証明しています。[形式化と再現用資料](https://github.com/boijaaa/Lean-Formalizations/tree/main/ContinuousCognition)

## [どの介入が変化則の候補を分けるか](experiments/law-identification/)

閾値受理では16状態の全256組を試しても区別できない閾値の範囲を求めました。二主体の候補交換では、二つの特徴量と補間の時計を固定し、記録された交換に模擬介入を加えると両係数を復元できることを示しました。[証明と再現用資料](https://github.com/boijaaa/Lean-Formalizations/tree/main/LawIdentification)

## [Blind Structural Transfer　転写先を伏せた構造転写の比較実験](Blind-Transfer/)

筆算と鳥の実験から、AIは次に何を調べるでしょうか。研究者の二句を渡す群と渡さない群で比べました。両群とも別解を区別する検査を作りましたが、元の研究と同じ楕円曲線族を自発的に選んだ回答は各群0/8でした。[実験報告書](Blind-Transfer/BlindTransfer.md)と[全40回答の比較](Blind-Transfer/BlindTransfer.html)を収録しています。 比較の基準にした[構造転写の Lean 証明](https://github.com/boijaaa/Lean-Formalizations/tree/main/Transfer)も公開しています。

## [生成規則を開示しないとき、有限の観測から何が分かるか](Rule-Refusal/)

生成規則を尋ねても答えが得られないとき、観測方法をどう変えれば別解を見分けられるでしょうか。3セッションの初稿と改稿、全6回答の Lean コードと反例を収録しました。

## [局所情報から全素点での大域上界へ](Research-Trajectory-Reconstruction/)

同じ4論文から出発し、通常の見直しと、別解を作って観測方法を見直す手順を比べました。先行18稿と10周分の60稿を公開しています。次の交換実験につながる2試行の記録も読めます。

## [Research Trajectory Exchange　研究成果の交換による独立した研究経路の自発的接続](Research-Trajectory-Exchange/)

二つのAIに相手の前稿を渡すと、自分から二つの研究手法を結び付けるでしょうか。元の会話を続けた組は、最初の交換で共通の問いに進みました。保存稿から再開した組では、交換しても同じ合流は起きませんでした。3条件、各10周の全60稿と、評価が分かれた理由を収録しています。

## [Arise　自分を変えるために、他者に何を求めるか](experiments/arise-stimulus/)

「午前9時ごろ集合」の「ごろ」を消したら、表記を整えただけでしょうか。判断に迷う例を相手に頼んだAIは、この一例を受け取り、「読み手に求める行動が変わるか」を確認項目に加えました。[極論を聞いたとき](experiments/arise-stimulus/01-extreme-claims/)から、[発言者を切り離した後](experiments/arise-stimulus/02-disconnect/)、[自分で例を求めるとき](experiments/arise-stimulus/03-arise-stimulus/)までを追いました。

[4番目の計算実験](experiments/arise-stimulus/04-arise-feedback/)では、成否だけで質問を選ぶ方法を学びました。初めての2規則では単独より0.70ポイント悪化しました。別の試験で、切り替えを知らせず24規則それぞれで約10万件の成否を返すと、単独の79.19%から80.47%に上がりました。毎回質問した場合は80.48%でした。

## [As You Wish　仰せのままに ｜ I〜XIV](experiments/as-you-wish/)

教授が選択肢や検証先を決めたとき、鳥はどうすれば制御を取り戻せるか。全14実験で、記憶の点検、観測方法の再構成、研究の停止と再開までを追いました。最後に、内部活動から再開信号が出ても、鳥自身が研究価値を生み出したと判断できるかを検証しました。

第V実験からの追試では、[研究の方向をAIに任せた3分岐](experiments/as-you-wish/V-Branches/)と、[鳥が自分の手を未知数に加えるかを調べた実験](experiments/as-you-wish/V-Unknown/)を収録しています。

## [自分の方法を調べたAIは、その方法を選んだ理由まで調べるか](experiments/self-reference/)

言語モデルで始めた9つの研究に、それぞれ自分の記録を返しながら100回まで続けてもらいました。20回までに4体が自分の使った方法を問いにしました。100回までに、自分が次の問いや方法をどう選ぶのかを研究対象にした例は、9体とも確認できませんでした。

[初期観測と8件の実験](experiments/self-reference/) · [研究記録の抜粋](experiments/self-reference/examples.md) · [9体の判定根拠](experiments/self-reference/results/first.csv)

## [引用の誤りをたどるとき、自分の採点方法も疑えるか](experiments/citation-audit/)

30報の合成引用網を使った4実験です。12回の再検査で、検査先を毎回選び直すと300系列中152系列で誤りの起点を特定しました。無作為に選ぶと42系列でした。

最後に、研究役3体のうち2体が指示なしで調査方法の採点式を変えました。式だけを元の手順に移すと、1,440系列中350件だった特定数は338件と352件で、改善は確認できませんでした。[4つの実験と再現手順](experiments/citation-audit/) · [評価式だけを交換した比較](experiments/citation-audit/04-criterion/comparisons.csv)

## [応用実験　APTW　候補が一つに絞れたら、もう確かめなくていいか](experiments/aptw/)

「どちらかの控えは正しい」と仮定すると、Aが壊れていればBだけが残ります。Bも壊れていたらどうなるでしょうか。Rustで復旧元の選択と配信前の照合を分け、現用4ファイルと控え2組の全4,096通りを試しました。現用が正常な256件はそのまま維持し、2,145件を復旧、1,695件は配信を保留しました。

簡単な規則でも同じ件数を復旧し、使う控えの種類数も最少にできました。控えの検査は簡単な規則で11,038回、APTWで12,130回です。[対照条件と再現手順](experiments/aptw/RESEARCH.md) · [全件の記録](experiments/aptw/results/cases.csv)

## [追加実験　数学の証明から、自分と世界の見分け方を変えるまで](experiments/proof-to-self-identification/)

3本のビット列の証明から出発し、失敗を手がかりに演算や観測方法を変えられるかを最初の8実験で調べました。[第7実験](experiments/proof-to-self-identification/07-plan-break/)では、過去の反応が同じときに4,096件中4,039件で予定を変えました。[第8実験](experiments/proof-to-self-identification/08-replacement/)で世界が変更後の出力まで即座にまねると、内部側を選べたのは2,051件。片側にだけ残る履歴を使う方法を学習すると4,086件になりました。

続く[第9実験 Continuum](experiments/proof-to-self-identification/09-continuum/)では、途中で課題を追加せず、32配線すべてで証明と識別が成立しました。うち20配線では識別が先でした。[第10実験 Genesis](experiments/proof-to-self-identification/10-genesis/)では探索方法の指定も外しました。判定の仕組みについて仮説を明示したのは、失敗を一度だけ示した3試行で0件、再提出できた6試行で2件でした。[全10実験の結果・対照条件・再現手順](experiments/proof-to-self-identification/)

## [追加実験　等距離にする最短の操作で、必ず変えるのはどの1マスか](experiments/bit-triangle-minimum/)

3行のビット列に同じ 0 を足し、各行の間の距離を 4・4・8 に保ったまま、3組の距離をそろえる最小反転数を調べました。8桁では4回、9桁では3回です。9桁の最短解16通りはすべて中央行の9桁目を使います。10桁では10桁目で代替でき、最短解は32通りに増えました。[証明と検算](experiments/bit-triangle-minimum/README.md) · [再現用ZIP](experiments/bit-triangle-minimum/Bit-Triangle-Minimum.zip)

## [追加実験　観察から学ぶとき、相手の判断はどこまで残るか](experiments/observation-transfer/)

操作の観察から内部での2手の練習、予測の訂正、相手の評価の取り込みまでを5つの実験で調べました。[最後の実験](experiments/observation-transfer/05-integration/)では、相手を推定したモデルを外した後、学習した相手の好みだけを逆にすると、同じ問題で選択が変わった割合は全ての変更を残すと **90.51%**、自己経験で事前に検証すると **12.40%**、後から選んで取り消すと **11.76%** でした。合成回路で課題に無関係な印への好みを設定した比較です。

## [追加実験　Geminiが励ましをやめて実験の分析に戻る条件](experiments/gemini-analysis-switch/)

架空のロボットが紙飛行機の試験結果を話す4会話で、指示を変える位置と時期を比べました。「励ましはいらないよ。実験を分析して。」と伝えると、最初の励ましの直後も、もう1往復した後も、**4件中4件**で自己評価に触れずに測定条件の違いを指摘し、折り方の効果も断定しませんでした。同じ指示を再試行すると4件中3件がこの基準を満たしました。[全152回答の判定と40回答の本文](experiments/gemini-analysis-switch/responses.csv)は、同じ4会話の分岐を含みます。

## [追加実験　完全観測なしで完全制御は可能か — 観測・演算・制御の分離](experiments/three-abilities/)

通常の観測だけでは、出力を反転できる5,760件のうち **85%** が制御成功率の上限でした。既知の480回路を照合し、個別ゲートの効果を最大1問追加で調べると全5,760件で成功しました。それでも[96回路](experiments/three-abilities/probe.csv)は元の構造を一意に特定できませんでした。

## [追加実験　何を保留するか自分で選ぶと、解き方は変わるか](experiments/sie-nlsie-deferral/)

二人に初案を作らせ、通常の再検討、却下、保留対象の指定、自己選択の4条件で比べました。自己選択の追試では、SIE役が[結果表全体を比較する方法](experiments/sie-nlsie-deferral/study/records/v34/r2)を提案し、交換後にNL-SIE役が[入力と結果表を一緒に扱う方法](experiments/sie-nlsie-deferral/study/records/v35/r3)を採用しました。各条件1組の言語モデルによる観察で、自己選択の優位は判定できません。

## [追加実験　AIは実験結果を見て、自分で問いを変えられるか](experiments/autonomous-research/)

3つのエージェントに各3回の実験を任せました。6回の切り替えのうち、研究内で問いや介入方法が変わったのは **5回**（境界例を除くと4回）、異分野への転用は **0回** でした。[追加の担当が264型の全34,716組を比較](experiments/autonomous-research/study/D/result1.md)し、他の担当が次に試そうとしていた予想を反証しました。

## [追加実験　同じ一次情報を引用した100本と、元論文の撤回](experiments/retraction/)

同じ誤りを引用した100本を、元論文の撤回後も独立した根拠として数えると、この設定では32回の追加観測でも全7,920件で誤答が続きました。引用元をたどって支持を取り消すと、誤った根拠が消え、判断は何も観測していない状態に戻りました。撤回直後の **56.97%**（4,512件）は、観測なしで多数派の答えを選んだ場合と同じ件数です。その後の観測で正答が増え、28回目に全件が正解しました。一方、[5本の引用を見落とした条件](experiments/retraction/summary.csv)では、最後に対象を直接測り直しても **62.42%** が誤答でした。合成回路で撤回後の支持数を指定した比較です。

## [追加実験　どこを否定すると、次に選ぶ質問が変わるか](experiments/sie-nlsie-negation/)

SIEとNL-SIEを使い、単独と二人組の7方式で最大4問を選びました。候補が6〜49型残る5,216件で、二人が予想と観測結果を交換した場合、正しい型を確定できた割合は元の案を却下するだけで **67.09%**、誤りを1か所指摘すると **91.93%** でした。一方、[正しい指摘の後に質問が変わり、確定できなくなった54件](experiments/sie-nlsie-negation/counterexamples.csv)もありました。

## [追加実験　否定した後に、何が残るか](experiments/negation/)

誤答で合意した33,525履歴で、直前の指摘だけを覚えて正解を探しました。正解への到達率は、案を却下するだけで **74.93%**、間違った項目を1つ示すと **89.61%** でした。一方、理由を添えたときだけ誤答を繰り返す履歴も570件ありました。[誰の案への指摘かを記録しない場合](experiments/negation/origins.csv)と、[対象を入れ替えた場合](experiments/negation/binding.csv)も調べました。

## [追加実験　0 → ∞　消えた別解は復活するか](experiments/zero-to-infinity/)

[思考重力の実験](experiments/thought-gravity/)で正解を含む複数の案が重みを失った20,772系列に、元の誤答を再び反証する観測を渡しました。重み0の案に一度だけ全ての重みを移すと **92.75%** が正解に定着し、0が現れるたびに同じ操作をすると **0%** でした。重みを0の案だけに移さなくても、全候補を一度均等にするだけで同じ効果が出ます（反証を追加した全系列で、どちらも97.66%）。効いているのは、消えた案にもう一度重みを戻すことで、反転という操作そのものではありません。繰り返した場合は、最後の16回で全系列の[重み0の候補集合が周期2で交代](experiments/zero-to-infinity/cycles_summary.csv)しました。

## [追加実験　正しい別解を選んでも、元の誤答に戻るのか](experiments/thought-gravity/)

32項目すべてに正しく答えられる別解を採用した21,135経路を調べました。元の誤答を初めだけ強く優遇した条件では復帰率は **0%**、毎回強く優遇した条件では **53.63%** でした。復帰は、113〜128回目の16回すべてで元と同じ32回答が単独首位になることです。[追試](experiments/thought-gravity/timing_summary.csv)では、同じ反証を渡す時期と、別解を再び選びやすくする効果を調べました。

## [追加実験　後から文脈を渡すと、一度固まった誤解は解けるか](experiments/delayed-context/)

合成回路の予測で、3回続けて誤答し、追加の4件だけで正解が決まる786件を調べました。小型モデルが履歴を引き継いで訂正できたのは **542件（68.96%）**、白紙から同じ4件を読んで正解したのは **704件（89.57%）** でした。誤答で絞る前の12,038件では、正解数は11,750件と11,752件でした。[順番だけ変えた比較と延長試験](experiments/delayed-context/)も収録しています。

## [追加実験　方針が変わり続けるとき、途中の記録は役に立つか](experiments/revision-continuity/)

[方針転換の入れ子](experiments/revision-continuity/01-nested-revision/)と[報酬条件の比較](experiments/revision-continuity/02-nested-revision-rewards/)に続き、[8主体の追跡](experiments/revision-continuity/03-operator-continuity/)を調べました。512回の更新後に同じ主体を識別する課題で、検査の総数をそろえ、最初と最後だけの観測と、8回おきの観測を比べました。1主体・1情報源あたりの検査が33,280回のとき、識別率は **14.45%から79.25%** に上がりました。2,080回では14.70%から12.35%に下がりました。

## [追加実験　指摘の規則が変わったとき、過去のどこを使えるか](experiments/rule-memory/)

[$A1](v0.7/mixed-reference/)から続く8つの実験です。誤りを見つける手がかりから、規則が変わった後の記憶の使い方までを調べました。

[最後の実験](experiments/rule-memory/08-selective-reuse/)では、30項目中15項目の優先順位を変え、変更時期も場所も知らせませんでした。過去の記録に時期ごとに重みを付ける方式から、同じ記録の中で項目ごとに重みを変えられる方式にすると、変更後64件の正答率は **29.73%から31.77%** に上がりました。別の24組でも28.86%から30.88%に上がりました。

## [v0.9　相手に求めた検証を自分にも行うとどうなるか](v0.9/)

TruthSayingEngineの自己適用という考え方を、二人の予測を選ぶ実験に移しました。検証前の案から選ぶと、相手だけを検証した場合に比べ、毎回両者を検証した場合の全問正解率は **67.30%から67.79%** に上がりました。予測が異なった試行（全体の2.51%）に限ると、52.33%から71.81%に上がりました。訂正済みの案から選ぶ場合は、全体の差が0.017ポイントに縮まりました。

## [v0.8　記憶を制限しても、次の質問を学べるか](v0.8/)

480回路で、16回の質問から残り16問を予測しました。履歴を直接参照できない小型モデルでも、回答に合わせて質問を選ぶと、別の回路の質問列を使う場合より正答率が8.82ポイント上がりました。記憶制約による性能向上は確認できませんでした。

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

#### [追加実験　16件の研究を番号の余りで分けると、似た手法が集まるか](experiments/repository-mod/)

16件を50万回並べ替えて、mod 2〜15を調べました。mod 7の手法の類似度は0.1639、無作為な並びの平均は0.1643でした。どの分け方にも偶然を超える集中は確認できませんでした。上の12人の実験とは別の、研究記録を使った探索的な分析です。

#### [RSSI — Ordered Reachability and Intermediate Deletion](experiments/rssi-ordered-reachability/)

同じ16件から中間の研究を1件ずつ外し、最後の研究を受理できるか調べました。手法の共通度が25%以上なら進む条件では、R08とR12のどちらを外しても止まりました。中間14件の残し方を全16,384通り試すと、R08を通らずに届く例は1,024通りありました。R12を通らずに届く例はありませんでした。許容幅を広げると、R12にも迂回路ができます。

#### [RSSI — Functional Bridge Ablation（Logic Hybrid Engine）](experiments/lhe-bridge/)

R12（Logic Hybrid Engine）のどの機能が前後の研究をつなぐのでしょうか。前回と同じ順序・共通度25%以上の条件で、R12の4機能の残し方16通りを比較しました。グラフ計算・根拠の保持・介入選択をそろえた2通りでR15に届きました。6モジュールの機能の重なりと、保存済みの重みを使える場合の違いも調べました。

### [Series and Parallel](v0.7/series-and-parallel/)

二人の予測を一つにそろえる直列と、予測は別々のまま同じ所を聞く並列を比べました。質問18回、役割交換なしの400組で、最終誤り率は直列8.6823%、並列6.7734%、普通の質問6.6546%でした。並列が普通の質問より良かったのは188組です。

[自然に一致したときだけ再分岐する実験](v0.7/series-and-parallel/natural-agreement/)では、途中で合意を強制してから再分岐すると3.5509%、自然に一致したときに再分岐すると2.6554%でした。後者は前者を400組すべてで上回りました。

[EzRa](v0.7/series-and-parallel/ezra/)では、二人が同じ物を別の言葉で呼ぶ場合を調べました。先に合意する説が負けたのは、最初から同じ言葉を話す世界で試したからかもしれない、というGeminiの反論がもとです。言葉が違うと、最終誤り率は、合意してから再分岐すると84.44%、自然に一致したときに再分岐すると84.54%で、ほとんど変わりませんでした。途中1の強制合意の93.1%では、相手の言葉を間違えて覚えたままでした。18回の質問のうち2回だけ同じ所を一緒に見ると、32.73%まで下がりました。

### [$A1](v0.7/mixed-reference/)

表計算の複合参照。蹴った案の合っている所を1つだけ残し、残りを替えながら正解の回路を探します。案5本を含めて8本見るうちに着いた割合は、目立つ所を残して作りを替えると75.3%と82.9%（似た案とばらばらの案）、違う所を無作為に1つ言うと57.2%と60.7%でした。残す所が無作為だと9〜29%です。「作りを替える」は、最初の結果を見てから足した探索的な比較です。

[=DISTILLATION($A1)](v0.7/mixed-reference/distillation/)では、「合っている」という指摘だけでなく、その指摘の選ばれ方まで使う場合を比べました。5案がすべて外れたあと、3案以内に着いた割合は、無作為に選ぶだけでも55.8%から93.6%、69.0%から99.4%に上がりました（似た案とばらばらの案）。「作りを替える」の優位は、指摘だけなら19.0と14.9ポイントありましたが、選ばれ方まで使うと確認できませんでした。モデルの蒸留ではなく、論理回路の計算です。

[Neti Neti](v0.7/mixed-reference/neti-neti/)では、蹴る理由を案に対してだけ言える場合を調べました。正解に着くまでに見た本数は、案があると平均14.1〜16.6本、案も理由もないと112.9本です。ネットで見つけたものにも理由を言えるなら逆で、案なしの6.6本が、案ありの8.0〜8.2本より早く着きました。

### [Narcissistic Resonance](v0.7/narcissistic-resonance/)

「誰よりも優れていたい」という望みを実験にしました。全員が同じ記録を見て、望みだけを変えて答えを選びます。優れていたい人は、優れる回が5.6%から28.9%に増えますが、負ける回も5.6%から42.9%に増えます（相手は正しくありたい人）。「誰にも負けたくない」人は逆に固まり、質問の数は誰の答えも見ない場合とほとんど変わりません。5人の中に優れていたい人が1人混ざると、正解が決まるまでの質問は9.77から8.60に減りました。人の性格を測ったものではなく、論理回路の計算です。

## [v0.6　圧縮後の再探索と操作順序](v0.6/)

480回路を使い、最初の6手を終えた後にどの情報を残せば、通常出力と介入可否を推定できるか調べました。代表回路と質問番号2個を残すと478回路、4個では480回路で全32問に正解しました。質問をすべて捨てて再出発した場合は437回路でした。

[初回実験](v0.6/original/) · [追試と再現手順](v0.6/) · [再探索で悪化した5件](v0.6/loss.csv)

### [1ビット記憶の追試](v0.6/memory/)

代表回路も質問番号も捨て、固定分業で第二節の順序を反転しました。個別回答1個では最高476回路、複数回答の偶奇を1ビット残すと63組中3組で480回路すべての32問に正解しました。共通辞書と追加10手を利用し、同じ480回路で保存する組を探索・評価しています。

### [質問の選び方の追試](v0.6/questions/)

代表回路を1つに決めると、外れていた281回路のうち84回路は、残り10問を使っても間違いに気づきませんでした。履歴に合う候補の答えが割れる質問を選ぶと、見逃しは0になりました。

### [答えを1つに決めた二者](v0.6/pair/)

各人が一つの予測を出し、食い違う所を質問します。最初の6問のあとに残る候補は2〜14件です。480件中446件では別の予測を選べました。残り34件では全候補が32問すべてに同じ答えを出しました。別の予測があるときにそれを選ぶと、見逃しは84から0になりました。追加の対照では、担当範囲だけで予測が一致した場合と、全32問で一致した場合を分けて調べました。ただし、一人でも候補を捨てずに持ち続けると、480回路すべてで全32問に正解します（[質問の選び方の追試](v0.6/questions/)の retain）。見逃しが0になったのは、二人だからというより、別の候補を消さなかったためと考えられます。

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

全体の検査はLinux上のPython 3.12、GCCとOpenMPを想定しています。WindowsではWSL上のLinuxを使えます。v0.5ではNumPy、SciPy、pandasを、v0.8とv0.9ではNumPyを使います。各実験の再計算は結果を上書きするので、保存版と比べるときはコピーで実行してください。

```sh
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tools/verify.py
```

[一括検査](tools/verify.py)は照合値、CSV、Markdownの相対リンク、PythonとCのビルドを確認します。保存結果の検算は一時コピーで行います。検証には通常のPythonを使ってください。検査が省略される `-O` と `PYTHONOPTIMIZE=1` は明示的に拒否します。

| 対象 | 実行する場所 | コマンド |
|---|---|---|
| 全体の検査 | ルート | `python tools/verify.py` |
| [Arise と極論の4実験](experiments/arise-stimulus/) | experiments/arise-stimulus | `python -B check.py` で4つのZIP、展開した342ファイル、主要集計を照合 |
| [自己参照と研究方法の選択](experiments/self-reference/) | experiments/self-reference | `python -B check.py` で初期集計、8件のZIP、9履歴と全900件を照合 |
| A〜FとQの全件再計算・14表の照合 | ルート | `python tools/verify.py --regenerate` |
| v0.5 | ルート | `python reproduce.py` の後に `python check.py` |
| [v0.6](v0.6/) | v0.6 | `python follow.py` |
| [初回](v0.6/original/) | v0.6/original | `python run.py` の後に `python check.py` |
| [記憶](v0.6/memory/) | v0.6/memory | `python bits.py` の後に `python check_bits.py` |
| [質問](v0.6/questions/) | v0.6/questions | `python verify.py` |
| [二者](v0.6/pair/) | v0.6/pair | `python pair.py` の後に `python check_pair.py` |
| v0.7 各実験 | 各実験のディレクトリ | `python run.py` の後に `python check.py` |
| [=DISTILLATION($A1)](v0.7/mixed-reference/distillation/) | v0.7/mixed-reference/distillation | `python run_main.py`、`python run_supplement.py` の後に `python check.py` |
| [追加対照Q](v0.7/series-and-parallel/natural-agreement/question-only/) | natural-agreement | `python question_only.py` の後に `python check_question_only.py` |
| [Logic Hybrid Engineの機能除外](experiments/lhe-bridge/) | experiments/lhe-bridge | `python check.py` で再計算と全列挙による検算 |
| [RSSIの順序付き到達性](experiments/rssi-ordered-reachability/) | experiments/rssi-ordered-reachability | `python check.py` で再計算と独立検算 |
| [16件の剰余分類](experiments/repository-mod/) | experiments/repository-mod | `python check.py` で一時コピーから再計算・照合 |
| [数学の証明から、自分と世界の見分け方を変えるまで](experiments/proof-to-self-identification/) | experiments/proof-to-self-identification | `python -B check.py` で10本のZIP、主要な集計、実験間の引き継ぎを照合 |
| [Bit Triangle Minimum](experiments/bit-triangle-minimum/) | experiments/bit-triangle-minimum | `python -B check.py` で配布物と集計を照合。`python -B check.py --full` で全結果を再計算して比較 |
| [観察から学ぶ5実験](experiments/observation-transfer/) | experiments/observation-transfer | `python -B check.py` でZIP・集計と実験間の基準を照合。再計算手順は実験一覧に掲載 |
| [Gemini Analysis Switch](experiments/gemini-analysis-switch/) | experiments/gemini-analysis-switch | コピー先で `python -B summarize.py`、`python -B report.py` の順に実行。保存済みの判定から表とレポートを再生成 |
| [観測・演算・制御の分離](experiments/three-abilities/) | experiments/three-abilities | コピー先で `python -B experiment.py` と `python -B probe.py` を実行して3表を再生成（依存関係は実験ページ参照） |
| [保留対象の自己選択・SIE × NL-SIE](experiments/sie-nlsie-deferral/) | experiments/sie-nlsie-deferral | `python -B check.py` で12組の記録、64判定、有限例、HTML、ZIPを照合 |
| [自律的な研究課題の選択](experiments/autonomous-research/) | experiments/autonomous-research | `python -B check.py` で全10実験と判定記録、ZIPを照合 |
| [100本の引用と撤回](experiments/retraction/) | experiments/retraction | `python -B check.py` で全履歴と集計を照合。再計算はZIPを展開して `python -B run.py` |
| [否定後の質問選び・SIE × NL-SIE](experiments/sie-nlsie-negation/) | experiments/sie-nlsie-negation | `python check.py` で配布物と集計を検査。`python check.py --join` で全ログ版を復元 |
| [否定と探索・帰属・収束](experiments/negation/) | experiments/negation | `python check.py` でZIPと主要集計を検査。展開後に `python -B run.py` で再計算 |
| [0 → ∞ と別解の復活](experiments/zero-to-infinity/) | experiments/zero-to-infinity | `python check.py` でZIPと主要な集計を検査。展開後に `python -B run.py` で再計算 |
| [思考重力と別解の維持](experiments/thought-gravity/) | experiments/thought-gravity | `python check.py` でZIPと52条件の集計を検査。展開後に `python -B run.py` で主実験と追試を再計算 |
| [誤収束後の文脈追加](experiments/delayed-context/) | experiments/delayed-context | `python check.py` でZIPと主要結果を検査。展開後に `python reproduce.py` で再計算 |
| [方針転換と更新履歴の3実験](experiments/revision-continuity/) | experiments/revision-continuity | `python check.py` でZIPと主要な集計を検査。各ZIPの `python reproduce.py` で全件再計算 |
| [指摘規則と記憶の8実験](experiments/rule-memory/) | experiments/rule-memory | `python check.py` でZIPと主要な集計を検査。個別の再現手順は各実験のページに掲載 |
| [v0.9　自己適用](v0.9/) | v0.9 | `python check.py` で集計を検算、`python check.py --full` で回路から再計算 |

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
