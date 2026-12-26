/-
The proofs of HandleLLMError's and NotifyUser's statements: fixed wording, then a text.
Checked by `../../gate/check.sh`.
-/
import Proofs.Text

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

theorem handle_llm_error_holds : Statements.handle_llm_error_spec := by
  intro H inst host message hsend hfit
  unfold handle_llm_error
  step as ⟨s, s_post⟩
  have hs : s.val = Statements.apology := by subst s_post; rfl
  have hl : s.val.length = 25 := by rw [hs]; rfl
  step with push_word_spec as ⟨t1, h1⟩
  step with push_all_spec as ⟨t2, h2⟩
  obtain ⟨⟨res, h'⟩, hres⟩ := hsend host t2
  have htext : t2.val = Statements.apology ++ message.val := by simp [h2, h1, hs]
  have hrun : (Statements.replying inst).send (host, []) t2 = ok (res, (h', [t2.val])) := by
    simp [Statements.replying, hres]
  rw [hrun, WP.spec_ok]
  exact ⟨t2, htext, rfl, hres⟩

theorem notify_user_holds : Statements.notify_user_spec := by
  intro H inst host reason hsend hfit
  unfold notify_user
  step as ⟨s, s_post⟩
  have hs : s.val = Statements.refusal := by subst s_post; rfl
  have hl : s.val.length = 37 := by rw [hs]; rfl
  step with push_word_spec as ⟨t1, h1⟩
  step with push_all_spec as ⟨t2, h2⟩
  obtain ⟨⟨res, h'⟩, hres⟩ := hsend host t2
  have htext : t2.val = Statements.refusal ++ reason.val := by simp [h2, h1, hs]
  have hrun : (Statements.replying inst).send (host, []) t2 = ok (res, (h', [t2.val])) := by
    simp [Statements.replying, hres]
  rw [hrun, WP.spec_ok]
  exact ⟨t2, htext, rfl, hres⟩

end Proofs
