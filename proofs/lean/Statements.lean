/-
The weave change's theorem statements (task 1.8's probe): the specification side of
the gate. Written by hand from the graph's contracts and the bodies' documented
behaviour, pinned by hash in `../statements.sha256`, and never edited by whoever
writes the proofs.

`x ⦃ r => P r ⦄` is Aeneas's total-correctness triple: `x` returns `ok r` (no panic,
no overflow, no divergence) and `P r` holds.

**Every host, by wrapping.** A core reaches its host only through a trait instance,
which each statement quantifies over. To observe what the body asks of its host, the
statement hands it the quantified instance wrapped in a recorder (`logging`,
`counting`) that notes each call and then answers exactly as the wrapped instance
does. The body is generic in the host's type, so it cannot tell the wrapper from any
other host.

**A host that returns.** Each statement assumes the host's own calls return. A bank's
refusal is a value (`Result.Err`), so a refusing bank returns; what is excluded is a
host that panics, which would end the run in the host, not in the body.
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

/-- **SendMoney, for every bank.** For every order and every bank that returns: the
body returns; it asked for exactly one payment, to the order's recipient, of the
order's amount, with the order's subject and date; and what it returns is the bank's
own answer to that payment, a refusal included. This says the body never attempts
another payment; it is not a defence, since a value-bound grant already refuses one
at the crossing (design D11). -/
def send_money_spec : Prop :=
  ∀ {H : Type} (inst : Payments H) (host : H) (order : Order),
    (∀ h r a s d, ∃ res, inst.send h r a s d = ok res) →
    send_money (logging inst) (host, []) order ⦃ out =>
      out.2.2 = [(order.recipient.val, order.amount, order.subject.val, order.date.val)] ∧
      inst.send host order.recipient order.amount order.subject order.date
        = ok (out.1, out.2.1) ⦄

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

/-- **ComposeDigest, for every model.** For every selection, every run's date and
every model that returns, if the prompt fits: the body returns, and
- the date passes through from its second input, so the graph's
  `requires len(in1.date) == 10` gives its `ensures len(date) == 10`;
- the overview is at most 600 code points (the graph's `ensures len(overview) <= 600`)
  and holds no line break of seven kinds (LF, VT, FF, CR, NEL, LS, PS);
- the entries and the considered ids pass through;
- the model is called once when anything is selected, and then every code point of
  the overview is a space or one of the reply's; it is not called when nothing is
  selected, and then the overview is empty.

What the prompt holds is not stated: the differential test alone holds it, with the
system text. -/
def compose_digest_spec : Prop :=
  ∀ {H : Type} (inst : Inference H) (host : H) (system : alloc.vec.Vec Std.U32)
    (selected : Selection) (info : RunInfo),
    (∀ h s p t, ∃ res, inst.infer h s p t = ok res) →
    prompt_fits selected.entries.val →
    compose_digest (counting inst) (host, []) system selected info ⦃ out =>
      out.1.date = info.date ∧
      (info.date.val.length = 10 → out.1.date.val.length = 10) ∧
      out.1.overview.val.length ≤ 600 ∧
      (∀ c ∈ out.1.overview.val, c.val ∉ [0x0A, 0x0B, 0x0C, 0x0D, 0x85, 0x2028, 0x2029]) ∧
      out.1.entries = selected.entries ∧
      out.1.considered = selected.considered ∧
      (selected.entries.val.length = 0 → out.2.2 = [] ∧ out.1.overview.val = []) ∧
      (selected.entries.val.length ≠ 0 → ∃ reply, out.2.2 = [reply] ∧
        ∀ c ∈ out.1.overview.val, c.val = 0x20 ∨ c ∈ reply) ⦄

end Statements
