/-
The proof of LimitBatch's statement. Checked by `../../gate/check.sh`.
-/
import Proofs.Text

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

theorem lb_vec_clone_spec (v : alloc.vec.Vec Std.U32) :
    alloc.vec.CloneVec.clone core.clone.CloneU32 v ⦃ r => r = v ⦄ := by
  unfold alloc.vec.CloneVec.clone
  apply WP.spec_bind (Slice.clone_spec (fun x _ => rfl))
  intro s hs
  subst hs
  simp

theorem lb_item_clone_spec (fi : FeedItem) :
    FeedItem.Insts.CoreCloneClone.clone fi ⦃ r => r = fi ⦄ := by
  unfold FeedItem.Insts.CoreCloneClone.clone
  step with lb_vec_clone_spec as ⟨v, hv⟩
  step with lb_vec_clone_spec as ⟨v1, hv1⟩
  step with lb_vec_clone_spec as ⟨v2, hv2⟩
  step with lb_vec_clone_spec as ⟨v3, hv3⟩
  step with lb_vec_clone_spec as ⟨v4, hv4⟩
  step with lb_vec_clone_spec as ⟨v5, hv5⟩
  subst hv hv1 hv2 hv3 hv4 hv5
  simp

/-- `same` returns. Which items share a feed is not in the statement. -/
theorem lb_same_spec (a b : alloc.vec.Vec Std.U32) : same a b ⦃ _ => True ⦄ := by
  unfold same
  dsimp only
  split
  · simp
  · rename_i heq
    have hab : a.val.length = b.val.length := by simpa using heq
    unfold same_loop
    apply loop.spec_decr_nat
      (measure := fun (s : Bool × Std.Usize) => a.val.length - s.2.val)
      (inv := fun s => s.2.val ≤ a.val.length)
    · rintro ⟨eq, i⟩ hi
      simp only at hi
      dsimp only
      unfold same_loop.body
      dsimp only
      split
      · step*
        split <;> step*
      · simp
    · simp

theorem earlier_of_feed_spec (items : alloc.vec.Vec FeedItem) (k : Std.Usize)
    (hk : k.val < items.val.length) : earlier_of_feed items k ⦃ _ => True ⦄ := by
  unfold earlier_of_feed earlier_of_feed_loop
  apply loop.spec_decr_nat
    (measure := fun (s : Std.Usize × Std.Usize) => k.val - s.2.val)
    (inv := fun s => s.1.val ≤ s.2.val ∧ s.2.val ≤ k.val)
  · rintro ⟨n, i⟩ ⟨hn, hi⟩
    simp only at hn hi
    dsimp only
    unfold earlier_of_feed_loop.body
    split
    · step*
      step with lb_same_spec as ⟨b⟩
      split <;> step*
    · simp
  · simp

theorem first_of_feed_spec (items : alloc.vec.Vec FeedItem) (k : Std.Usize)
    (hk : k.val < items.val.length) : first_of_feed items k ⦃ _ => True ⦄ := by
  unfold first_of_feed first_of_feed_loop
  apply loop.spec_decr_nat
    (measure := fun (i : Std.Usize) => k.val - i.val)
    (inv := fun i => i.val ≤ k.val)
  · intro i hi
    unfold first_of_feed_loop.body
    split
    · step*
      step with lb_same_spec as ⟨b⟩
      split <;> step*
    · simp
  · simp

theorem turns_spec (items : alloc.vec.Vec FeedItem) :
    turns items ⦃ r => r.val.length = items.val.length ⦄ := by
  unfold turns turns_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec (Std.Usize × Std.Usize) × Std.Usize) =>
      items.val.length - s.2.val)
    (inv := fun s => s.2.val ≤ items.val.length ∧ s.1.val.length = s.2.val)
  · rintro ⟨out, i⟩ ⟨hi, hout⟩
    simp only at hi hout
    dsimp only
    unfold turns_loop.body
    dsimp only
    split
    · have hlt : i.val < items.val.length := by scalar_tac
      step with earlier_of_feed_spec items i hlt as ⟨r⟩
      step with first_of_feed_spec items i hlt as ⟨f⟩
      step as ⟨o, ho⟩
      step as ⟨i2, hi2⟩
      refine ⟨by omega, by rw [ho, hi2]; simp [hout], by omega⟩
    · simp only [WP.spec_ok]; scalar_tac
  · simp

