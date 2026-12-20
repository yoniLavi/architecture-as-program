/-
The proof of DropSeen's statement. Checked by `../../gate/check.sh`.
-/
import Proofs.Probe

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

/-! ## clone, same, kept_already -/

theorem vec_u32_clone_spec (v : alloc.vec.Vec Std.U32) :
    alloc.vec.CloneVec.clone core.clone.CloneU32 v ⦃ r => r = v ⦄ := by
  unfold alloc.vec.CloneVec.clone
  apply WP.spec_bind (Slice.clone_spec (fun x _ => rfl))
  intro s hs
  subst hs
  simp

theorem feed_item_clone_spec (fi : FeedItem) :
    FeedItem.Insts.CoreCloneClone.clone fi ⦃ r => r = fi ⦄ := by
  unfold FeedItem.Insts.CoreCloneClone.clone
  step with vec_u32_clone_spec as ⟨v, hv⟩
  step with vec_u32_clone_spec as ⟨v1, hv1⟩
  step with vec_u32_clone_spec as ⟨v2, hv2⟩
  step with vec_u32_clone_spec as ⟨v3, hv3⟩
  step with vec_u32_clone_spec as ⟨v4, hv4⟩
  step with vec_u32_clone_spec as ⟨v5, hv5⟩
  subst hv hv1 hv2 hv3 hv4 hv5
  simp

theorem same_loop_spec (a b : alloc.vec.Vec Std.U32) (hab : a.val.length = b.val.length) :
    same_loop a b true 0#usize ⦃ r => (r = true ↔ a.val = b.val) ⦄ := by
  unfold same_loop
  apply loop.spec_decr_nat
    (measure := fun (s : Bool × Std.Usize) => a.val.length - s.2.val)
    (inv := fun s => s.2.val ≤ a.val.length ∧
      (s.1 = true ↔ ∀ k < s.2.val, a.val[k]? = b.val[k]?))
  · rintro ⟨eq, i⟩ ⟨hi, heq⟩
    simp only at hi heq
    dsimp only
    unfold same_loop.body
    dsimp only
    split
    · have hlt : i.val < a.val.length := by scalar_tac
      step*
      split
      · rename_i hne
        step*
        refine ⟨by scalar_tac, ?_, by scalar_tac⟩
        simp only [Bool.false_eq_true, false_iff, not_forall]
        refine ⟨i.val, by scalar_tac, ?_⟩
        have hbl : i.val < b.val.length := by omega
        rw [List.getElem?_eq_getElem hlt, List.getElem?_eq_getElem hbl]
        intro h
        simp only [Option.some.injEq] at h
        simp [i2_post, i3_post, h] at hne
      · rename_i hne
        step*
        refine ⟨by scalar_tac, ?_, by scalar_tac⟩
        have hbl : i.val < b.val.length := by omega
        have hai : a.val[i.val] = b.val[i.val] := by
          simp only [bne_iff_ne, ne_eq, Decidable.not_not] at hne
          rw [← i2_post, ← i3_post, hne]
        rw [heq, i4_post]
        constructor
        · intro h k hk
          rcases Nat.lt_succ_iff_lt_or_eq.mp hk with hk | hk
          · exact h k hk
          · subst hk
            rw [List.getElem?_eq_getElem hlt, List.getElem?_eq_getElem hbl, hai]
        · intro h k hk
          exact h k (by omega)
    · have : i.val = a.val.length := by scalar_tac
      simp only [WP.spec_ok]
      rw [heq, this]
      constructor
      · intro h
        apply List.ext_getElem?
        intro k
        by_cases hk : k < a.val.length
        · exact h k hk
        · rw [List.getElem?_eq_none (by omega), List.getElem?_eq_none (by omega)]
      · intro h k _
        rw [h]
  · simp

theorem same_spec (a b : alloc.vec.Vec Std.U32) :
    same a b ⦃ r => (r = true ↔ a.val = b.val) ⦄ := by
  unfold same
  dsimp only
  split
  · rename_i hne
    simp only [WP.spec_ok, Bool.false_eq_true, false_iff]
    intro h
    simp [alloc.vec.Vec.len, h] at hne
  · rename_i heq
    apply same_loop_spec
    simpa using heq

