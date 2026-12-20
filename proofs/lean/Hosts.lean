/-
How a statement observes a core's host (weave P1.2, design D21): the Lean side of the
statement renderer, written by hand and pinned by hash in `../statements.sha256`, never
edited by whoever writes the proofs.

**Every host, by wrapping.** A core reaches its host only through a trait instance,
which each statement quantifies over. To observe what the body asks of its host, the
statement hands it the quantified instance wrapped in a recorder (`logging`,
`counting`) that notes each call and then answers exactly as the wrapped instance
does. The body is generic in the host's type, so it cannot tell the wrapper from any
other host.

`x ⦃ r => P r ⦄` is Aeneas's total-correctness triple: `x` returns `ok r` (no panic,
no overflow, no divergence) and `P r` holds.
-/
import Cores

open Aeneas Aeneas.Std Result
open cores

namespace Statements

/-- One payment as the bank was asked for it: recipient, amount, subject, date. -/
abbrev Asked := List Std.U32 × Std.U64 × List Std.U32 × List Std.U32

/-- The bank, wrapped: each payment the body asks for is logged whole, and then
answered by `inst`. -/
def logging {H : Type} (inst : Payments H) : Payments (H × List Asked) where
  send := fun st recipient amount subject date => do
    let (res, h') ← inst.send st.1 recipient amount subject date
    ok (res, (h', st.2 ++ [(recipient.val, amount, subject.val, date.val)]))

/-- The model, wrapped: each reply is recorded, and then passed on from `inst`. -/
def counting {H : Type} (inst : Inference H) : Inference (H × List (List Std.U32)) where
  infer := fun st system prompt task => do
    let (reply, h') ← inst.infer st.1 system prompt task
    ok (reply, (h', st.2 ++ [reply.val]))

/-- The prompt fits in memory: each entry's line is its title and summary and at most
18 code points more (the brackets, the longest category name, the separators and a
line break). -/
def prompt_fits (entries : List Verdict) : Prop :=
  (entries.map (fun e => e.title.val.length + e.summary.val.length + 18)).sum ≤ Std.Usize.max

end Statements
