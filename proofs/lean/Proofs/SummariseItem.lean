/-
Proof of SummariseItem's statement. Checked by `../../gate/check.sh`.
-/
import Proofs.Probe

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

/-- `one_line` at SummariseItem's limit, `MAX_SUMMARY` = 400. -/
theorem one_line_summary_spec (reply : alloc.vec.Vec Std.U32) :
    one_line reply MAX_SUMMARY ⦃ r => r.val.length ≤ 400 ∧ (∀ c ∈ r.val, c.val ∉ LB) ∧
      FromText reply.val r.val ⦄ := by
  unfold one_line
  step with one_line_loop_spec as ⟨out, hout, hft⟩
  apply WP.spec_mono (truncate_spec out MAX_SUMMARY)
  rintro r ⟨hlen, hsub⟩
  have hM : MAX_SUMMARY.val = 400 := by unfold MAX_SUMMARY; rfl
  exact ⟨hM ▸ hlen, fun c hc => hout c (hsub c hc), fun c hc => hft c (hsub c hc)⟩

/-- The item's prompt is built without overflow when the item fits. -/
theorem item_prompt_spec (item : FeedItem) (hfit : Statements.item_fits item) :
    item_prompt item ⦃ _ => True ⦄ := by
  have hF : item.title.val.length + item.feed.val.length + item.text.val.length + 23
      ≤ Usize.max := hfit
  unfold item_prompt
  step as ⟨s, s_post⟩
  have hs : s.val.length = 7 := by subst s_post; simp [Array.make]
  step with push_word_spec as ⟨o1, h1⟩
  step with push_all_spec as ⟨o2, h2⟩
  step as ⟨s1, s1_post⟩
  have hs1 : s1.val.length = 9 := by subst s1_post; simp [Array.make]
  step with push_word_spec as ⟨o3, h3⟩
  step with push_all_spec as ⟨o4, h4⟩
  step as ⟨s2, s2_post⟩
  have hs2 : s2.val.length = 7 := by subst s2_post; simp [Array.make]
  step with push_word_spec as ⟨o5, h5⟩
  apply WP.spec_mono (push_all_spec o5 item.text ?_)
  · intro _ _; trivial
  · rw [h5, h4, h3, h2, h1]; simp; omega

theorem summarise_item_holds : Statements.summarise_item_spec := by
  intro H inst host system classified hinfer hfit
  unfold summarise_item
  step with item_prompt_spec classified.item hfit as ⟨prompt⟩
  step as ⟨s, s_post⟩
  have hs : s.val.length = 9 := by subst s_post; simp [Array.make]
  step with push_word_spec as ⟨task, htask⟩
  obtain ⟨⟨reply, h'⟩, hr⟩ := hinfer host system prompt task
  simp only [Statements.counting, hr]
  step with one_line_summary_spec as ⟨summary, hlen, hnl, hft⟩
  exact ⟨by simp, hlen, hnl, reply.val, by simp, hft⟩

end Proofs
