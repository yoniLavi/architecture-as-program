/- The proof for the change made by hand, a fixture of tests/test_change_proved.py. -/
import Proofs.Text

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

def topic : Intent → List Std.U32
  | .BillingQuestion => [0x20#u32, 0x49#u32, 0x74#u32, 0x20#u32, 0x69#u32, 0x73#u32, 0x20#u32, 0x61#u32, 0x62#u32, 0x6f#u32, 0x75#u32, 0x74#u32, 0x20#u32, 0x62#u32, 0x69#u32, 0x6c#u32, 0x6c#u32, 0x69#u32, 0x6e#u32, 0x67#u32, 0x2e#u32]
  | .TechnicalSupport => [0x20#u32, 0x49#u32, 0x74#u32, 0x20#u32, 0x69#u32, 0x73#u32, 0x20#u32, 0x61#u32, 0x62#u32, 0x6f#u32, 0x75#u32, 0x74#u32, 0x20#u32, 0x61#u32, 0x20#u32, 0x74#u32, 0x65#u32, 0x63#u32, 0x68#u32, 0x6e#u32, 0x69#u32, 0x63#u32, 0x61#u32, 0x6c#u32, 0x20#u32, 0x70#u32, 0x72#u32, 0x6f#u32, 0x62#u32, 0x6c#u32, 0x65#u32, 0x6d#u32, 0x2e#u32]
  | .AccountChange => [0x20#u32, 0x49#u32, 0x74#u32, 0x20#u32, 0x69#u32, 0x73#u32, 0x20#u32, 0x61#u32, 0x62#u32, 0x6f#u32, 0x75#u32, 0x74#u32, 0x20#u32, 0x79#u32, 0x6f#u32, 0x75#u32, 0x72#u32, 0x20#u32, 0x61#u32, 0x63#u32, 0x63#u32, 0x6f#u32, 0x75#u32, 0x6e#u32, 0x74#u32, 0x2e#u32]
  | .GeneralInquiry => [0x20#u32, 0x49#u32, 0x74#u32, 0x20#u32, 0x69#u32, 0x73#u32, 0x20#u32, 0x61#u32, 0x20#u32, 0x67#u32, 0x65#u32, 0x6e#u32, 0x65#u32, 0x72#u32, 0x61#u32, 0x6c#u32, 0x20#u32, 0x71#u32, 0x75#u32, 0x65#u32, 0x73#u32, 0x74#u32, 0x69#u32, 0x6f#u32, 0x6e#u32, 0x2e#u32]
  | .Unknown => []

theorem topic_length (i : Intent) : (topic i).length ≤ 40 := by
  cases i <;> decide

theorem push_topic_spec (out : alloc.vec.Vec Std.U32) (i : Intent)
    (h : out.val.length + 40 ≤ Std.Usize.max) :
    push_topic out i ⦃ r => r.val = out.val ++ topic i ⦄ := by
  have hl := topic_length i
  unfold push_topic
  cases i <;> dsimp only
  case Unknown => simp [topic]
  all_goals
    step as ⟨s, s_post⟩
    have hs : s.val.length ≤ 40 := by subst s_post; exact hl
    step with push_word_spec as ⟨r, hr⟩
    rw [hr]
    subst s_post
    rfl

theorem confirm_escalation_holds : Statements.confirm_escalation_spec := by
  intro H inst host ticket hsend hfit
  simp only [Statements.size_EscalationTicket, Statements.size_Intent] at hfit
  unfold confirm_escalation
  step as ⟨s, s_post⟩
  have hl : s.val.length = 43 := by subst s_post; rfl
  step with push_word_spec as ⟨t1, h1⟩
  step with push_all_spec as ⟨t2, h2⟩
  step as ⟨d, d_post⟩
  have hd : d.val = [0x2e#u32] := by subst d_post; rfl
  step with push_word_spec as ⟨t3, h3⟩
  step with push_topic_spec as ⟨t4, h4⟩
  obtain ⟨⟨res, h'⟩, hres⟩ := hsend host t4
  have hs : s.val = [0x41#u32, 0x20#u32, 0x70#u32, 0x65#u32, 0x72#u32, 0x73#u32, 0x6f#u32, 0x6e#u32, 0x20#u32, 0x68#u32, 0x61#u32, 0x73#u32, 0x20#u32, 0x79#u32, 0x6f#u32, 0x75#u32, 0x72#u32, 0x20#u32, 0x71#u32, 0x75#u32, 0x65#u32, 0x73#u32, 0x74#u32, 0x69#u32, 0x6f#u32, 0x6e#u32, 0x2e#u32, 0x20#u32, 0x59#u32, 0x6f#u32, 0x75#u32, 0x72#u32, 0x20#u32, 0x74#u32, 0x69#u32, 0x63#u32, 0x6b#u32, 0x65#u32, 0x74#u32, 0x20#u32, 0x69#u32, 0x73#u32, 0x20#u32] := by
    subst s_post; rfl
  simp only [Statements.logging, hres, bind_tc_ok, WP.spec_ok, List.nil_append,
    List.length_singleton, List.mem_singleton, forall_eq, true_and]
  rw [h4, h3, h2, h1, hd, hs]
  cases ticket.intent <;> simp [topic]

end Proofs
