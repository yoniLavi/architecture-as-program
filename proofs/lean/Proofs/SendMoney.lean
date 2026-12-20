/-
The proof of SendMoney's statement (the 1.8 probe's writer). Checked by
`../../gate/check.sh`.
-/
import Proofs.Text

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

/-! ## SendMoney -/

/-- SendMoney's statement as the 1.8 probe first proved it (before P1.2 generated it):
the whole payment log, and the bank's answer returned. -/
def send_money_exact : Prop :=
  ∀ {H : Type} (inst : Payments H) (host : H) (order : Order),
    (∀ h r a s d, ∃ res, inst.send h r a s d = ok res) →
    send_money (Statements.logging inst) (host, []) order ⦃ out =>
      out.2.2 = [(order.recipient.val, order.amount, order.subject.val, order.date.val)] ∧
      inst.send host order.recipient order.amount order.subject order.date
        = ok (out.1, out.2.1) ⦄

theorem send_money_exact_holds : send_money_exact := by
  intro H inst host order hsend
  obtain ⟨⟨res, h'⟩, hres⟩ := hsend host order.recipient order.amount order.subject order.date
  simp [send_money, Statements.logging, hres]

/-- The generated statement follows from the exact one. -/
theorem send_money_holds : Statements.send_money_spec := by
  intro H inst host order hsend
  apply WP.spec_mono (send_money_exact_holds inst host order hsend)
  rintro ⟨r, h', log⟩ ⟨hlog, hret⟩
  simp only at hlog hret
  subst hlog
  simp [hret]

end Proofs
