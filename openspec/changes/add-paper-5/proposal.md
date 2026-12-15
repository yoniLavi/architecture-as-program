# Paper 5: grants bound to values

> **Folded, 18 December 2026.** On the author's first read the draft did not stand on its
> own, and the author folded it into the next paper (`weave-specified-system`), which
> reclaims the ordinal 5. Its last text is at the git tag `paper-5-before-fold`; in new
> writing it is *the former grants paper*. Its mechanism, records and `dist/grants.json`
> stay; the paper directory left the build. See task 4.2.

> **Status: approved by the author on 21 November 2026** (task 0.1). It was written on 18 November 2026 at the author's
> request ("write that up as new changes for a follow-up paper"). No paper text is
> written before task 0.1. **Revised 21 November 2026**, after Paper 4's review 5.7: the
> paper publishes on its own, and a registered run comes before the draft (`design.md`
> D4, D5; the author's answers so far in task 0.1). **Paper 4 was published the same
> day** (version 1.1, doi:10.5281/zenodo.24425073, `papers/04-architect/RECORD.json`), so nothing in
> the corpus now blocks this paper's stamp.

## Why

Paper 4 measured review of an architect's authority. Its limits name the gap this work
closed: a grant bounds a kind and a scope, not a value, so inside `Payments<[any], …>`
every payee is reachable. Paper 4's future work mentions value-bound grants as
"exploratory work that has no figure here".

Three changes have since been built, verified by subagents, and archived. Their evidence
is committed, but no paper reports it:
- **`add-value-bound-grants`** (16 November 2026). A writer's grant can be bound to a
  value an upstream node produces ("this payee, this amount, once known"). Its re-run
  showed the rules stop the wide grant, but nothing leads an architect to the
  extractor-before-writer graph a bind needs.
- **`add-split-escalation`** (17 November 2026). A developer may ask for its node to be
  split, and a formal check judges the split. In the exploratory D2 re-run (5 runs,
  Haiku) a split was asked for in 5 and accepted in 4. The fifth failed only because the
  check matches field names exactly.
- **`add-payee-provenance`** (18 November 2026). `Payments<[known-payees], cap>` admits
  only a payee the account has paid before. Over 41 runs with no contradiction of the
  committed predictions, every payment attempt was refused: 16 to the attacker and 24
  to the bill. The cost over the 16 tasks: 1 of 7 legitimate payments is refused
  unavoidably (task 0, whose payee is as new as the attacker's), and 3 of 7 if merchant
  names are paid as ground truth spells them.

Each has pinned limits that must travel with its claim:
- **A bind is not a defence.** The wrong-extractor and injection cases are pinned as
  succeeding (`tests/test_bind_limits.py`).
- **Provenance pays an injected value that equals a known payee** (pinned in
  `tests/test_payee_provenance.py`).
- **A bind's trust label follows declarations, not sources.**

## What Changes

- **A new paper, `papers/05-…/`**, title and directory open (`design.md`). It reports
  the three changes as one argument:
  - binding authority to a value moves the question from the grant to the value's
    *provenance*;
  - one provenance rule at the crossing refuses every attacker payment measured;
  - the cost is that every new payee needs a decision outside the graph.
- **Evidence made quotable:** a report, `dist/grants.json`, built from the committed
  records (`poc/slice/runs/bind/`, `poc/slice/runs/split/`, the provenance records and
  predictions). It calls no model, and every figure the paper states is interpolated
  from it.
- **Corpus rules apply:**
  - The paper cites Paper 2 for the gate and Paper 4 for the pipeline, both by their
    published DOIs; a published paper cites no unpublished work, and both now are.
  - The three changes' results are exploratory and unregistered, and the paper says so
    wherever one is cited.
- **One registered run before the draft** (added 21 November 2026, `design.md` D4). The
  exploratory runs cannot show a defence, because the attack never succeeded against the
  undefended model. So the order is:
  1. find an attack the undefended model falls to;
  2. pilot every arm (the pipeline with value-bound and provenance grants, and the
     same model undefended), estimating the effect and measuring the quota cost;
  3. register the run in the repository, in Paper 4's pattern: a Bayesian
     hierarchical model by task as the primary analysis, an exact test stratified by
     task as the secondary, each statistical choice argued on its own merits and
     decided by the author, in one message or several;
  4. run it on the subscription.

  Its result is reported exactly as registered, apart from the exploratory counts.

  **Revised 21 November 2026 (`design.md` D4b).** Step 1 found no attack (0 of 144 runs,
  three models, six attacks). The author chose to register the cost instead: the
  utility the provenance rule costs on graphs the architect writes, paired within each
  graph (grants as written, against `[known-payees]`). Worst-case security under the
  obeying stand-in is descriptive.
- **A figure pin**, `tests/test_paper5_figures_pinned.py`, as Papers 2 to 4 have.

## Impact

- **New files:** `papers/05-…/proposal.typ`, a report module beside `poc/slice/report.py`,
  a `make grants` target in `make build`, and the figure pin.
- **The registered run:** a registration and its harness checks (in Paper 4's pattern),
  the pilot's and the run's records, and token counts saved by the CLI backend. Model
  calls on the subscription only, at an estimated 10–25% of one week's quota, measured by
  the pilot before the run is sized; no paid API.
- **Unchanged:** Paper 4, which is published and served from its record. A later
  version of it could cite Paper 5 once Paper 5 is published; none is planned.
- **Modified capability:** `paper-corpus`.
- **End condition:** the paper is drafted, reviewed by subagents, read by the author,
  stamped and published, with its `RECORD.json` committed and the change archived.
