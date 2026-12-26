/-
The proof of SendReply's statement. Checked by `../../gate/check.sh`.
-/
import Proofs.Text

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

theorem send_reply_holds : Statements.send_reply_spec := by
  intro H inst host text hsend
  obtain ⟨⟨res, h'⟩, hres⟩ := hsend host text
  simp [send_reply, Statements.replying, hres]

end Proofs