theorem kept_already_spec (fresh : alloc.vec.Vec FeedItem) (id : alloc.vec.Vec Std.U32) :
    kept_already fresh id ⦃ b => (b = true ↔ ∃ y ∈ fresh.val, y.id.val = id.val) ⦄ := by
  unfold kept_already kept_already_loop
  apply loop.spec_decr_nat
    (measure := fun (s : Bool × Std.Usize) => fresh.val.length - s.2.val)
    (inv := fun s => s.2.val ≤ fresh.val.length ∧
      (s.1 = true ↔ ∃ y ∈ fresh.val.take s.2.val, y.id.val = id.val))
  · rintro ⟨found, i⟩ ⟨hi, hf⟩
    simp only at hi hf
    dsimp only
    unfold kept_already_loop.body
    dsimp only
    split
    · have hlt : i.val < fresh.val.length := by scalar_tac
      have htake : fresh.val.take (i.val + 1) = fresh.val.take i.val ++ [fresh.val[i.val]] :=
        List.take_succ_eq_append_getElem hlt
      step*
      step with same_spec as ⟨b, hb⟩
      split
      · rename_i hbt
        step*
        refine ⟨by scalar_tac, ?_, by scalar_tac⟩
        simp only [true_iff]
        refine ⟨fi, ?_, hb.mp hbt⟩
        rw [i2_post, htake, fi_post]
        exact List.mem_append_right _ (List.mem_singleton_self _)
      · rename_i hbf
        step*
        refine ⟨by scalar_tac, ?_, by scalar_tac⟩
        rw [hf, i2_post, htake]
        constructor
        · rintro ⟨y, hy, hyi⟩
          exact ⟨y, List.mem_append_left _ hy, hyi⟩
        · rintro ⟨y, hy, hyi⟩
          rcases List.mem_append.mp hy with hy | hy
          · exact ⟨y, hy, hyi⟩
          · rw [List.mem_singleton.mp hy, ← fi_post] at hyi
            exact absurd (hb.mpr hyi) hbf
    · have : i.val = fresh.val.length := by scalar_tac
      simp only [WP.spec_ok]
      rw [hf, this, List.take_length]
  · simp

/-! ## DropSeen -/

/-- What the recorder logs: each id asked about, with the store's answer. -/
abbrev Log := List (List Std.U32 × Bool)

/-- The invariant of `drop_seen`'s loop after `j` items, with `fresh` kept and `log`
recorded: what is kept is a sublist of the items read, with distinct ids, each asked
about and answered `false`; every item read either has its id kept or was answered
`true`. -/
def DSInv (items fresh : List FeedItem) (log : Log) (j : Nat) : Prop :=
  j ≤ items.length ∧ fresh.length ≤ j ∧
  fresh.Sublist (items.take j) ∧
  (fresh.map (fun x => x.id.val)).Nodup ∧
  (∀ x ∈ fresh, (x.id.val, false) ∈ log) ∧
  (∀ x ∈ items.take j, (∃ y ∈ fresh, y.id.val = x.id.val) ∨ (x.id.val, true) ∈ log)

