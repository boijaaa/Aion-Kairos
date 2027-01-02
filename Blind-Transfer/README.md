# Blind Structural Transfer

## 転写先を伏せた構造転写の比較実験

異なる研究領域に共通する数学的構造を、転写先も対応関係も与えずに再発見できるかを検証した。

16の独立したAIセッションを用い、研究者による二つの介入文の有無を比較した。

両群とも、観測を通過する別解から新しい識別条件を構成した。一方、元の研究履歴と同じ転写先に到達した回答は両群とも0/8だった。

この結果を踏まえ、構造を転写する操作と、転写先を選択する過程を区別して検討する。

[実験報告書](BlindTransfer.md) · [全40回答の比較（HTML）](BlindTransfer.html) · [実験記録・採点・検算コード（ZIP）](BlindTransfer.zip)

HTML はダウンロードしてブラウザで開けます。ZIP にも同じ報告書と HTML が含まれます。

### 比較の基準にした Lean 証明

[Lean-Formalizations の構造転写](https://github.com/boijaaa/Lean-Formalizations/tree/main/Transfer) では、筆算の反転行、鳥の手数、楕円曲線族の添字を、検査に対する応答で対応づけています。検査番号を指定した場合の [`Triad.commute`](https://github.com/boijaaa/Lean-Formalizations/blob/main/Transfer/proofs/Transfer.lean#L51) が、報告書の判定項目 T の基準です。

さらに、残った候補から次の検査を選ぶ場合の $T\circ F=G\circ T$ と任意回の反復は [`Loop.commute`・`Loop.all_rounds`](https://github.com/boijaaa/Lean-Formalizations/blob/main/Transfer/proofs/Loop.lean#L65-L73) で証明しています。この追加の結果は、比較実験での再現に必須とはしていません。

### 実験の条件

同系統のAIを会話履歴を引き継がない別々のセッションで実行し、8組に分けました。各組の一方にだけ、元の介入から抜き出した次の二句を両方とも提示しました。

> 最小観測条件の方法を使って  
> 残る別解から逆算して

第1問では筆算と鳥の実験だけを提示しました。第1答を保存した後、第2問では楕円曲線族の計算から得た法47の表を含む4件の匿名資料を追加しました。全16件が三進倍算を選び、法47の表を選んだ回答はありませんでした。このため、表を選んだ後にどこまで解けたかは測定できません。

主試験の32答に加え、前半4組に対し桁演算を主題から外す追加試験を実施しました。この8答は探索的な追試として別に集計しています。

### 構造転写に関連する5件の研究

同じ観測に合う別解をどう見つけるか。結論が一致したとき、そこへ至る証明や研究の進め方まで一致するか。この二つの問いを、次の研究でも扱いました。

| 研究 | 調べたこと |
| --- | --- |
| [生成規則を開示しない実験](../Rule-Refusal/) | 規則の開示を断られた後、AI はどんな観測や反例を考えたか。3セッションの初稿と改稿を比較します。 |
| [観測結果から圏と関手を識別する条件](https://github.com/boijaaa/Lean-Formalizations/tree/main/ObservationalIdentification) | 有限の観測ごとに説明が見つかるとき、全体に通用する説明も存在するか。Lean で成否の境界を調べました。 |
| [深い極の重みと対数体積の比較](https://github.com/boijaaa/Lean-Formalizations/tree/main/ClippedVolume) | 体積の比較が破れる可能性を、極の深さと重みから絞り込みます。局所評価などを仮定した十分条件を示しました。 |
| [局所情報から全素点での大域上界へ](../Research-Trajectory-Reconstruction/) | 先行資料から数学的な構成をどこまで再発見できるか。通常群と観測群の先行18稿と10周分の60稿を比較します。 |
| [元の証明を伏せた再構成実験](https://github.com/boijaaa/Lean-Formalizations/tree/main/ProofReconstruction) | 同じ定理を証明した6件で、場合分けや補題の選択まで元の証明と一致したかを調べました。 |

この5件は関連研究です。上の比較実験の採点や回答数には含めていません。

### 分担

- 研究の着想・介入　boijaaa
- 実験実施・実装・執筆　ChatGPT
