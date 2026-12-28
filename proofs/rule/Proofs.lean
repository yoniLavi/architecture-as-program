/- The proofs of `Statements.lean`, checked by the proof gate (`make proof-of-rule`). -/
import Statements

open Statements

namespace Proofs

theorem same_reaches : SameReaches := by
  intro g ord asked listed rule code code' read late late' clock r r' stop stop' run run'
  intro i
  induction i using Nat.strongRecOn with
  | _ i ih =>
    intro lt lt' k ask
    have before : ∀ p : Place, p.1 < i → asked p.1 p.2 → r p.1 p.2 = r' p.1 p.2 :=
      fun p h a => ih p.1 h (Nat.lt_trans h lt) (Nat.lt_trans h lt') p.2 a
    have goes : Goes g r i ↔ Goes g r' i := by
      constructor
      · intro h c m
        rw [← before c.1 (ord.when i c m) (rule.when i k ask c m)]
        exact h c m
      · intro h c m
        rw [before c.1 (ord.when i c m) (rule.when i k ask c m)]
        exact h c m
    have s := run i lt
    have s' := run' i lt'
    by_cases h : Goes g r i
    · have h' := goes.mp h
      have same := clock i k ask
      cases l : late i with
      | true =>
        have l' : late' i = true := by rw [← same, l]
        obtain ⟨d, hd, e⟩ := s.spent h l
        obtain ⟨d', hd', e'⟩ := s'.spent h' l'
        have : d = d' := by rw [hd] at hd'; exact Option.some.inj hd'
        subst this
        rw [e k, e' k]
        cases w : d k with
        | lit v => rfl
        | of p => exact before p (ord.default i d k p hd w) (rule.default i k d p ask hd w)
      | false =>
        have l' : late' i = false := by rw [← same, l]
        cases f : g.fixed i k with
        | some w =>
          rw [s.held h l k w f, s'.held h' l' k w f]
          cases w with
          | lit v => rfl
          | of p => exact before p (ord.fixed i k p f) (rule.fixed i k p ask f)
        | none =>
          have on := rule.free i k ask f
          have given : (g.inputs i).map (fun p => r p.1 p.2)
              = (g.inputs i).map (fun p => r' p.1 p.2) :=
            List.map_congr_left fun p m => before p (ord.inputs i p m) (rule.inputs i on p m)
          rw [s.made h l k, s'.made h' l' k, given, read i on]
    · rw [s.idle h k, s'.idle (fun x => h (goes.mpr x)) k]

theorem small_closed : SmallClosed where
  when := by
    intro i k h c m
    rcases h with ⟨rfl, _⟩ | ⟨rfl, _⟩ | ⟨rfl, _⟩ <;> simp [small] at m
    subst m; simp [asked]
  fixed := by
    intro i k p h f
    rcases h with ⟨rfl, _⟩ | ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ <;> simp [small] at f <;>
      (subst f; simp [asked])
  free := by
    intro i k h f
    rcases h with ⟨rfl, _⟩ | ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ <;> simp [small] at f ⊢
  inputs := by intro i h p m; subst h; simp [small] at m
  default := by intro i k d p _ h; simp [small] at h

theorem without_the_contract : WithoutTheContract := by
  let g : Graph := { inputs := fun | 2 => [(1, 0)] | _ => [], when := fun _ => [],
                     fixed := fun _ _ => none, default := fun _ => none }
  refine ⟨g, fun _ _ _ => 0, fun i _ _ => if i = 0 then 0 else 1,
    fun _ _ => some 0, fun i _ => some (if i = 0 then 0 else 1), ?_, ?_, rfl, rfl, ?_⟩
  · intro i
    exact ⟨fun h => absurd (fun c m => by simp [g] at m) h, fun _ _ _ => rfl,
      fun _ _ _ _ f => by simp [g] at f, fun _ h => by simp at h⟩
  · intro i
    exact ⟨fun h => absurd (fun c m => by simp [g] at m) h, fun _ _ _ => rfl,
      fun _ _ _ _ f => by simp [g] at f, fun _ h => by simp at h⟩
  · simp

end Proofs
