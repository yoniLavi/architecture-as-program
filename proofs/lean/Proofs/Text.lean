/-
The lemmas on text the proofs share (moved out of the 1.8 probe's module at weave 7.1,
so a developer replacing one node's proof cannot remove another's lemmas): the helpers
in `lib.rs`'s shared text section, which no developer edits. Checked by
`../../gate/check.sh`.
-/
import Statements

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

/-! ## push_word, push_all -/

theorem push_word_spec (out : alloc.vec.Vec Std.U32) (xs : Slice Std.U32)
    (h : out.val.length + xs.val.length ≤ Usize.max) :
    push_word out xs ⦃ r => r.val = out.val ++ xs.val ⦄ := by
  unfold push_word push_word_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec Std.U32 × Std.Usize) => xs.val.length - s.2.val)
    (inv := fun s => s.2.val ≤ xs.val.length ∧ s.1.val = out.val ++ xs.val.take s.2.val)
  · rintro ⟨o, k⟩ ⟨hk, ho⟩
    simp only at hk ho
    dsimp only
    unfold push_word_loop.body
    dsimp only
    split
    · have hlt : k.val < xs.val.length := by scalar_tac
      have hol : o.val.length = out.val.length + k.val := by
        rw [ho, List.length_append, List.length_take]; omega
      have hpush : o.val.length < Usize.max := by omega
      step*
      refine ⟨by scalar_tac, ?_, by scalar_tac⟩
      simp only [out1_post, ho, i3_post, List.take_succ_eq_append_getElem hlt, i2_post,
        List.append_assoc]
    · have : k.val = xs.val.length := by scalar_tac
      simp only [WP.spec_ok]
      rw [ho, this, List.take_length]
  · simp

theorem push_all_spec (out : alloc.vec.Vec Std.U32) (xs : alloc.vec.Vec Std.U32)
    (h : out.val.length + xs.val.length ≤ Usize.max) :
    push_all out xs ⦃ r => r.val = out.val ++ xs.val ⦄ := by
  unfold push_all push_all_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec Std.U32 × Std.Usize) => xs.val.length - s.2.val)
    (inv := fun s => s.2.val ≤ xs.val.length ∧ s.1.val = out.val ++ xs.val.take s.2.val)
  · rintro ⟨o, k⟩ ⟨hk, ho⟩
    simp only at hk ho
    dsimp only
    unfold push_all_loop.body
    dsimp only
    split
    · have hlt : k.val < xs.val.length := by scalar_tac
      have hol : o.val.length = out.val.length + k.val := by
        rw [ho, List.length_append, List.length_take]; omega
      have hpush : o.val.length < Usize.max := by omega
      step*
      refine ⟨by scalar_tac, ?_, by scalar_tac⟩
      simp only [out1_post, ho, i3_post, List.take_succ_eq_append_getElem hlt, i2_post,
        List.append_assoc]
    · have : k.val = xs.val.length := by scalar_tac
      simp only [WP.spec_ok]
      rw [ho, this, List.take_length]
  · simp

theorem take_sum_le (l : List Nat) (j : Nat) : (l.take j).sum ≤ l.sum := by
  conv => rhs; rw [← List.take_append_drop j l]
  rw [List.sum_append]; omega

/-! ## one_line -/

/-- The line breaks the statement forbids. -/
abbrev LB : List Nat := [0x0A, 0x0B, 0x0C, 0x0D, 0x85, 0x2028, 0x2029]

theorem is_space_spec (c : Std.U32) :
    is_space c ⦃ b => b = false → c.val ∉ LB ⦄ := by
  unfold is_space
  step*
  all_goals
    intro _
    simp only [LB, List.mem_cons, List.not_mem_nil, or_false, not_or]
    refine ⟨?_, ?_, ?_, ?_, ?_, ?_, ?_⟩ <;> scalar_tac

theorem truncate_spec (xs : alloc.vec.Vec Std.U32) (limit : Std.Usize) :
    truncate xs limit ⦃ out => out.val.length ≤ limit.val ∧ ∀ c ∈ out.val, c ∈ xs.val ⦄ := by
  unfold truncate truncate_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec Std.U32 × Std.Usize) => xs.val.length - s.2.val)
    (inv := fun s => s.2.val ≤ xs.val.length ∧ s.1.val.length = s.2.val ∧ s.2.val ≤ limit.val ∧
      ∀ c ∈ s.1.val, c ∈ xs.val)
  · rintro ⟨out, k⟩ ⟨hk, hlen, hlim, hsub⟩
    simp only at hk hlen hlim hsub
    dsimp only
    unfold truncate_loop.body
    dsimp only
    split
    · split
      · have hlt : k.val < xs.val.length := by scalar_tac
        step*
        refine ⟨by scalar_tac, ?_, by scalar_tac, ?_, by scalar_tac⟩
        · rw [out1_post, i3_post, List.length_append, hlen]; simp
        · rw [out1_post]
          intro c hc
          rcases List.mem_append.mp hc with hc | hc
          · exact hsub c hc
          · rw [List.mem_singleton.mp hc, i2_post]; exact List.getElem_mem hlt
      · simp only [WP.spec_ok]
        exact ⟨by scalar_tac, hsub⟩
    · simp only [WP.spec_ok]
      exact ⟨by scalar_tac, hsub⟩
  · simp

