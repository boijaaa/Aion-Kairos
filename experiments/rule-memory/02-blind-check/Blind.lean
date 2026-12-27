/- 誤収束検査の論理。Lean 4.13.0、標準ライブラリのみ。
   compatible は同一の公開履歴から見て可能な世界の集合。
   実際の目標が候補に含まれることが全ての保証の前提。 -/
set_option autoImplicit false
namespace Blind
variable {X Q : Type} (compatible : X → Prop) (pick : X)

theorem reject (outside : ¬ compatible pick) {truth : X} (valid : compatible truth) :
    pick ≠ truth := by
  intro eq
  exact outside (eq.symm ▸ valid)

theorem accept (unique : ∀ w, compatible w → w = pick)
    {truth : X} (valid : compatible truth) : truth = pick :=
  unique truth valid

/-- 公開履歴が同じなら警報 flag も同じ。正解と誤りの両方が可能なとき、
    どの真の応答に対しても判定の正しさを保証することはできない。 -/
theorem ambiguity (possible : compatible pick)
    (another : ∃ w, compatible w ∧ w ≠ pick) :
    ¬ ∃ flag : Prop, ∀ w, compatible w → (flag ↔ w ≠ pick) := by
  rintro ⟨flag, exactFor⟩
  obtain ⟨w, hw, diff⟩ := another
  exact ((exactFor pick possible).mp ((exactFor w hw).mpr diff)) rfl

/-- 追加観測で他の候補との違いを全て覆えば、元の推定の正誤を判定できる。 -/
theorem separating_questions (answer : X → Q → Bool) (ask : Q → Prop)
    (cover : ∀ w, compatible w → w ≠ pick → ∃ q, ask q ∧ answer w q ≠ answer pick q)
    {truth : X} (valid : compatible truth) :
    truth ≠ pick ↔ ∃ q, ask q ∧ answer truth q ≠ answer pick q := by
  constructor
  · exact cover truth valid
  · rintro ⟨q, _, mismatch⟩ eq
    exact mismatch (congrArg (fun x => answer x q) eq)
end Blind
