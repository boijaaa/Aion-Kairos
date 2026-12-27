import Std

/-!
# Aion–Kairos　異なる表現に移したときの構造保存

Lean 4.13.0 と標準ライブラリのみで検査可能。
  lean AionKairos.lean
  lean --run AionKairos.lean
  lean --run AionKairos.lean inspect 448 18 307 13 185 7 6 19 88 21
  lean --run AionKairos.lean catalogue
  lean --run AionKairos.lean trace histories.txt

A は 480 個の回路番号、B は 32 問の応答をひとまとめにした語。
問い q は B の下位から 31-q 番目に対応する。
v0.7 mixed-reference の棄却と指摘を使う。生成過程の規則は why.py に従う。
このファイルは有限回路のモデルと、その一般化に関する証明を収める。
-/

set_option autoImplicit false
namespace AionKairos
universe u v

/-- 各世界で、対象を認める条件と、質問に対する観測を指定する。 -/
structure Species where
  Data : Type u
  Question : Type
  formula : Data → Prop
  observe : Data → Question → Bool

abbrev Object (s : Species.{u}) := { x : s.Data // s.formula x }

def ans {s : Species.{u}} (x : Object s) (q : s.Question) : Bool :=
  s.observe x.val q

/-- 翻訳案。対象の変換と質問番号の対応を分ける。保存性の証明はまだ持たない。 -/
structure Mutation (s : Species.{u}) (t : Species.{v}) where
  reconstruct : Object s → Object t
  rename : s.Question → t.Question
  back : t.Question → s.Question

variable {s : Species.{u}} {t : Species.{v}}

/-- どの質問も取り落とさず、実際の観測が一致するという検査条件。
    元の回路番号そのものを復元できるとは要求しない。 -/
structure Preserves (m : Mutation s t) : Prop where
  left : ∀ q, m.back (m.rename q) = q
  right : ∀ r, m.rename (m.back r) = r
  observations : ∀ (x : Object s) q,
    ans (m.reconstruct x) (m.rename q) = ans x q

/-- 観測が異なる二対象を、一つのものへ潰した変換は不合格。 -/
theorem cannot_collapse {m : Mutation s t} (h : Preserves m)
    {x y : Object s} {q : s.Question} (diff : ans x q ≠ ans y q) :
    m.reconstruct x ≠ m.reconstruct y := by
  intro eq
  apply diff
  rw [← h.observations x q, ← h.observations y q, eq]

/-- 棄却案と「ここは合っている」と指摘された位置。 -/
structure Clue (s : Species.{u}) where
  rejected : Object s
  place : s.Question

def send (m : Mutation s t) (e : Clue s) : Clue t :=
  ⟨m.reconstruct e.rejected, m.rename e.place⟩

/-- 公開母集団の頻度。同じ応答語に移る回路も一つずつ数える。 -/
def freq (pop : List (Object s)) (q : s.Question) (b : Bool) : Nat :=
  pop.countP fun x => ans x q == b

def agrees (x p : Object s) (q : s.Question) : Prop := ans x q = ans p q

/-- match は指摘の一致と、棄却案とはどこかで違うことを両方要求する。 -/
def matchesClue (x : Object s) (e : Clue s) : Prop :=
  agrees x e.rejected e.place ∧ ¬ (∀ q, agrees x e.rejected q)

/-- 定数の質問を除外し、候補と棄却案が一致する場所を取る。 -/
def eligible (pop : List (Object s)) (x p : Object s) (q : s.Question) : Prop :=
  agrees x p q ∧ 0 < freq pop q false ∧ 0 < freq pop q true

/-- 未使用の質問を優先する。使用状況が同じなら、同じ答えを出す回路数が
    少ない方を優先する。同率はすべて認める。 -/
def atLeastAsGood (pop : List (Object s)) (used : List s.Question)
    (x : Object s) (q j : s.Question) : Prop :=
  (q ∉ used ∧ j ∈ used) ∨
  ((q ∈ used ↔ j ∈ used) ∧ freq pop q (ans x q) ≤ freq pop j (ans x j))

def selectable (pop : List (Object s)) (used : List s.Question)
    (x : Object s) (e : Clue s) : Prop :=
  eligible pop x e.rejected e.place ∧
  ∀ j, eligible pop x e.rejected j → atLeastAsGood pop used x e.place j

inductive Mode where
  | matchOnly
  | replay

def accepts (mode : Mode) (pop : List (Object s)) (used : List s.Question)
    (x : Object s) (e : Clue s) : Prop :=
  matchesClue x e ∧ (mode = .replay → selectable pop used x e)

/-- 全手に一つの x を使う。各手の選択可否はその手より前の履歴だけから判定する。 -/
def survives (mode : Mode) (pop : List (Object s)) (x : Object s)
    (used : List s.Question) : List (Clue s) → Prop
  | [] => True
  | e :: es => accepts mode pop used x e ∧ survives mode pop x (e.place :: used) es

/-- どの履歴でも同じ候補が残るための必要十分条件。任意の過去を起点にできる
    条件下では、候補ごとの一手の受理判定が一致すればよく、かつそれが必要。
    二つの母集団を独立に与えられる。 -/
theorem history_iff_step (m : Mutation s t) (mode : Mode)
    (pa : List (Object s)) (pb : List (Object t)) :
    (∀ x used es, survives mode pb (m.reconstruct x) (used.map m.rename)
        (es.map (send m)) ↔ survives mode pa x used es) ↔
    (∀ x used e, accepts mode pb (used.map m.rename) (m.reconstruct x)
        (send m e) ↔ accepts mode pa used x e) := by
  constructor
  · intro h x used e
    simpa [survives] using h x used [e]
  · intro step x used es
    induction es generalizing used with
    | nil => simp [survives]
    | cons e es ih =>
      simp only [List.map_cons, survives, step]
      exact and_congr Iff.rfl (ih (e.place :: used))

/-- 同じ世界内で公開度数を変えた場合。情報を持つ質問と、同率を含む希少度の
    順序が同じなら、母集団の大きさが異なっても判定は保存される。十分条件。 -/
theorem same_order_suffices (pa pb : List (Object s))
    (support : ∀ q b, 0 < freq pa q b ↔ 0 < freq pb q b)
    (order : ∀ q b j c, freq pa q b ≤ freq pa j c ↔ freq pb q b ≤ freq pb j c)
    (mode : Mode) (x : Object s) (used : List s.Question) (es : List (Clue s)) :
    survives mode pa x used es ↔ survives mode pb x used es := by
  induction es generalizing used with
  | nil => simp [survives]
  | cons e es ih =>
    simp only [survives, accepts, selectable, eligible, atLeastAsGood, support, order, ih]

namespace Preserves
variable {m : Mutation s t} (h : Preserves m)
include h

theorem all_questions (P : t.Question → Prop) :
    (∀ b, P b) ↔ ∀ a, P (m.rename a) := by
  constructor
  · intro f a
    exact f _
  · intro f b
    simpa only [h.right] using f (m.back b)

theorem seen (q : s.Question) (used : List s.Question) :
    m.rename q ∈ used.map m.rename ↔ q ∈ used := by
  rw [List.mem_map]
  constructor
  · rintro ⟨u, hu, eq⟩
    have e : u = q := by simpa only [h.left] using congrArg m.back eq
    exact e ▸ hu
  · exact fun hq => ⟨q, hq, rfl⟩

theorem frequencies (pop : List (Object s)) (q : s.Question) (b : Bool) :
    freq (pop.map m.reconstruct) (m.rename q) b = freq pop q b := by
  unfold freq
  rw [List.countP_map]
  apply List.countP_congr
  intro x _
  simp only [Function.comp_apply, h.observations]

theorem agreement (x p : Object s) (q : s.Question) :
    agrees (m.reconstruct x) (m.reconstruct p) (m.rename q) ↔ agrees x p q := by
  simp only [agrees, h.observations]

theorem matching (x : Object s) (e : Clue s) :
    matchesClue (m.reconstruct x) (send m e) ↔ matchesClue x e := by
  unfold matchesClue
  rw [h.all_questions]
  simp only [send, h.agreement]

theorem eligibility (pop : List (Object s)) (x p : Object s) (q : s.Question) :
    eligible (pop.map m.reconstruct) (m.reconstruct x) (m.reconstruct p) (m.rename q)
      ↔ eligible pop x p q := by
  simp only [eligible, h.agreement, h.frequencies]

theorem ranking (pop : List (Object s)) (used : List s.Question)
    (x : Object s) (q j : s.Question) :
    atLeastAsGood (pop.map m.reconstruct) (used.map m.rename) (m.reconstruct x)
      (m.rename q) (m.rename j) ↔ atLeastAsGood pop used x q j := by
  simp only [atLeastAsGood, h.seen, h.observations, h.frequencies]

theorem selection (pop : List (Object s)) (used : List s.Question)
    (x : Object s) (e : Clue s) :
    selectable (pop.map m.reconstruct) (used.map m.rename) (m.reconstruct x) (send m e)
      ↔ selectable pop used x e := by
  unfold selectable
  rw [h.all_questions]
  simp only [send, h.eligibility, h.ranking]

/-- 任意長の履歴で、翻訳の前後に同じ判定が出る。 -/
theorem history (mode : Mode) (pop : List (Object s)) (x : Object s)
    (used : List s.Question) (es : List (Clue s)) :
    survives mode (pop.map m.reconstruct) (m.reconstruct x) (used.map m.rename)
      (es.map (send m)) ↔ survives mode pop x used es := by
  induction es generalizing used with
  | nil => simp [survives]
  | cons e es ih =>
    simp only [List.map_cons, survives, accepts, h.matching, h.selection]
    exact and_congr Iff.rfl (ih (e.place :: used))

/-- すべてのB対象がA由来なら、残存集合そのものがAの残存集合の像になる。
    毎回違う証人に差し替えることはできない。 -/
theorem image_exact (cover : ∀ y, ∃ x, m.reconstruct x = y)
    (mode : Mode) (pop : List (Object s)) (es : List (Clue s)) (y : Object t) :
    survives mode (pop.map m.reconstruct) y [] (es.map (send m)) ↔
      ∃ x, m.reconstruct x = y ∧ survives mode pop x [] es := by
  constructor
  · intro hy
    obtain ⟨x, rfl⟩ := cover y
    exact ⟨x, rfl, (h.history mode pop x [] es).mp hy⟩
  · rintro ⟨x, rfl, hx⟩
    exact (h.history mode pop x [] es).mpr hx

end Preserves
end AionKairos

namespace AionKairos
namespace MixedReference

/-- A の質問番号は 0..31。B は下位から番号を付けたビットを使う。 -/
structure Slot where
  bit : Fin 32
  deriving DecidableEq, Repr

def flip (q : Fin 32) : Fin 32 := ⟨31 - q.val, by omega⟩

theorem flip_twice (q : Fin 32) : flip (flip q) = q := by
  apply Fin.ext
  simp only [flip]
  omega

/-- 2入力のゲート。偽で AND、真で OR を選ぶ。 -/
def gate (isOr a b : Bool) := if isOr then a || b else a && b

def firstPairs := #[(0,1), (0,2), (0,3), (1,2), (1,3), (2,3)]
def secondPairs := #[(0,1), (0,2), (0,3), (0,4), (1,2), (1,3), (1,4), (2,3), (2,4), (3,4)]

/-- 回路番号は組み合わせの辞書順。flipGate は 0 が通常、1 と 2 が各内部ゲート反転。 -/
def output (c input flipGate : Nat) : Bool :=
  let a := firstPairs[(c / 80) % 6]!
  let b := secondPairs[(c / 8) % 10]!
  let atPin := fun i => Nat.testBit input (3 - i)
  let z := gate (c.testBit 2) (atPin a.1) (atPin a.2) != (flipGate == 1)
  let read := fun i => if i == 4 then z else atPin i
  let y := gate (c.testBit 1) (read b.1) (read b.2) != (flipGate == 2)
  gate (c.testBit 0) z y

/-- 最初の16問は通常出力、後の16問は内部のどちらかを反転して出力を変えられるか。 -/
def answer (c q : Nat) : Bool :=
  let i := q % 16
  let v := output c i 0
  if q < 16 then v else v != output c i 1 || v != output c i 2

/-- f の先頭 n ビットを下位から順に詰める。 -/
def pack (f : Nat → Bool) : Nat → Nat
  | 0 => 0
  | n+1 => 2 * pack (fun i => f (i+1)) n + (f 0).toNat

theorem unpack (f : Nat → Bool) (n i : Nat) (hi : i < n) :
    (pack f n).testBit i = f i := by
  induction n generalizing f i with
  | zero => omega
  | succ n ih =>
    rw [pack]
    cases i with
    | zero =>
      rw [Nat.testBit_zero]
      cases f 0 <;> simp <;> omega
    | succ i =>
      rw [Nat.testBit_succ]
      have half (a : Nat) (b : Bool) : (2*a + b.toNat) / 2 = a := by
        cases b <;> simp <;> omega
      rw [half]
      exact ih (fun j => f (j+1)) i (by omega)

def encode (c : Nat) : Nat := pack (fun b => answer c (31-b)) 32

def A : Species where
  Data := Nat
  Question := Fin 32
  formula := fun c => c < 480
  observe := fun c q => answer c q.val

structure Response where
  bits : Nat
  deriving DecidableEq, Repr

/-- B の要素は応答語。存在証明は Prop であり、計算時に回路番号を取り出して使えない。 -/
def B : Species where
  Data := Response
  Question := Slot
  formula := fun w => ∃ c : Object A, encode c.val = w.bits
  observe := fun w j => w.bits.testBit j.bit.val

def bridge : Mutation A B where
  reconstruct := fun c => ⟨⟨encode c.val⟩, c, rfl⟩
  rename := fun q => ⟨flip q⟩
  back := fun j => flip j.bit

theorem bridge_ok : Preserves bridge := by
  constructor
  · exact flip_twice
  · intro j
    cases j with
    | mk b => exact congrArg Slot.mk (flip_twice b)
  · intro x q
    change (encode x.val).testBit (flip q).val = answer x.val q.val
    unfold encode
    rw [unpack _ _ _ (flip q).isLt]
    change answer x.val (flip (flip q)).val = _
    rw [flip_twice]

theorem all_from_A (y : Object B) : ∃ x, bridge.reconstruct x = y := by
  obtain ⟨x, hx⟩ := y.property
  exact ⟨x, Subtype.ext (congrArg Response.mk hx)⟩

def catalogue : List (Object A) :=
  (List.range 480).attach.map fun i => ⟨i.val, List.mem_range.mp i.property⟩

/-- 主定理。全480回路を母集団とし、重複を重みとして引き継ぐ。
    任意の手数で、Bの許容候補はAの許容候補の像にちょうど一致する。 -/
theorem mutation_consistency (mode : Mode) (es : List (Clue A)) (y : Object B) :
    survives mode (catalogue.map bridge.reconstruct) y [] (es.map (send bridge)) ↔
      ∃ x, bridge.reconstruct x = y ∧ survives mode catalogue x [] es :=
  bridge_ok.image_exact all_from_A mode catalogue es y

/-- 翻訳後も同じ正解を残せるか。元で規則と整合した履歴が前提。 -/
theorem target_survives (mode : Mode) (target : Object A) (es : List (Clue A))
    (valid : survives mode catalogue target [] es) :
    survives mode (catalogue.map bridge.reconstruct) (bridge.reconstruct target) []
      (es.map (send bridge)) :=
  (mutation_consistency mode es _).mpr ⟨target, rfl, valid⟩

set_option maxRecDepth 4096
set_option maxHeartbeats 1600000

/-- 質問の読み替えを外す。座標は全単射でも観測が変わる。 -/
def untranslated : Mutation A B :=
  { bridge with rename := fun q => ⟨q⟩, back := fun j => j.bit }

theorem untranslated_fails : ¬ Preserves untranslated := by
  intro ok
  have h := ok.observations ⟨(0 : Nat), by simp [A]⟩ (0 : Fin 32)
  exact (by decide : (encode 0).testBit 0 ≠ answer 0 0) h

/-- 回路 2 と 4 は異なるが、介入の16問も含めた応答語が同じになる。 -/
theorem no_id_decoder :
    ¬ ∃ decode : Object B → Object A, ∀ x, decode (bridge.reconstruct x) = x := by
  rintro ⟨decode, h⟩
  let a : Object A := ⟨(2 : Nat), by simp [A]⟩
  let b : Object A := ⟨(4 : Nat), by simp [A]⟩
  have same : bridge.reconstruct a = bridge.reconstruct b :=
    Subtype.ext (congrArg Response.mk (by decide : encode 2 = encode 4))
  have eq : a = b := by rw [← h a, ← h b, same]
  exact (by decide : (2 : Nat) ≠ 4) (congrArg Subtype.val eq)

/-- 通常16問だけにすると、介入の成否を判別できない反例がある。 -/
theorem output_only_fails :
    pack (answer 0) 16 = pack (answer 1) 16 ∧ answer 0 16 ≠ answer 1 16 := by
  decide

end MixedReference
end AionKairos

/- Unified Universe の補助実験
   Julia の [1,2,3] .+ ε では、各宇宙内で三成分に同じ ε が加わる。
   入力は 0.01 単位の整数で表す。出力の単位を 1/(100D) とすれば、
   整数 k 倍の計算は正の有理倍率 k/D に対応する（D は正の整数）。
   ここで調べるのは共通の平行移動と倍率の性質であり、
   Julia の乱数、浮動小数点の丸め、exp(1.0) 自体は検証しない。 -/
namespace UnifiedUniverse

structure Raw where
  x : Int
  y : Int
  z : Int

structure Linked where
  left : Int
  middle : Int
  right : Int

def shifted (d : Int) : Raw := ⟨100+d, 200+d, 300+d⟩

def transport (k : Int) (a : Raw) : Linked := ⟨k*a.x, k*a.y, k*a.z⟩

def hasShape (k : Int) (b : Linked) : Prop :=
  b.middle - b.left = k*100 ∧ b.right - b.middle = k*100

/- 出力の二つの差が正しいことと、入力の三成分が同じずれから
   生成できることは同値。倍率が 0 だと逆向きは成立しない。 -/
theorem shape_iff (k : Int) (hk : 0 < k) (a : Raw) :
    hasShape k (transport k a) ↔ ∃ d, a = shifted d := by
  have hn : k ≠ 0 := by omega
  cases a with
  | mk x y z =>
    simp only [hasShape, transport, ← Int.mul_sub, Int.mul_eq_mul_left_iff hn,
      shifted, Raw.mk.injEq]
    constructor
    · intro h
      exact ⟨x - 100, by omega⟩
    · rintro ⟨d, h⟩
      omega

theorem ten_preserved (k : Int) (hk : 0 < k) (d : Fin 10 → Int) :
    ∀ i, hasShape k (transport k (shifted (d i))) :=
  fun i => (shape_iff k hk _).mpr ⟨d i, rfl⟩

/- 平均の比較には、割り算による丸めを避けて各列の総和を使う。 -/
def total (f : Fin 10 → Int) : Int :=
  f 0 + f 1 + f 2 + f 3 + f 4 + f 5 + f 6 + f 7 + f 8 + f 9

def sameMean (a b : Fin 10 → Linked) : Prop :=
  total (fun i => (a i).left) = total (fun i => (b i).left) ∧
  total (fun i => (a i).middle) = total (fun i => (b i).middle) ∧
  total (fun i => (a i).right) = total (fun i => (b i).right)

/- 中央だけを 5 件ずつ +0.01 と −0.01 ずらす。 -/
def broken (i : Fin 10) : Raw :=
  ⟨100, if i.val < 5 then 201 else 199, 300⟩

theorem same_mean_all_broken (k : Int) (hk : 0 < k) :
    sameMean (fun i => transport k (broken i)) (fun _ => transport k (shifted 0)) ∧
    (∀ i, ¬ hasShape k (transport k (broken i))) := by
  constructor
  · simp only [sameMean, total, broken, shifted, transport, ← Int.mul_add]
    exact ⟨rfl, rfl, rfl⟩
  · intro i
    rw [shape_iff k hk]
    simp only [broken, shifted, Raw.mk.injEq]
    rintro ⟨d, h⟩
    split at h <;> omega

end UnifiedUniverse

/-!
## 実行検査
証明に使った encode から全表を生成する。各履歴の候補集合は、昇順に並べた
応答語のインデックスをビット位置に使って書き出す。Python と各集合を照合できる。
以下の高速な有限計算と Python 実装との一致は実行検査で確認する。
-/
namespace AionKairos.Checks
open MixedReference

def words : List Nat := catalogue.map (fun x => ((bridge.reconstruct x).val : Response).bits)
def profiles : List Nat := words.eraseDups.mergeSort
def allMask : Nat := (1 <<< profiles.length) - 1

def ones (pop : List Nat) (b : Nat) : Nat := pop.countP fun w => w.testBit b

def freqAt (n numOnes : Nat) (p : Nat) (b : Nat) : Nat :=
  if p.testBit b then numOnes else n-numOnes

/-- ビット位置ごとに、提案と同じ答えになる候補をまとめておく。 -/
structure Row where
  keep : Nat
  same : Array Nat
  weighted : Array Nat
  uniform : Array Nat
  deriving Inhabited

def rows : Array Row := Id.run do
  let bits := List.range 32
  let cnt := (bits.map (ones words)).toArray
  let uni := (bits.map (ones profiles)).toArray
  let on := (bits.map (fun b => profiles.enum.foldl (fun acc iw =>
    if iw.2.testBit b then acc ||| (1 <<< iw.1) else acc) (0 : Nat))).toArray
  return (profiles.enum.map (fun iw => ({
    keep := allMask ^^^ (1 <<< iw.1)
    same := (bits.map (fun b => if iw.2.testBit b then on[b]! else allMask ^^^ on[b]!)).toArray
    weighted := (bits.map (fun b => freqAt words.length cnt[b]! iw.2 b)).toArray
    uniform := (bits.map (fun b => freqAt profiles.length uni[b]! iw.2 b)).toArray
  } : Row))).toArray

/-- A の回路番号を B の応答語のインデックスへ移す入口。 -/
def toB : Array Nat := (words.map (fun w => profiles.indexOf w)).toArray

/-- B での一手。入力に正解番号も配線もない。使用済みか、同じ回答を出す数、
    の順で比較する。指摘より優先順位が高い一致箇所を持つ候補を除外する。 -/
def update (row : Row) (bit seen pool : Nat) (replay uniform : Bool) : Nat := Id.run do
  let mut live := pool &&& row.keep &&& row.same[bit]!
  if !replay || live == 0 then return live
  let n := if uniform then profiles.length else words.length
  let cost := if uniform then row.uniform else row.weighted
  if cost[bit]! == n then return 0
  let old := seen.testBit bit
  for j in [:32] do
    if cost[j]! < n then
      let prev := seen.testBit j
      if (old && !prev) || (old == prev && cost[j]! < cost[bit]!) then
        live := live &&& (allMask ^^^ row.same[j]!)
  return live

/-- 各手で match、replay、重複の無視、番号の翻訳忘れの順に候補集合を記録する。 -/
def runTrace (pairs : Array Nat) : IO (Array Nat) := do
  if pairs.size == 0 || pairs.size % 2 != 0 then
    throw (IO.userError "provide one or more proposal/query pairs")
  let mut a := allMask
  let mut b := allMask
  let mut c := allMask
  let mut d := allMask
  let mut used := 0
  let mut unrenamed := 0
  let mut masks := #[]
  for i in [:pairs.size/2] do
    let p := pairs[2*i]!
    let q := pairs[2*i+1]!
    if p >= 480 || q >= 32 then throw (IO.userError "expected 0 <= p < 480 and 0 <= q < 32")
    let row := rows[toB[p]!]!
    let j := 31-q
    a := update row j used a false false
    b := update row j used b true false
    c := update row j used c true true
    d := update row q unrenamed d true false
    used := used ||| (1 <<< j)
    unrenamed := unrenamed ||| (1 <<< q)
    masks := (((masks.push a).push b).push c).push d
  return masks

def numbers (ss : List String) : IO (Array Nat) := do
  let ns ← ss.mapM (fun s => match s.toNat? with
    | some n => pure n
    | none => throw (IO.userError "expected a nonnegative integer"))
  return ns.toArray

def sizeOfPool (mask : Nat) : Nat :=
  (List.range profiles.length).countP fun i => mask.testBit i

def showPool (mask : Nat) : String :=
  let n := sizeOfPool mask
  if n == 1 then s!"1(word={profiles.toArray[mask.log2]!})" else toString n

def inspect (pairs : Array Nat) : IO Unit := do
  let masks ← runTrace pairs
  IO.println "step p q | match replay uniform untranslated"
  for i in [:pairs.size/2] do
    let counts := (masks.extract (4*i) (4*i+4)).toList.map showPool
    IO.println s!"{i+1} {pairs[2*i]!} {pairs[2*i+1]!} | {String.intercalate " " counts}"

def smoke : IO Unit := do
  unless words.length == 480 && profiles.length == 264 do
    throw (IO.userError "unexpected catalogue")
  let mut tested := 0
  let mut wrong := 0
  for cw in words.enum do
    for q in [:32] do
      let expected := answer cw.1 q
      if cw.2.testBit (31-q) != expected then throw (IO.userError "observation mismatch")
      if cw.2.testBit q != expected then wrong := wrong + 1
      tested := tested + 1
  unless tested == 15360 && wrong > 0 do throw (IO.userError "bad control")
  IO.println s!"A={words.length} B={profiles.length}  observations={tested}/{tested}  wrong_without_renaming={wrong}"
  let data := #[448,18,307,13,185,7,6,19,88,21]
  let masks ← runTrace data
  let target := toB[264]!
  unless masks[1]!.testBit target && !(masks[2]!.testBit target) do
    throw (IO.userError "missing the multiplicity counterexample")
  IO.println "Example: target 264, first clue (448,18). Weighted keeps the target, uniform loses it."
  IO.println "Question 11 vs 18, number of zero responses (480 circuits / 264 profiles)"
  for q in [11,18] do
    IO.println s!"q={q}  {words.length - ones words (31-q)} / {profiles.length - ones profiles (31-q)}"
  inspect data

end AionKairos.Checks
open AionKairos.Checks

def main (args : List String) : IO Unit := do
  match args with
  | [] => smoke
  | ["catalogue"] => for w in words do IO.println w
  | "inspect" :: ns => inspect (← numbers ns)
  | ["trace", path] =>
    for line in (← IO.FS.lines path) do
      let vals ← numbers (line.trim.splitOn " ")
      if vals.size != 12 || vals[0]! > 1 || vals[1]! >= 480 then
        throw (IO.userError "expected split, target and five proposal/query pairs")
      -- 正解番号と条件は読み飛ばす。
      let masks ← runTrace (vals.extract 2 vals.size)
      IO.println (String.intercalate " " (masks.toList.map toString))
  | _ => throw (IO.userError "expected catalogue, trace FILE or inspect P Q [P Q ...]")
