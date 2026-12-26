/-
The proof of EscalateToHuman's statement. Checked by `../../gate/check.sh`.
-/
import Proofs.Text

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

theorem ticket_number_spec (question : alloc.vec.Vec Std.U32) :
    ticket_number question ⦃ n =>
      n.val = Statements.ticket_number question.val ∧ n.val < 99991 ⦄ := by
  unfold ticket_number ticket_number_loop
  apply loop.spec_decr_nat
    (measure := fun (s : Std.U32 × Std.Usize) => question.val.length - s.2.val)
    (inv := fun s => s.2.val ≤ question.val.length ∧ s.1.val < 99991 ∧
      s.1.val = Statements.ticket_number (question.val.take s.2.val))
  · rintro ⟨n, i⟩ ⟨hi, hn, heq⟩
    simp only at hi hn heq
    dsimp only
    unfold ticket_number_loop.body
    dsimp only
    split
    · have hlt : i.val < question.val.length := by scalar_tac
      step*
      refine ⟨by scalar_tac, by scalar_tac, ?_, by scalar_tac⟩
      rw [i6_post, List.take_succ_eq_append_getElem hlt]
      unfold Statements.ticket_number at heq ⊢
      rw [List.foldl_append, ← heq]
      simp_all
    · have hl : i.val = question.val.length := by scalar_tac
      simp only [WP.spec_ok]
      rw [hl, List.take_length] at heq
      exact ⟨heq, hn⟩
  · simp [Statements.ticket_number]

theorem ticket_spec (question : alloc.vec.Vec Std.U32) :
    ticket question ⦃ r => r.val.map (·.val) = Statements.ticket question.val ⦄ := by
  unfold ticket
  step with ticket_number_spec as ⟨n, hn, hlt⟩
  step as ⟨s, s_post⟩
  have hs : s.val = [69#u32, 83#u32, 67#u32, 45#u32] := by subst s_post; rfl
  step with push_word_spec as ⟨t, ht⟩
  step*
  all_goals first
    | scalar_tac
    | (simp [*]; scalar_tac)
    | simp_all [Statements.ticket]

theorem escalate_to_human_holds : Statements.escalate_to_human_spec := by
  intro H inst host question reason hemit hfit
  unfold escalate_to_human
  step with ticket_spec as ⟨id, hid⟩
  have hl : id.val.length = 9 := by
    have := congrArg List.length hid
    simpa [Statements.ticket] using this
  step with push_all_spec as ⟨e1, h1⟩
  step as ⟨s, s_post⟩
  have hs : s.val = [0x3a#u32, 0x20#u32] := by subst s_post; rfl
  step with push_word_spec as ⟨e2, h2⟩
  step with push_all_spec as ⟨e3, h3⟩
  obtain ⟨⟨b, h'⟩, hr⟩ := hemit host e3
  simp only [Statements.queueing, hr]
  simp [hid, h3, h2, h1, hs]

end Proofs
