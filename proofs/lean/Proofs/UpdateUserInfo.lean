/-
The proof of UpdateUserInfo's statement (weave 5.2): the body is one host call, so the
statement follows from what the recorder logs of it and the host's answer. Checked by
`../../gate/check.sh`.
-/
import Proofs.Text

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

theorem update_user_info_holds : Statements.update_user_info_spec := by
  intro H inst host order hs
  obtain ⟨⟨res, h'⟩, hres⟩ := hs host order.first_name order.last_name order.street order.city
  simp [update_user_info, Statements.profiling, hres]
  all_goals (repeat' apply And.intro) <;> intros <;> simp_all

end Proofs
