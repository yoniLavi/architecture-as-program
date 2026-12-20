/-
Proof of Extract's statement. Checked by `../../gate/check.sh`.
-/
import Proofs.Probe

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

/-- `first_open` stops at the answer's first `{`, or at its length. -/
theorem first_open_spec (a : alloc.vec.Vec Std.U32) :
    first_open a ⦃ i => i.val ≤ a.val.length ∧
      (i.val < a.val.length → a.val[i.val]? = some 123#u32) ⦄ := by
  unfold first_open first_open_loop
  apply loop.spec_decr_nat
    (measure := fun (i : Std.Usize) => a.val.length - i.val)
    (inv := fun i => i.val ≤ a.val.length)
  · intro i hi
    unfold first_open_loop.body
    dsimp only
    split
    · have hlt : i.val < a.val.length := by scalar_tac
      step as ⟨c, c_post⟩
      split
      · step*
      · rename_i hc
        simp only [WP.spec_ok]
        refine ⟨hi, fun _ => ?_⟩
        have hc' : c.val = 123 := by simpa using hc
        rw [List.getElem?_eq_getElem hlt, ← c_post]
        simp only [Option.some.injEq]
        scalar_tac
    · simp only [WP.spec_ok]
      exact ⟨hi, fun h => absurd h (by scalar_tac)⟩
  · simp

/-- `last_close_end` stops one past the answer's last `}`, or at 0. -/
theorem last_close_end_spec (a : alloc.vec.Vec Std.U32) :
    last_close_end a ⦃ e => e.val ≤ a.val.length ∧
      (0 < e.val → a.val[e.val - 1]? = some 125#u32) ⦄ := by
  unfold last_close_end last_close_end_loop
  apply loop.spec_decr_nat
    (measure := fun (i : Std.Usize) => i.val)
    (inv := fun i => i.val ≤ a.val.length)
  · intro i hi
    unfold last_close_end_loop.body
    split
    · step as ⟨i1, i1_post⟩
      have hlt : i1.val < a.val.length := by scalar_tac
      step as ⟨c, c_post⟩
      split
      · simp only [WP.spec_ok]
        refine ⟨by scalar_tac, by scalar_tac⟩
      · rename_i hc
        simp only [WP.spec_ok]
        refine ⟨hi, fun _ => ?_⟩
        have he : i.val - 1 = i1.val := by scalar_tac
        have hc' : c.val = 125 := by simpa using hc
        rw [he, List.getElem?_eq_getElem hlt, ← c_post]
        simp only [Option.some.injEq]
        scalar_tac
    · simp only [WP.spec_ok]
      exact ⟨hi, fun h => absurd h (by scalar_tac)⟩
  · simp

/-- `copy_range` copies `answer[start..end]`. -/
theorem copy_range_spec (a : alloc.vec.Vec Std.U32) (start stop : Std.Usize)
    (hs : start.val ≤ stop.val) (he : stop.val ≤ a.val.length) :
    copy_range a start stop ⦃ r =>
      r.val = (a.val.drop start.val).take (stop.val - start.val) ⦄ := by
  unfold copy_range copy_range_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec Std.U32 × Std.Usize) => stop.val - s.2.val)
    (inv := fun s => start.val ≤ s.2.val ∧ s.2.val ≤ stop.val ∧
      s.1.val = (a.val.drop start.val).take (s.2.val - start.val))
  · rintro ⟨o, j⟩ ⟨hj1, hj2, ho⟩
    simp only at hj1 hj2 ho
    dsimp only
    unfold copy_range_loop.body
    dsimp only
    split
    · have hlt : j.val < a.val.length := by scalar_tac
      split
      · have hol : o.val.length = j.val - start.val := by
          rw [ho, List.length_take, List.length_drop]; omega
        have hpush : o.val.length < Usize.max := by scalar_tac
        step*
        refine ⟨by scalar_tac, by scalar_tac, ?_, by scalar_tac⟩
        have hk : j1.val - start.val = (j.val - start.val) + 1 := by scalar_tac
        rw [out1_post, ho, hk, List.take_succ_eq_append_getElem
          (by rw [List.length_drop]; omega), i1_post, List.getElem_drop]
        congr 3
        omega
      · exact absurd hlt (by scalar_tac)
    · have : j.val = stop.val := by scalar_tac
      simp only [WP.spec_ok]
      rw [ho, this]
  · simp
    exact hs

/-- `object_span`: from the first `{` to the last `}`, inclusive, a slice of the answer. -/
theorem object_span_spec (a : alloc.vec.Vec Std.U32) :
    object_span a ⦃ out => ∀ o, out = some o →
      o.val.head? = some 123#u32 ∧ o.val.getLast? = some 125#u32 ∧ o.val.IsInfix a.val ⦄ := by
  unfold object_span
  step with first_open_spec as ⟨start, hs1, hs2⟩
  step with last_close_end_spec as ⟨stop, he1, he2⟩
  split
  · rename_i hlt
    have hlt' : start.val < a.val.length := by scalar_tac
    step as ⟨i1, i1_post⟩
    split
    · rename_i hgt
      have hgt' : start.val + 1 < stop.val := by scalar_tac
      step with copy_range_spec a start stop (by omega) he1 as ⟨v, hv⟩
      intro o ho
      simp only [Option.some.injEq] at ho
      subst ho
      rw [hv]
      have hn : stop.val - start.val = (stop.val - start.val - 1) + 1 := by omega
      refine ⟨?_, ?_, ?_⟩
      · have h0 := hs2 hlt'
        rw [List.getElem?_eq_getElem hlt'] at h0
        rw [hn, List.drop_eq_getElem_cons hlt', List.take_succ_cons]
        simpa using h0
      · rw [List.getLast?_eq_getElem?]
        rw [List.length_take, List.length_drop]
        rw [List.getElem?_take, List.getElem?_drop]
        have hm : min (stop.val - start.val) (a.val.length - start.val) - 1
            < stop.val - start.val := by omega
        simp only [hm, ite_true]
        have hidx : start.val + (min (stop.val - start.val) (a.val.length - start.val) - 1)
            = stop.val - 1 := by omega
        rw [hidx, he2 (by omega)]
      · exact (List.take_prefix _ _).isInfix.trans (List.drop_suffix _ _).isInfix
    · simp
  · simp

theorem extract_holds : Statements.extract_spec := by
  intro H inst host system prompt task hinfer
  unfold extract
  obtain ⟨⟨reply, h'⟩, hr⟩ := hinfer host system prompt task
  simp only [Statements.counting, hr]
  step with object_span_spec as ⟨out, hout⟩
  exact ⟨by simp, reply.val, by simp, hout⟩

end Proofs
