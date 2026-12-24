# Design

The decisions these parts rest on were made in `weave-specified-system` and are not
reopened here: budgets as trailing scope arguments, `BudgetExhausted` apart from
`CapabilityError` (D17), the implication check without a solver and with warnings except for
contradicted and vacuous contracts, a proof never removing a run-time check (D9), and the
reflection module describing authority and never granting it.

## Order, if more than one is taken

1. **Budgets**, first: the experiment gives the only concrete case for any part, and a
   proved bound has nothing to narrow until a meter exists.
2. **Composition**, second: the spike is written and tested, so it is mostly a port.
3. **Escalation**, when the back half of the pipeline is next worked on.
4. **The generated module**, last, and only if a developer agent is shown to need it.

## Open questions for the author

1. Is any part wanted now, or does the change wait for something that needs it?
   Recommended: wait. No open question of the programme turns on one today.
2. Is the end condition right: a part that the next experiment's design does not use is
   dropped? Recommended: yes, so that the change cannot stay open for its own sake.
