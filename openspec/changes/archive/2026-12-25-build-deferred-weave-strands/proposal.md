# Build the deferred strands of the weave

**Status: archived 25 December 2026 with nothing built**, by its own end condition ("When it
ends", below). The next experiment, `second-coverage-run`, was designed that day and needs
none of the four parts: its call bounds are read from the effect log's counts, so they need
no meter, and the composition check classifies edges, not bodies. The author chose the
archive with that change's question 6. No task was started and the change was never
approved, so its spec deltas were removed (their text is at `e3c10af`) and
no main spec moved. The rest of this file is as proposed, kept for whoever needs a part.

**As proposed 24 December 2026, not approved.** It holds what `weave-specified-system`
planned and did not build. Its author decision 0.2 (design D18) deferred these because no
outcome of the experiment used them; the author chose on 24 December 2026 to keep them in a
change of their own rather than drop them.

## Why

Three things the graph can state are not yet enforced or checked:

- **A budget is written and not metered.** The grammar takes `Calls`, `Tokens`, `Requests`
  and `Bytes`, and the validator refuses a widening one, but nothing counts a use:
  `scripts/type_parser.py` says so, and a budgeted handle reaching the runtime is refused as
  an unrecognised shape. In notebook entry 02, three bodies made one more round of look-ups
  than the reference, and only a bound on calls could tell. Whether that is a defect is open.
- **Two contracts on one edge are never compared.** A producer that ensures 600 characters
  before a consumer that requires 512 is found out at run time. The check exists as a spike
  (`spikes/specified-architecture/s2/implication.py`), and the relational atom's half of it
  was deferred with it.
- **A request for more authority has no route.** `docs/ROADMAP.md`, step 5, says that
  escalation must change the graph. Today a developer agent can only be refused.

The fourth part is a convenience: a module that shows a developer agent its node's
specification as code. In the experiment 46 of 48 trials were accepted without it.

## What changes

- Budgets are metered on both tiers, a child's drawing on its parent's, and a proved bound
  narrows a declared one.
- The validator reports whether each edge's guarantee implies its requirement, and rejects
  contradicted and vacuous contracts.
- A developer's request for authority becomes a graph diff that is reviewed.
- A per-node module is generated from the graph and the WIT, and grants nothing.

## Not in this change

- No experiment and no model call. A run that uses any of this registers on its own.
- No solver: the implication check stays within the closed vocabulary.
- No contract atoms for a sum's variant or a list's elements, though entry 02 found the
  vocabulary short of them. That is a question of its own.
- No change to a published paper's figures or to a closed notebook entry.

## When it ends

The four parts are independent, and each is built only when a paper or an experiment needs
it. A part that nothing has needed when the next experiment is designed is dropped, and the
change is archived with whatever was built.