/-- The invariant of `one_line`'s loop over `(out, pending_space, j)`: a pending space
is counted against the input read so far, so the two pushes never overflow. -/
def OLInv (n : Nat) (out : List Std.U32) (pending : Bool) (j : Nat) : Prop :=
  j ≤ n ∧ out.length + (if pending then 1 else 0) ≤ j ∧ ∀ c ∈ out, c.val ∉ LB

/-- What `one_line` keeps: every code point is a space or one of the text's. -/
def FromText (text out : List Std.U32) : Prop := ∀ c ∈ out, c.val = 0x20 ∨ c ∈ text

theorem one_line_loop_spec (text : alloc.vec.Vec Std.U32) :
    one_line_loop text (alloc.vec.Vec.new Std.U32) false 0#usize ⦃ out =>
      (∀ c ∈ out.val, c.val ∉ LB) ∧ FromText text.val out.val ⦄ := by
  unfold one_line_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec Std.U32 × Bool × Std.Usize) => text.val.length - s.2.2.val)
    (inv := fun s => OLInv text.val.length s.1.val s.2.1 s.2.2.val ∧ FromText text.val s.1.val)
  · rintro ⟨out, pending, j⟩ ⟨⟨hj, hlen, hnl⟩, hft⟩
    simp only at hj hlen hnl hft
    dsimp only
    unfold one_line_loop.body
    dsimp only
    split
    · have hlt : j.val < text.val.length := by scalar_tac
      step*
      step with is_space_spec as ⟨b, hb⟩
      split
      · split
        · step*
          have h1 : out.val.length ≤ j.val := by
            split at hlen
            · scalar_tac
            · scalar_tac
          refine ⟨⟨by scalar_tac, ?_, hnl⟩, hft, by scalar_tac⟩
          simp only [ite_true]
          scalar_tac
        · step*
          refine ⟨⟨by scalar_tac, ?_, hnl⟩, hft, by scalar_tac⟩
          rw [i2_post]
          exact Nat.le_succ_of_le hlen
      · rename_i hbf
        have hc : c.val ∉ LB := hb (by simpa using hbf)
        split
        · rename_i hp
          have h1 : out.val.length + 1 ≤ j.val := by simpa [hp] using hlen
          step as ⟨y, hy⟩
          step as ⟨z, hz⟩
          · simp only [hy, List.length_append, List.length_singleton]
            scalar_tac
          step as ⟨i2, i2_post⟩
          · refine ⟨⟨by scalar_tac, ?_, ?_⟩, ?_, by scalar_tac⟩
            · simp only [hz, hy, List.length_append, List.length_singleton]
              simp only [Bool.false_eq_true, ite_false]
              scalar_tac
            · intro d hd
              simp only [hz, hy, List.mem_append, List.mem_singleton] at hd
              rcases hd with (hd | hd) | hd
              · exact hnl d hd
              · rw [hd]; decide
              · rw [hd]; exact hc
            · intro d hd
              simp only [hz, hy, List.mem_append, List.mem_singleton] at hd
              rcases hd with (hd | hd) | hd
              · exact hft d hd
              · left; rw [hd]; rfl
              · right; rw [hd, c_post]; exact List.getElem_mem hlt
        · rename_i hp
          have h1 : out.val.length ≤ j.val := by simpa [hp] using hlen
          step*
          refine ⟨⟨by scalar_tac, ?_, ?_⟩, ?_, by scalar_tac⟩
          · simp only [x_post, List.length_append, List.length_singleton, hp]
            simp only [Bool.false_eq_true, ite_false]
            scalar_tac
          · intro d hd
            simp only [x_post, List.mem_append, List.mem_singleton] at hd
            rcases hd with hd | hd
            · exact hnl d hd
            · rw [hd]; exact hc
          · intro d hd
            simp only [x_post, List.mem_append, List.mem_singleton] at hd
            rcases hd with hd | hd
            · exact hft d hd
            · right; rw [hd, c_post]; exact List.getElem_mem hlt
    · simp only [WP.spec_ok]
      exact ⟨hnl, hft⟩
  · simp [OLInv, FromText]

end Proofs