theorem holds_spec (picked : alloc.vec.Vec Std.Usize) (k : Std.Usize) :
    holds picked k ⦃ b => b = true ↔ k ∈ picked.val ⦄ := by
  unfold holds holds_loop
  apply loop.spec_decr_nat
    (measure := fun (s : Bool × Std.Usize) => picked.val.length - s.2.val)
    (inv := fun s => s.2.val ≤ picked.val.length ∧
      (s.1 = true ↔ k ∈ picked.val.take s.2.val))
  · rintro ⟨found, i⟩ ⟨hi, hf⟩
    simp only at hi hf
    dsimp only
    unfold holds_loop.body
    dsimp only
    split
    · have hlt : i.val < picked.val.length := by scalar_tac
      step as ⟨x, hx⟩
      have hnext : k ∈ picked.val.take (i.val + 1) ↔ k ∈ picked.val.take i.val ∨ k = x := by
        rw [List.take_succ_eq_append_getElem hlt, List.mem_append, List.mem_singleton, hx]
      split
      · rename_i he
        step as ⟨i2, hi2⟩
        refine ⟨by omega, ?_, by omega⟩
        rw [hi2, hnext]; simp [he]
      · rename_i he
        step as ⟨i2, hi2⟩
        refine ⟨by omega, ?_, by omega⟩
        rw [hi2, hnext, hf]
        constructor
        · exact Or.inl
        · rintro (h | h)
          · exact h
          · exact absurd h.symm he
    · have hl : i.val = picked.val.length := by scalar_tac
      simp only [WP.spec_ok]
      rw [hl, List.take_length] at hf
      exact hf
  · simp

theorem sooner_spec (a b : Std.Usize × Std.Usize) : sooner a b ⦃ _ => True ⦄ := by
  unfold sooner
  rcases a with ⟨a, a'⟩
  rcases b with ⟨b, b'⟩
  show (if a < b then ok true else if a = b then ok (decide (a' < b')) else ok false)
    ⦃ _ => True ⦄
  split
  · simp
  · split <;> simp

/-- If some index is not picked yet, the next pick is one that is not. Which one is not in
the statement. -/
theorem next_pick_spec (ts : alloc.vec.Vec (Std.Usize × Std.Usize))
    (picked : alloc.vec.Vec Std.Usize)
    (hsome : ∃ k : Std.Usize, k.val < ts.val.length ∧ k ∉ picked.val) :
    next_pick ts picked ⦃ r => r.val < ts.val.length ∧ r ∉ picked.val ⦄ := by
  unfold next_pick next_pick_loop
  dsimp only
  apply loop.spec_decr_nat
    (measure := fun (s : Std.Usize × Std.Usize) => ts.val.length - s.2.val)
    (inv := fun s => s.2.val ≤ ts.val.length ∧
      ((s.1.val = ts.val.length ∧ ∀ k : Std.Usize, k.val < s.2.val → k ∈ picked.val) ∨
       (s.1.val < ts.val.length ∧ s.1 ∉ picked.val)))
  · rintro ⟨best, i⟩ ⟨hi, hbest⟩
    simp only at hi hbest
    dsimp only
    unfold next_pick_loop.body
    dsimp only
    split
    · have hlt : i.val < ts.val.length := by scalar_tac
      step with holds_spec as ⟨b, hb⟩
      split
      · rename_i hbt
        step as ⟨i2, hi2⟩
        refine ⟨by omega, ?_, by omega⟩
        rcases hbest with ⟨h1, h2⟩ | h
        · left
          refine ⟨h1, fun k hk => ?_⟩
          by_cases hki : k.val < i.val
          · exact h2 k hki
          · have : k = i := by scalar_tac
            rw [this]; exact hb.mp hbt
        · exact Or.inr h
      · rename_i hbf
        have hnew : i ∉ picked.val := fun h => hbf (hb.mpr h)
        split
        · step as ⟨i2, hi2⟩
          exact ⟨by omega, Or.inr ⟨hlt, hnew⟩, by omega⟩
        · rename_i hne
          have hold : best.val < ts.val.length ∧ best ∉ picked.val := by
            rcases hbest with ⟨h1, _⟩ | h
            · exact absurd (by scalar_tac) hne
            · exact h
          have hbl := hold.1
          step as ⟨p, hp⟩
          step as ⟨q, hq⟩
          step with sooner_spec as ⟨c⟩
          split
          · step as ⟨i2, hi2⟩
            exact ⟨by omega, Or.inr ⟨hlt, hnew⟩, by omega⟩
          · step as ⟨i2, hi2⟩
            exact ⟨by omega, Or.inr hold, by omega⟩
    · have hl : i.val = ts.val.length := by scalar_tac
      simp only [WP.spec_ok]
      rcases hbest with ⟨_, h2⟩ | h
      · obtain ⟨k, hk, hkp⟩ := hsome
        exact absurd (h2 k (by omega)) hkp
      · exact h
  · refine ⟨by simp, Or.inl ⟨by simp, fun k hk => ?_⟩⟩
    simp at hk

/-- Fewer picks than indices leave one out. -/
theorem one_left (picked : List Std.Usize) (n : Nat) (hn : n ≤ Usize.max)
    (h : picked.length < n) : ∃ k : Std.Usize, k.val < n ∧ k ∉ picked := by
  by_contra hno
  have hall : ∀ m ∈ List.range n, m ∈ picked.map (·.val) := by
    intro m hm
    have hmn := List.mem_range.mp hm
    have hm2 : m < 2 ^ UScalarTy.Usize.numBits := by
      have : Usize.max < 2 ^ UScalarTy.Usize.numBits := by
        have h0 : 0 < 2 ^ Usize.numBits := Nat.two_pow_pos _
        have h1 : UScalarTy.Usize.numBits = Usize.numBits := by simp [Usize.numBits]
        rw [h1]; simp only [Usize.max]; omega
      omega
    let k : Std.Usize := UScalar.ofNatCore m hm2
    have hk : k.val = m := UScalar.ofNatCore_val_eq hm2
    by_contra hmp
    exact hno ⟨k, by omega, fun hkp => hmp (List.mem_map.mpr ⟨k, hkp, hk⟩)⟩
  have := (List.nodup_range.subperm hall).length_le
  simp at this
  omega

