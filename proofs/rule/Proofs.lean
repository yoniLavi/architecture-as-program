/- The proofs of `Statements.lean`, checked by the proof gate (`make proof-of-rule`). -/
import Statements

open Statements

namespace Proofs

theorem same_reaches : SameReaches := by
  intro g ord asked listed rule serve code code' read late late' clock r r' stop stop' run run'
  intro i
  induction i using Nat.strongRecOn with
  | _ i ih =>
    intro lt lt' k ask
    have before : ∀ p : Place, p.1 < i → asked p.1 p.2 → r p.1 p.2 = r' p.1 p.2 :=
      fun p h a => ih p.1 h (Nat.lt_trans h lt) (Nat.lt_trans h lt') p.2 a
    have all : ∀ ps : List Place, (∀ p ∈ ps, p.1 < i) → (∀ p ∈ ps, asked p.1 p.2) →
        seen r ps = seen r' ps := fun ps o a =>
      List.map_congr_left fun p m => before p (o p m) (a p m)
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
          cases a : g.got i k with
          | true =>
            rw [s.answered h l k a, s'.answered h' l' k a,
              all _ (ord.written i) (rule.written i k ask a),
              all _ (ord.asks i) (rule.asks i k ask a)]
          | false =>
            have on := rule.free i k ask f a
            have same : given g r i = given g r' i := by
              refine List.map_congr_left fun p m => ?_
              cases u : g.used i p with
              | true => simpa [u] using before p (ord.inputs i p m) (rule.inputs i on p m u)
              | false => simp
            rw [s.made h l k, s'.made h' l' k, same, read i on]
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
    intro i k h f _
    rcases h with ⟨rfl, _⟩ | ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ <;> simp [small] at f ⊢
  asks := by intro i k _ h; simp [small] at h
  written := by intro i k _ h; simp [small] at h
  inputs := by intro i h p m; subst h; simp [small] at m
  default := by intro i k d p _ h; simp [small] at h

theorem without_the_contract : WithoutTheContract := by
  let g : Graph := { inputs := fun | 2 => [(1, 0)] | _ => [], when := fun _ => [],
                     used := fun _ _ => true, fixed := fun _ _ => none, got := fun _ _ => false,
                     asks := fun _ => [], written := fun _ => [], default := fun _ => none }
  let hand : Nat → Code := fun v i a _ => if i = 1 then v else (a.headD none).getD 0
  let ran : Nat → Run := fun v i _ => some (if i = 1 ∨ i = 2 then v else 0)
  have ok : ∀ v i, Step g (fun _ _ _ => 0) (hand v) (fun _ => false) (ran v) i := by
    intro v i
    refine ⟨fun h => absurd (fun c m => by simp [g] at m) h, fun _ _ k => ?_,
      fun _ _ _ _ f => by simp [g] at f, fun _ _ _ f => by simp [g] at f,
      fun _ h => by simp at h⟩
    match i with
    | 0 => simp [hand, ran, given, g]
    | 1 => simp [hand, ran]
    | 2 => simp [hand, ran, given, g]
    | n + 3 => simp [hand, ran, given, g]
  exact ⟨g, hand 0, hand 1, ran 0, ran 1, ok 0, ok 1,
    by intro i h; funext a k; simp [hand, h], rfl, by simp [ran]⟩

theorem without_what_is_used : WithoutWhatIsUsed := by
  let g : Graph := { inputs := fun | 1 => [(0, 0)] | _ => [], when := fun _ => [],
                     used := fun _ _ => true, fixed := fun _ _ => none, got := fun _ _ => false,
                     asks := fun _ => [], written := fun _ => [], default := fun _ => none }
  let hand : Nat → Code := fun v i a _ => if i = 0 then v else (a.headD none).getD 0
  let ran : Nat → Run := fun v i _ => some (if i ≤ 1 then v else 0)
  have ok : ∀ v i, Step g (fun _ _ _ => 0) (hand v) (fun _ => false) (ran v) i := by
    intro v i
    refine ⟨fun h => absurd (fun c m => by simp [g] at m) h, fun _ _ k => ?_,
      fun _ _ _ _ f => by simp [g] at f, fun _ _ _ f => by simp [g] at f,
      fun _ h => by simp at h⟩
    match i with
    | 0 => simp [hand, ran]
    | 1 => simp [hand, ran, given, g]
    | n + 2 => simp [hand, ran, given, g]
  exact ⟨g, hand 0, hand 1, ran 0, ran 1, ok 0, ok 1,
    by intro i h; funext a k; simp [hand, h], by simp [g], rfl, rfl, rfl, by simp [ran]⟩

theorem aside_closed : AsideClosed where
  when := by intro i k _ c m; simp [aside] at m
  fixed := by intro i k p _ f; simp [aside] at f
  asks := by intro i k _ h; simp [aside] at h
  written := by intro i k _ h; simp [aside] at h
  free := fun _ _ h _ _ => h
  inputs := by intro i _ p _ u; simp [aside] at u
  default := by intro i k d p _ h; simp [aside] at h

theorem without_who_wrote : WithoutWhoWrote := by
  let g : Graph := { inputs := fun _ => [], when := fun _ => [], used := fun _ _ => true,
                     fixed := fun _ _ => none, got := fun i _ => i == 1, asks := fun _ => [],
                     written := fun | 1 => [(0, 0)] | _ => [], default := fun _ => none }
  let serve : Service := fun _ w _ => (w.headD none).getD 0
  let ran : Nat → Run := fun v i _ => some (if i ≤ 1 then v else 0)
  have ok : ∀ v i, Step g serve (fun i _ _ => if i ≤ 1 then v else 0) (fun _ => false) (ran v) i := by
    intro v i
    refine ⟨fun h => absurd (fun c m => by simp [g] at m) h, fun _ _ k => by simp [ran],
      fun _ _ _ _ f => by simp [g] at f, fun _ _ k a => ?_, fun _ h => by simp at h⟩
    have : i = 1 := by simpa [g] using a
    subst this
    simp [ran, serve, seen, g]
  exact ⟨g, serve, _, _, ran 0, ran 1, ok 0, ok 1, rfl, rfl, rfl, by simp [ran]⟩

end Proofs
