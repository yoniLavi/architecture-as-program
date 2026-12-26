/-
The proof of LimitBatch's statement. Checked by `../../gate/check.sh`.
-/
import Proofs.Text

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

/-- What every step keeps: no more than 20 taken, and each of them given. -/
def Taken (items taken : List FeedItem) : Prop :=
  taken.length ≤ 20 ∧ ∀ x ∈ taken, x ∈ items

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

theorem ranks_spec (items : alloc.vec.Vec FeedItem) :
    ranks items ⦃ r => r.val.length = items.val.length ⦄ := by
  unfold ranks ranks_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec Std.Usize × Std.Usize) =>
      items.val.length - s.2.val)
    (inv := fun s => s.2.val ≤ items.val.length ∧ s.1.val.length = s.2.val)
  · rintro ⟨out, i⟩ ⟨hi, hout⟩
    simp only at hi hout
    dsimp only
    unfold ranks_loop.body
    dsimp only
    split
    · have hlt : i.val < items.val.length := by scalar_tac
      step with earlier_of_feed_spec items i hlt as ⟨r⟩
      step*
      simp_all
      scalar_tac
    · simp only [WP.spec_ok]; scalar_tac
  · simp

theorem take_from_spec (items : alloc.vec.Vec FeedItem) (rs : alloc.vec.Vec Std.Usize)
    (depth : Std.Usize) (feed : alloc.vec.Vec Std.U32) (taken : alloc.vec.Vec FeedItem)
    (hrs : rs.val.length = items.val.length) (ht : Taken items.val taken.val) :
    take_from items rs depth feed taken ⦃ r => Taken items.val r.val ⦄ := by
  have hM : MAX_PER_RUN.val = 20 := by unfold MAX_PER_RUN; rfl
  unfold take_from take_from_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec FeedItem × Std.Usize) => items.val.length - s.2.val)
    (inv := fun s => s.2.val ≤ items.val.length ∧ Taken items.val s.1.val)
  · rintro ⟨t, i⟩ ⟨hi, htk⟩
    simp only at hi htk
    dsimp only
    unfold take_from_loop.body
    dsimp only
    split
    · have hlt : i.val < items.val.length := by scalar_tac
      step*
      split
      · split
        · rename_i hroom
          have hroom' : t.val.length < 20 := by scalar_tac
          step*
          step with lb_same_spec as ⟨b⟩
          split
          · step with lb_item_clone_spec as ⟨c, hc⟩
            subst hc
            step*
            refine ⟨by scalar_tac, ⟨?_, ?_⟩, by scalar_tac⟩
            · simp_all
            · intro x hx
              simp only [*, List.mem_append, List.mem_singleton] at hx
              rcases hx with hx | hx
              · exact htk.2 x hx
              · subst hx; simp_all
          · step*
        · step*
      · step*
    · simpa using htk
  · exact ⟨by simp, ht⟩

theorem take_round_spec (items : alloc.vec.Vec FeedItem) (rs : alloc.vec.Vec Std.Usize)
    (depth : Std.Usize) (taken : alloc.vec.Vec FeedItem)
    (hrs : rs.val.length = items.val.length) (ht : Taken items.val taken.val) :
    take_round items rs depth taken ⦃ r => Taken items.val r.val ⦄ := by
  unfold take_round take_round_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec FeedItem × Std.Usize) => items.val.length - s.2.val)
    (inv := fun s => s.2.val ≤ items.val.length ∧ Taken items.val s.1.val)
  · rintro ⟨t, i⟩ ⟨hi, htk⟩
    simp only at hi htk
    dsimp only
    unfold take_round_loop.body
    dsimp only
    split
    · step*
      split
      · step as ⟨fi, hfi⟩
        step with take_from_spec items rs depth fi.feed t hrs htk as ⟨t1, ht1⟩
        step*
      · step*
    · simpa using htk
  · exact ⟨by simp, ht⟩

theorem limit_batch_holds : Statements.limit_batch_spec := by
  intro items
  unfold limit_batch
  step with ranks_spec as ⟨rs, hrs⟩
  unfold limit_batch_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec FeedItem × Std.Usize) => items.val.length - s.2.val)
    (inv := fun s => Taken items.val s.1.val)
  · rintro ⟨t, d⟩ htk
    simp only at htk
    dsimp only
    unfold limit_batch_loop.body
    dsimp only
    split
    · split
      · step with take_round_spec items rs d t hrs htk as ⟨t1, ht1⟩
        step*
      · simp only [WP.spec_ok]; exact htk
    · simp only [WP.spec_ok]; exact htk
  · simp [Taken]

end Proofs
