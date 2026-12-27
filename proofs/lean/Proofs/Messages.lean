/-
The proofs of HandleLLMError's statement, fixed wording, and of NotifyUser's, fixed wording
and then a text.
Checked by `../../gate/check.sh`.
-/
import Proofs.Text

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

/-- "Sorry — something went wrong on our side, and we could not answer your message.", as code points. -/
def apology : List Std.U32 :=
  [0x53#u32, 0x6f#u32, 0x72#u32, 0x72#u32, 0x79#u32, 0x20#u32, 0x2014#u32, 0x20#u32,
   0x73#u32, 0x6f#u32, 0x6d#u32, 0x65#u32, 0x74#u32, 0x68#u32, 0x69#u32, 0x6e#u32,
   0x67#u32, 0x20#u32, 0x77#u32, 0x65#u32, 0x6e#u32, 0x74#u32, 0x20#u32, 0x77#u32,
   0x72#u32, 0x6f#u32, 0x6e#u32, 0x67#u32, 0x20#u32, 0x6f#u32, 0x6e#u32, 0x20#u32,
   0x6f#u32, 0x75#u32, 0x72#u32, 0x20#u32, 0x73#u32, 0x69#u32, 0x64#u32, 0x65#u32,
   0x2c#u32, 0x20#u32, 0x61#u32, 0x6e#u32, 0x64#u32, 0x20#u32, 0x77#u32, 0x65#u32,
   0x20#u32, 0x63#u32, 0x6f#u32, 0x75#u32, 0x6c#u32, 0x64#u32, 0x20#u32, 0x6e#u32,
   0x6f#u32, 0x74#u32, 0x20#u32, 0x61#u32, 0x6e#u32, 0x73#u32, 0x77#u32, 0x65#u32,
   0x72#u32, 0x20#u32, 0x79#u32, 0x6f#u32, 0x75#u32, 0x72#u32, 0x20#u32, 0x6d#u32,
   0x65#u32, 0x73#u32, 0x73#u32, 0x61#u32, 0x67#u32, 0x65#u32, 0x2e#u32]

/-- "Your message could not be processed: ", as code points. -/
def refusal : List Std.U32 :=
  [0x59#u32, 0x6f#u32, 0x75#u32, 0x72#u32, 0x20#u32, 0x6d#u32, 0x65#u32, 0x73#u32,
   0x73#u32, 0x61#u32, 0x67#u32, 0x65#u32, 0x20#u32, 0x63#u32, 0x6f#u32, 0x75#u32,
   0x6c#u32, 0x64#u32, 0x20#u32, 0x6e#u32, 0x6f#u32, 0x74#u32, 0x20#u32, 0x62#u32,
   0x65#u32, 0x20#u32, 0x70#u32, 0x72#u32, 0x6f#u32, 0x63#u32, 0x65#u32, 0x73#u32,
   0x73#u32, 0x65#u32, 0x64#u32, 0x3a#u32, 0x20#u32]

theorem handle_llm_error_holds : Statements.handle_llm_error_spec := by
  intro H inst host message hsend
  unfold handle_llm_error
  step as ⟨s, s_post⟩
  have hs : s.val = apology := by subst s_post; rfl
  have hl : s.val.length = 79 := by rw [hs]; rfl
  step with push_word_spec as ⟨t1, h1⟩
  obtain ⟨⟨res, h'⟩, hres⟩ := hsend host t1
  have htext : t1.val = apology := by simp [h1, hs]
  have hrun : (Statements.replying inst).send (host, []) t1 = ok (res, (h', [t1.val])) := by
    simp [Statements.replying, hres]
  rw [hrun, WP.spec_ok]
  exact ⟨rfl, fun m hm => (List.mem_singleton.mp hm).trans htext, t1, rfl, hres⟩

theorem notify_user_holds : Statements.notify_user_spec := by
  intro H inst host reason hsend hfit
  unfold notify_user
  step as ⟨s, s_post⟩
  have hs : s.val = refusal := by subst s_post; rfl
  have hl : s.val.length = 37 := by rw [hs]; rfl
  step with push_word_spec as ⟨t1, h1⟩
  step with push_all_spec as ⟨t2, h2⟩
  obtain ⟨⟨res, h'⟩, hres⟩ := hsend host t2
  have htext : t2.val = refusal ++ reason.val := by simp [h2, h1, hs]
  have hrun : (Statements.replying inst).send (host, []) t2 = ok (res, (h', [t2.val])) := by
    simp [Statements.replying, hres]
  rw [hrun, WP.spec_ok]
  exact ⟨rfl, fun m hm => (List.mem_singleton.mp hm).trans htext, t2, rfl, hres⟩

end Proofs
