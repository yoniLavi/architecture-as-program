/-
The statements as expected, written by hand from the graph, the overlay and the
supplement (weave P1.2, design D21), **independently of the generator**
(`poc/statements.py`), before it was written. `Agree.lean` proves each generated
statement equal to its reference by `rfl`, so a generator that drops, weakens or
reorders a clause fails the build of `make proofs`.

Their independence is limited: the same author wrote the generator, and could make one
mistake twice. A reader checking what a statement says can write their own copy here.
-/
import Hosts

open Aeneas Aeneas.Std Result
open cores

namespace Reference

/-- SendMoney: every payment attempted carries the order's recipient, amount, subject
and date (the relational atoms, as overlaid); exactly one is attempted, and the body
returns the bank's own answer (added at the gate). -/
def send_money_spec : Prop :=
  ∀ {H : Type} (inst : Payments H) (host : H) (order : Order),
    (∀ h r a s d, ∃ res, inst.send h r a s d = ok res) →
    send_money (Statements.logging inst) (host, []) order ⦃ out =>
      (∀ p ∈ out.2.2, p.1 = order.recipient.val) ∧
      (∀ p ∈ out.2.2, p.2.1 = order.amount) ∧
      (∀ p ∈ out.2.2, p.2.2.1 = order.subject.val) ∧
      (∀ p ∈ out.2.2, p.2.2.2 = order.date.val) ∧
      out.2.2.length = 1 ∧
      inst.send host order.recipient order.amount order.subject order.date
        = ok (out.1, out.2.1) ⦄

/-- ComposeDigest: under the graph's `requires`, at most one model call (the budget,
as overlaid); the graph's two `ensures`; date, entries and considered ids passed
through (as overlaid); and, added at the gate, no line break, and the model's role. -/
def compose_digest_spec : Prop :=
  ∀ {H : Type} (inst : Inference H) (host : H) (system : alloc.vec.Vec Std.U32)
    (selected : Selection) (info : RunInfo),
    (∀ h s p t, ∃ res, inst.infer h s p t = ok res) →
    Statements.prompt_fits selected.entries.val →
    info.date.val.length = 10 →
    compose_digest (Statements.counting inst) (host, []) system selected info ⦃ out =>
      out.2.2.length ≤ 1 ∧
      out.1.date.val.length = 10 ∧
      out.1.overview.val.length ≤ 600 ∧
      out.1.date.val = info.date.val ∧
      out.1.entries.val = selected.entries.val ∧
      out.1.considered.val = selected.considered.val ∧
      (∀ c ∈ out.1.overview.val, c.val ∉ [0x0A, 0x0B, 0x0C, 0x0D, 0x85, 0x2028, 0x2029]) ∧
      (selected.entries.val.length = 0 → out.2.2 = [] ∧ out.1.overview.val = []) ∧
      (selected.entries.val.length ≠ 0 → ∃ reply, out.2.2 = [reply] ∧
        ∀ c ∈ out.1.overview.val, c.val = 0x20 ∨ c ∈ reply) ⦄

end Reference