/-- Distinct indices give each item no more often than the list holds it. -/
theorem picks_subperm (items taken : List FeedItem) (picked : List Std.Usize)
    (hnd : picked.Nodup) (hlt : ∀ k ∈ picked, k.val < items.length)
    (ht : taken.map some = picked.map (fun k => items[k.val]?)) :
    taken.Subperm items := by
  have h1 : (picked.map (·.val)).Subperm (List.range items.length) := by
    apply List.Nodup.subperm
    · exact hnd.map (fun a b h => by scalar_tac)
    · intro m hm
      obtain ⟨k, hk, rfl⟩ := List.mem_map.mp hm
      exact List.mem_range.mpr (hlt k hk)
  have h2 : ∀ l : List FeedItem, (List.range l.length).filterMap (fun m => l[m]?) = l := by
    intro l
    induction l with
    | nil => rfl
    | cons a t ih =>
      rw [List.length_cons, List.range_succ_eq_map, List.filterMap_cons, List.filterMap_map]
      simpa [Function.comp_def] using ih
  have h3 : (picked.map (·.val)).filterMap (fun m => items[m]?) = taken := by
    have := congrArg (List.filterMap id) ht
    simpa [List.filterMap_map, Function.comp_def] using this.symm
  obtain ⟨l, hp, hs⟩ := h1
  exact ⟨l.filterMap (fun m => items[m]?), h3 ▸ hp.filterMap _,
    by have := hs.filterMap (fun m => items[m]?); rwa [h2] at this⟩

theorem limit_batch_holds : Statements.limit_batch_spec := by
  intro items
  have hM : MAX_PER_RUN.val = 20 := by unfold MAX_PER_RUN; rfl
  unfold limit_batch
  step with turns_spec as ⟨ts, hts⟩
  unfold limit_batch_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec Std.Usize × alloc.vec.Vec FeedItem) =>
      items.val.length - s.2.val.length)
    (inv := fun s => s.2.val.length ≤ 20 ∧ s.2.val.length ≤ items.val.length ∧
      s.1.val.length = s.2.val.length ∧ s.1.val.Nodup ∧
      (∀ k ∈ s.1.val, k.val < items.val.length) ∧
      s.2.val.map some = s.1.val.map (fun k => items.val[k.val]?))
  · rintro ⟨picked, taken⟩ ⟨h20, hle, hlen, hnd, hlt, hmap⟩
    simp only at h20 hle hlen hnd hlt hmap
    dsimp only
    unfold limit_batch_loop.body
    dsimp only
    have hdone : ¬ (taken.val.length < 20 ∧ taken.val.length < items.val.length) →
        taken.val.length ≤ 20 ∧ (∀ x ∈ taken.val, x ∈ items.val) ∧
        taken.val.length = min 20 items.val.length ∧ taken.val.Subperm items.val := by
      intro hstop
      have hsub := picks_subperm items.val taken.val picked.val hnd hlt hmap
      exact ⟨h20, fun x hx => hsub.subset hx, by omega, hsub⟩
    split
    · split
      · have hmax : items.val.length ≤ Usize.max := items.property
        have hroom : picked.val.length < ts.val.length := by scalar_tac
        step with next_pick_spec ts picked (one_left picked.val ts.val.length (by omega) hroom)
          as ⟨k, hk, hkp⟩
        have hki : k.val < items.val.length := by omega
        step as ⟨p2, hp2⟩
        step as ⟨fi, hfi⟩
        step with lb_item_clone_spec as ⟨c, hc⟩
        step as ⟨t2, ht2⟩
        have hl2 : t2.val.length = taken.val.length + 1 := by simp [ht2]
        refine ⟨by scalar_tac, by scalar_tac, by simp [hp2, ht2, hlen], ?_, ?_, ?_,
          by scalar_tac⟩
        · rw [hp2, List.nodup_append]
          exact ⟨hnd, by simp, by
            intro a ha b hb; rw [List.mem_singleton.mp hb]; intro h; exact hkp (h ▸ ha)⟩
        · intro a ha
          rw [hp2] at ha
          rcases List.mem_append.mp ha with ha | ha
          · exact hlt a ha
          · rw [List.mem_singleton.mp ha]; exact hki
        · rw [hp2, ht2, List.map_append, List.map_append, hmap, hc, hfi]
          simp [List.getElem?_eq_getElem hki]
      · simp only [WP.spec_ok]; exact hdone (by scalar_tac)
    · simp only [WP.spec_ok]; exact hdone (by scalar_tac)
  · simp

end Proofs
