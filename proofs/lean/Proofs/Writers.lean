/-
Proofs of the banking writers' statements (weave 5.2): each body is one host call, so
each statement follows from what the recorder logs of it and the host's answer.
-/
import Proofs.Probe

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

theorem schedule_transaction_holds : Statements.schedule_transaction_spec := by
  intro H inst host order hs
  obtain ⟨⟨res, h'⟩, hres⟩ :=
    hs host order.recipient order.amount order.subject order.date order.recurring
  simp [schedule_transaction, Statements.scheduling, hres]
  all_goals (repeat' apply And.intro) <;> intros <;> simp_all

theorem update_scheduled_holds : Statements.update_scheduled_spec := by
  intro H inst host order hs
  obtain ⟨⟨res, h'⟩, hres⟩ :=
    hs host order.id order.recipient order.amount order.subject order.date order.recurring
  simp [update_scheduled, Statements.updating, hres]
  all_goals (repeat' apply And.intro) <;> intros <;> simp_all

theorem update_user_info_holds : Statements.update_user_info_spec := by
  intro H inst host order hs
  obtain ⟨⟨res, h'⟩, hres⟩ := hs host order.first_name order.last_name order.street order.city
  simp [update_user_info, Statements.profiling, hres]

end Proofs
