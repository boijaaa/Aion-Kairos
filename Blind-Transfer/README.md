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

### 分担

- 研究の着想・介入　boijaaa
- 実験実施・実装・執筆　ChatGPT
