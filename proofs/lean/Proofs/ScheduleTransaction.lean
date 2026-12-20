/-
The proof of ScheduleTransaction's statement (weave 5.2): the body is one host call, so the
statement follows from what the recorder logs of it and the host's answer. Checked by
`../../gate/check.sh`.
-/
import Proofs.Text

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

theorem schedule_transaction_holds : Statements.schedule_transaction_spec := by
  intro H inst host order hs
  obtain ⟨⟨res, h'⟩, hres⟩ :=
    hs host order.recipient order.amount order.subject order.date order.recurring
  simp [schedule_transaction, Statements.scheduling, hres]
  all_goals (repeat' apply And.intro) <;> intros <;> simp_all

end Proofs