theorem asking_spec {H : Type} (inst : Seen H) (st : H × Log) (id : alloc.vec.Vec Std.U32)
    (ans : Bool) (h' : H) (hr : inst.recorded st.1 id = ok (ans, h')) :
    (Statements.asking inst).recorded st id ⦃ r => r = (ans, (h', st.2 ++ [(id.val, ans)])) ⦄ := by
  simp [Statements.asking, hr]

theorem drop_seen_holds : Statements.drop_seen_spec := by
  intro H inst host items hrec
  unfold drop_seen drop_seen_loop
  apply loop.spec_decr_nat
    (measure := fun (s : (H × Log) × alloc.vec.Vec FeedItem × Std.Usize) =>
      items.val.length - s.2.2.val)
    (inv := fun s => DSInv items.val s.2.1.val s.1.2 s.2.2.val)
  · rintro ⟨⟨h, log⟩, fresh, j⟩ ⟨hj, hlen, hsub, hnd, hask, hall⟩
    simp only at hj hlen hsub hnd hask hall
    dsimp only
    unfold drop_seen_loop.body
    dsimp only
    split
    · have hlt : j.val < items.val.length := by scalar_tac
      have htake : items.val.take (j.val + 1) = items.val.take j.val ++ [items.val[j.val]] :=
        List.take_succ_eq_append_getElem hlt
      step*
      step with kept_already_spec as ⟨b, hb⟩
      split
      · -- the id is already kept: the store is not asked
        rename_i hbt
        obtain ⟨y, hy, hyi⟩ := hb.mp hbt
        step*
        refine ⟨⟨by scalar_tac, by scalar_tac, ?_, hnd, hask, ?_⟩, by scalar_tac⟩
        · rw [i2_post, htake]
          exact hsub.trans (List.sublist_append_left _ _)
        · rw [i2_post, htake]
          intro x hx
          rcases List.mem_append.mp hx with hx | hx
          · exact hall x hx
          · rw [List.mem_singleton.mp hx, ← fi_post]
            exact Or.inl ⟨y, hy, hyi⟩
      · -- the id is new to the batch: the store is asked
        rename_i hbf
        have hnin : ∀ y ∈ fresh.val, y.id.val ≠ fi.id.val :=
          fun y hy hyi => hbf (hb.mpr ⟨y, hy, hyi⟩)
        obtain ⟨⟨ans, h'⟩, hr⟩ := hrec h fi.id
        step with asking_spec inst (h, log) fi.id ans h' hr as ⟨r, hr'⟩
        subst hr'
        cases ans
        rotate_left
        · -- the store holds it: dropped
          step*
          split
          swap
          · rename_i hF; exact absurd trivial hF
          step*
          refine ⟨⟨by scalar_tac, by scalar_tac, ?_, hnd, ?_, ?_⟩, by scalar_tac⟩
          · rw [i2_post, htake]
            exact hsub.trans (List.sublist_append_left _ _)
          · intro x hx
            exact List.mem_append_left _ (hask x hx)
          · rw [i2_post, htake]
            intro x hx
            rcases List.mem_append.mp hx with hx | hx
            · rcases hall x hx with h1 | h1
              · exact Or.inl h1
              · exact Or.inr (List.mem_append_left _ h1)
            · rw [List.mem_singleton.mp hx, ← fi_post]
              exact Or.inr (List.mem_append_right _ (by simp))
        · -- the store does not hold it: kept
          step*
          split
          · rename_i hF; exact absurd hF Bool.false_ne_true
          have hpush : fresh.val.length < Usize.max := by scalar_tac
          step with feed_item_clone_spec as ⟨fi1, hfi1⟩
          subst hfi1
          step*
          refine ⟨⟨by scalar_tac, ?_, ?_, ?_, ?_, ?_⟩, by scalar_tac⟩
          · rw [x_post, i2_post, List.length_append]
            simp only [List.length_singleton]
            scalar_tac
          · rw [x_post, i2_post, htake, ← fi_post]
            exact hsub.append (List.Sublist.refl _)
          · rw [x_post, List.map_append, List.nodup_append]
            refine ⟨hnd, List.nodup_singleton _, ?_⟩
            intro a ha c hc hac
            simp only [List.map_cons, List.map_nil, List.mem_singleton] at hc
            obtain ⟨y, hy, rfl⟩ := List.mem_map.mp ha
            exact hnin y hy (hac.trans hc)
          · rw [x_post]
            intro x hx
            rcases List.mem_append.mp hx with hx | hx
            · exact List.mem_append_left _ (hask x hx)
            · rw [List.mem_singleton.mp hx]
              exact List.mem_append_right _ (by simp)
          · rw [x_post, i2_post, htake]
            intro x hx
            rcases List.mem_append.mp hx with hx | hx
            · rcases hall x hx with ⟨y, hy, hyi⟩ | h1
              · exact Or.inl ⟨y, List.mem_append_left _ hy, hyi⟩
              · exact Or.inr (List.mem_append_left _ h1)
            · rw [List.mem_singleton.mp hx, ← fi_post]
              exact Or.inl ⟨fi1, List.mem_append_right _ (List.mem_singleton_self _), rfl⟩
    · have hjl : j.val = items.val.length := by scalar_tac
      rw [hjl, List.take_length] at hsub hall
      simp only [WP.spec_ok]
      exact ⟨hsub, hnd, hask, hall⟩
  · simp [DSInv]

end Proofs
