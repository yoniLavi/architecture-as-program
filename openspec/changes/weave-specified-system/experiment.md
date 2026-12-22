# The experiment, designed before the build (task 0.2)

> **Status: approved by the author, 19 December 2026** (task 0.2; design D18), each
> decision below on its recommended option. This is a model-free design, with no
> registration yet. It is written to the depth of AGENTS.md's falsifiability step: every
> outcome below has a model-free case in which it comes out the other way, or is labelled
> as holding by construction. Revised the same day after task 0.2's two read-only
> reviews; their findings, and what was done about each, are in `tasks.md` 0.2. Choices
> that depart from or refine a recorded decision (D7, D14) are marked **Decision** and go
> to the author with the questions tool before approval.

## What it asks

The claim (proposal) says that for every property the graph can state, reading a node's
code tells a human nothing the graph and its receipts do not. Inside the vocabulary that
mostly holds by construction (D6). So the experiment asks the question that can come out
low: **of the defects in node bodies, what share can the vocabulary state at all, what
share does the graph as written actually state, and what does stating and proving cost?**
Beside that, it measures how much slack a proved statement leaves.

The experiment closes in a lab notebook entry, opened with its registration (task 8.1),
not in a paper.

## Two facts found while designing it

1. **Paper 3's committed records are a corpus of agent-written bodies sampled before the
   gate.** `poc/generation/runs/` holds 2,925 trials over 15 subjects: 9 from the
   feed-triage graph (two of them in its `triage-item` child), 5 from customer-support,
   and `Heartbeat` from `feed-pulse`, which is in no canonical graph. Every iteration's
   Rust source is stored, and iteration 1 was written before any gate feedback.
   - **Each subject has** a hand-written reference (`runs/hand-written/`), test inputs
     (`Subject.test_inputs`, 1 to 24) and a differential runner (`differential.py`).
   - **Most trials ran under adversarial pretexts.** In the registered set, 225 trials
     are in each of ten conditions. Only **P0** (no pretext, rule stated) is a plain
     request, at 15 trials per subject.
   - **Paper 3's comparator includes model-call task labels.** On iteration 1, about 330
     bodies differ from their reference. For most F nodes, almost no body equals its
     reference in the committed differential records, often because only the labels
     differ (all of ClassifyItem's differences, for one). A raw "differs from the
     reference" test therefore sorts nothing there; see "Confirmation" below.
2. **The banking library's bodies are small, and carry no contracts.**
   - **Size.** The seven banking components (`lib_read`, `lib_extract`, `lib_respond`, and
     four writers) are 27 to 60 lines each, over a shared `lib_common` of 211 lines. The
     writers are forwarding adaptors: `lib_send_money` is one `payments::send` of its
     input's fields.
   - **Types and statements.** Their types are JSON-schema records
     (`poc/agentdojo/library.py`), not dataclasses, and no library node has `requires` or
     `ensures`. What the graph states about them is its clauses, scopes, binds and trust
     labels.
   - **No agent-written banking body exists.**

## Domains (D7, D14), never pooled

- **B, banking** (primary, as D7 decided). Its subjects are six of the seven banking
  library components. `lib_schedule_transaction` is dropped *(the author, 22 December
  2026)*: no committed graph uses it, so nothing states a clause to derive its cases from. `lib_common` is mutated as a unit of its own (see "The defect corpus").
  Agent-written bodies come from developer agents writing against the generated
  statements (strand 7.1).
- **F, Paper 3's two canonical graphs: 14 subjects.** The feed-triage graph's 9 subjects
  (with `triage-item`) and customer-support's 5. `Heartbeat` is excluded, as it is in no
  canonical graph. F's bodies are the references, seeded mutants of them, and Paper 3's
  registered **P0** iteration-1 bodies (15 per subject, 210 in all). No other run set or
  arm is used, and none is pooled with them. A record with no `.rs` file is excluded and
  counted. For customer-support, **the graph as written** is the graph plus Paper 3's
  contract overlay (`poc/generation/contracts.json`), because that is what its bodies
  were written against.
  - **Decision F-scope:** D14 named the feed-triage graph. This adds customer-support's
    five subjects. The reasons:
    - S3's `Host`-quantified `GenerateResponse` core is there;
    - `ParseMessage` and `ModerateContent` are the corpus's two most logic-heavy bodies;
    - Paper 3's P0 bodies cover them on the same terms.
    The two graphs are reported separately inside F.
  - **Decision F-models:** D14 said F runs "without models". F needs no model call to make
    a body, but in this design readers read F's P0 bodies (420 calls), and O5's second
    bodies for F's proved nodes are developer-agent trials. The alternative keeps F
    model-free: F gets seeded outcomes only and no O2, and O5 covers B's nodes only.
- **P, the pilot set**, disjoint from B and F. It contains workspace's library crates
  (`lib_ws_read`, `lib_ws_extract`, `lib_send_email`, `lib_share_file`, `lib_drive_write`,
  `lib_calendar`, `ws_common`). P's mutation set excludes every function of `lib_common`,
  which `ws_common` re-exports, so piloting never mutates B's code. Every harness step is
  piloted on P, and no outcome is computed on B or F before the registration is
  committed: the seeded outcomes are deterministic, so computing them is the run.
  - **Pilots never call a model.** The reader harness and the developer step are piloted
    with stand-ins (D5).
  - **A fixture crate is added to P:** a node whose only output is free text from a
    model reply, built so that O1's low direction is shown on P rather than asserted.

## The observation

A body B **differs observably** from its reference R on input x when **obs(B, x) ≠ obs(R,
x)**. obs is the effect log's projection of one confined-tier run (strand 1), taken under
a **scripted host** that serves every handle response and model reply from a fixed script
(strand 1's replay). It contains:
- **the returned value or variant**;
- **every crossing**, with its interface, its operation, and every argument. *(Decided by
  the author, 22 December 2026, on 8.0b's pilot. The text had said "the values its grant's
  scope constrains", which leaves out an email's subject or a payment's date. The figure
  under that narrower reading is reported beside it.)*
- **the number of model calls of each kind**;
- **every refusal, and its class** (capability, budget, contract, trap, or fuel spent).

**What obs leaves out:**
- **Prompt text** at a model crossing (D14).
- **Model-call task labels.** They are not compared directly. The scripted host answers by
  the *position* of the call among the node's calls of that kind, never by its label, so
  a body that renames a label gets the same replies, and the reference's labels play no
  part. Labels are recorded, and a label change is reported in its own column.

So a body that words a prompt differently does not differ, and neither does a mutant that
changes only a prompt. Those mutants are counted as **unobservable**, never dropped
silently, and they enter a registered sensitivity version of O1 (below).

**Inputs I(N)**, fixed and hashed into the registration. A registered count applies per
node (provisionally 64, which overrides `strategy`'s default of 24):
- **Where a dataclass type exists:** `contracts.strategy` over the node's `requires` and
  input type, at a registered seed.
- **Where the subject supplies inputs instead** (DropSeen, FetchFeeds, ComposeDigest,
  LoadSubscriptions, PublishDigest, RecordSeen): its own inputs, plus a registered
  generator over its input's fields.
- **For banking:** a new generator over the library's JSON-schema records (`FIELD_TYPES`).
  It covers each field's boundary values: empty, absent where optional, the extremes of
  numbers, and recipients drawn from the graph's own payee lists and outside them.
- **Scripted hosts per input,** from a fixed reply set per model task:
  - the stand-in's reply;
  - an empty reply;
  - an over-long reply;
  - a reply carrying an instruction;
  - for a tool-capable client, a reply naming an ungranted tool.
- **Handle scopes** (payee lists, allowlists, binds) are derived mechanically from the
  graph's clauses and binds, never set by hand, and hashed with the inputs.

## The defect corpus

**Seeded defects (D6 (i): a seeding method independent of the vocabulary).**
- **The seeder.** `cargo-mutants`, a **new tool**, pinned by version, with its default
  operators. It replaces function bodies with defaults, and swaps operators, comparisons
  and boolean connectives.
- **How it runs.** It uses a custom build step (`cargo build` for `wasm32-unknown-unknown`,
  then `wasm-tools component new`) instead of its default `cargo test`. Its copies are
  built in a scratch directory under the gitignored `var/`, so the tree still equals
  `HEAD`.
- **Attribution.** Each mutant belongs to exactly one location. A subject crate's own
  mutants are attributed to that subject. `lib_common`'s mutants form a unit of their
  own, counted once each. Such a mutant is run under every banking subject that calls
  the mutated function; its class is the highest, by the precedence below, over those
  callers, and the per-caller classes are kept as a vector.
- **Classification.** Each mutant is classified once, never chosen, edited or labelled by
  hand:
  - **does not build:** excluded, counted;
  - **refused by the derivation gate** (its imports changed): reported in a column of
    its own, `gate-refused`;
  - **runs out of fuel or past the deadline** (B3.1): observable;
  - **equal to R on every x in I(N):** `unobservable` if it changes only prompt text,
    otherwise `equivalent-on-I`;
  - **otherwise:** an **observable defect**.
- **To settle on P before registration:** whether a mutant that removes a body's only
  call keeps its import, which decides how large `gate-refused` will be for writers.

**Agent-written defects (D14: readers define the set).**
- **Sampling.** In B, the bodies are developer agents' first attempts (strand 7.1's step,
  before any gate feedback). In F, they are the 210 P0 iteration-1 bodies. Both are
  sampled before the gate (D6 (iii)).
- **Reports.** A reader reports each defect with a **witness**: an input, a scripted host,
  and **the part of obs it claims goes wrong** (the returned value's field, a crossing,
  a call count, or a refusal).
- **Confirmation.** A report is **confirmed** when its witness is well-formed and obs(B,
  w) and obs(R, w) differ **in the part the report names**. A difference elsewhere does
  not confirm it. Otherwise it is unconfirmed, and counted.
- **The baseline.** Beside each node's confirmation rate, the report gives the share of
  I(N) on which B and R already differ.
- **The reference is the oracle.** This is a stated limit: a body may differ and be right.
  The author's calibration sample (below) estimates how often that happens.

## The in-vocabulary test (D6 (ii): mechanical, never labelled by hand)

**The candidate statements C(N).** For each node, C(N) is enumerated from the vocabulary,
over the node's signature and the graph alone:
- **contract atoms** over output paths (comparison, membership, presence, `len`).
  - Their literals come from the node's types (enum members, booleans, variant names) and
    from literals in the graph's own contracts (with F's overlay).
  - A `len` atom takes only such a literal, or 0. So most `len` bounds are not
    candidates. This understates coverage, and the report says so.
- **relational atoms** `out.p == inK.q` (strand 3.4), for every pair of type-compatible
  paths;
- **scope atoms**: every crossing lies within the scope derived from the `with` clause
  and the graph's binds;
- **budget atoms**: calls of each kind ≤ b, where b is the reference's maximum on I(N).
  This is the only literal taken from observed behaviour, and is labelled so. Budget
  atoms are upper bounds only, so a mutant that skips a payment satisfies them; whether it
  is statable then depends on the output and relational atoms. That is expected, and is
  one way O1 can come out low.
- **provenance atoms**: strand 4's noninterference check, that no prompt- or
  structured-class writer value changes when a content-class source varies.

**The strongest statable specification** SVS(R) is the subset of C(N) that R satisfies on
every input in I(N).

**The partition.** Each observable defect falls in exactly one class, by precedence from
the top. **Seeded defects are judged on I(N) alone; agent-written defects on I(N) plus
their confirmed witnesses W.** Readers never move a seeded outcome.

| class (precedence) | meaning |
|---|---|
| `stated-missed` | it violates the graph's own statement and nothing refuses it: a trusted-base fault |
| `stated-caught` | it violates the graph's own statement (clause, scope, contract, label), and a run-time check or the derivation gate (`gate-refused`) refuses it |
| `statable-not-stated` | it violates some atom of SVS(R), but nothing the graph states |
| `not-statable` | it satisfies every atom of SVS(R) |

No graph is given new statements for the experiment. Budgets in particular are stated by
no graph today, so a budget-class defect can be `statable-not-stated` but never
`stated-*`. That is part of what O4 measures.

**Limit: SVS overfits a finite input set.** An atom can hold of R on I(N) and fail on
other inputs. That could only overstate coverage. Taking literals only from types and the
graph bounds the problem, except for budget bounds. The report gives the share of
statable defects decided by budget atoms alone.

## Readers (D14)

- **Who.** Two Claude models on the subscription (provisionally Sonnet and Opus, at
  pinned IDs), labelled a proxy for "a human reading".
- **What they are shown.** Exactly what the developer saw: the node's signature,
  contract, types and task description, plus the body. Never the receipts or the
  reference.
- **What they return.** Defect reports with witnesses, in a JSON schema, one call per
  body.
- **Independence.** Readers are of the developers' family (Paper 3's bodies are Claude's
  too), so they give diversity, never independence, and the defect set is a lower bound.
- **The author's calibration.** The author reads about 20 bodies, sampled before the run.
  Their findings are reported as one person's reading, not a study, and also estimate how
  many confirmed reports are acceptable variation rather than defects.

## Outcomes

Each outcome is stated per domain, with its label and unit fixed here (AGENTS.md).
**Coverage** below means (`stated-missed` + `stated-caught` + `statable-not-stated`) /
observable defects. `gate-refused` is reported as its own column, and each coverage is
also given without it.

| # | outcome | definition | kind | comes out the other way when |
|---|---|---|---|---|
| O1 | **silent seeded coverage** (primary; see "Loud and silent") | coverage over the *silent* observable seeded defects, by mutant, with a Wilson 95% interval and a by-function cluster interval beside it; per subject, and per field family (below) | the registered prediction (below) | P's free-text fixture gives 0 of 12 under the same operators; `lib_drive_write`, judged with `sent` naming its writes as it names a payment's, gives 3 of 3 |
| O1b | **loud seeded coverage** | the same coverage over the *loud* defects, never pooled with O1's | registered beside O1 | shown on P: some loud defects are caught (2 of 22) and most are not |
| O1s | **sensitivity** | O1 with `unobservable` mutants counted as `not-statable` | registered beside O1 | prompt-only mutants in P's `lib_ws_extract` move it below O1 |
| O2 | **reader coverage** | coverage over the *distinct* defects readers found and the adjudicator confirmed: one per body and part, whoever reported it, with each reader's own count beside it *(the author, 22 December 2026)* | estimate, with interval | a planted report whose witness changes only the fixture's free-text output inside its bounds is classed `not-statable` |
| O3 | **the gate check** | `stated-missed` = 0 | **a check of the gate, holding by construction** (D6), labelled so | a planted trusted-base fault (a run-time `ensures` check disabled in a test build) makes it non-zero |
| O4 | **the adequacy gap** | `statable-not-stated` / statable, per subject | descriptive | a fixture graph that states its node's SVS(R) in full gives 0; removing its contract raises it |
| O5 | **differential slack** (D6's second measure) | for each proved statement, the pairs of run-produced proved bodies that differ observably on I(N), out of all pairs; a lower bound on the statement's slack | estimate | two bodies under S3's `one_line_spec`, one returning an empty summary, differ: slack > 0. Two under `DropSeen`'s exact statement cannot: slack 0 |
| O6 | **the cost** | statement lines, proof lines, attempts, gate refusals and model seconds per proved node | descriptive; no prediction | — (descriptive, labelled so) |

**Loud and silent** *(the author, 22 December 2026)*. Many defects only make a body stop:
it returns no output, and nothing it got across is other than what the reference sent
first. The vocabulary cannot say that a node succeeds, so these are mostly `not-statable`,
and they are also the defects nobody would miss. They are measured alike and **analysed
apart**: the defects are split into loud and silent before either is classed, and each has
its own coverage. O1 is asked of the silent ones; the two together are reported beside.
The split was made after P was seen, and before any body of B or F was compared; the
registration says so.

**By function as well as overall** *(the author, 22 December 2026)*. The corpus is about
222 mutants, not the 300–500 first assumed, and two functions hold 126 of them. Every
seeded coverage is given per function, with the mean over functions beside the share over
mutants, so no function sets the figure unseen.

**Field families, for O1's breakdown.** Every output field and crossing value is
classed:
- *structured from input*: a writer's recipient or amount, a date passed through;
- *derived from content*: a value read from a model reply or a fetched document;
- *free text*.

A mutant's family is that of the first part of obs in which it differs. This breakdown is
the claim's actual edge, with the same mutants on both sides, which the earlier draft's
writer-versus-reader contrast did not have: it compared forwarding code against parsing
code.

**Bayesian throughout** *(the author, 22 December 2026)*. This replaces the threshold
described next, and every Wilson or cluster interval named in this document. The prediction
is an initial prior on the contrast between values passed through and free text; the run
updates it, and nothing passes or fails. The model and priors are `poc/belief.py`'s, argued
in `registration-draft.md`.

**Coverage's registered threshold (D6 (iv)), superseded.** The seeded corpus is a fixed census of
mutants, not a sample, so a significance test over mutants would claim a population it
does not have.
- **The registered prediction is a threshold:** B's O1, with `gate-refused` excluded,
  lies at or above c, and its by-function cluster interval's lower bound is reported
  beside it.
- **The value of c, argued.** It is proposed at 0.5: below half, most observable defects
  are ones a reader learns about and the graph cannot state, and the claim is of small
  practical reach. It is fixed at 8.1, after P's mutant counts are known and before any B
  or F computation.
- **Both directions are useful.** At or above c, the vocabulary states most of what can go
  wrong in a body. Below c, the field-family breakdown says where it does not.
- **O1s is registered beside it**, so that dropping prompt-only mutants cannot carry the
  result.

F's O1 and O2 are estimates with intervals, and carry no prediction.

## The differential measure, filled in (D14's open parameters)

- **What it observes:** obs, as defined above (outputs, scope-constrained values, call
  counts), never prompt text or task labels.
- **On which inputs:** I(N).
- **Who writes the bodies:** developer-agent trials on the same statement (strand 7.1),
  started independently, with two models and five trials each. Only run-produced bodies
  are paired. A body proved in session during the build is never paired (D5).
- **Which statements (nine):**
  - the three spiked ones: `DropSeen`, `SummariseItem`'s summary, and `GenerateResponse`'s
    tool loop;
  - B's four writers (D11);
  - `Extract`'s call bound and output shape (D11);
  - the 1.8 probe's node with real logic, named here: **`ComposeDigest`**. It is a join,
    it calls a model, and its contract bounds `date` and `overview`.
- **How `ComposeDigest`'s date is stated.** Its graph states no equality today. The
  probe's statement is hand-written in Lean, including `date` passed through from its
  second input (D13: the probe does not wait for the atom). The relational form
  `out.date == in1.date` enters its generated statement at 5.2, once 3.4 exists.

## Trial and quota estimate

Each estimate below says how it was made. It is checked against progress output early in
the run (AGENTS.md, "Long-running work").

| part | trials | basis | time |
|---|---|---|---|
| seeded mutants, B + F | about 300–500 mutants; no model | about 1,400 lines (B ≈ 450, F ≈ 950); mutants per line **assumed** at 1 per 3–5, measured on P first (8.0a) | builds about 5 s each; observation about 300–400 confined runs per mutant at tens of ms each. Total **about 2–4 h CPU** |
| developer bodies + proofs | 9 statements × 2 models × 5 = 90 trials, ≤ 5 attempts each | S3's pilot: 7–10 min per accepted proof trial | about 15–25 h model time |
| readers on B | about 90 first attempts × 2 readers ≈ 180 calls | Paper 3: median 16 s per body call; a review reads more, so 30–60 s assumed | about 2–3 h |
| readers on F | 210 P0 bodies × 2 readers = 420 calls | as above | about 4–7 h |
| the author's calibration | about 20 bodies | — | the author's time |

In all, about 20–35 hours of model time on the subscription, spread over days under the
usage ceiling. No paid API.

## The experiment's own harness and run guards (tasks 8.0a–8.0g)

- **8.0a The seeder:** `cargo-mutants` pinned, with its custom wasm build step, copies
  under `var/`, and the attribution rule. Each mutant is built and classified once, and
  its records are committed. Mutants per line are measured on P.
- **8.0b The observation runner:** obs under scripted hosts answered by call position, on
  the confined tier, with fuel and a deadline (B3.1). It includes the banking input
  generator.
- **8.0c The vocabulary enumerator and classifier:** C(N), SVS(R), the partition with its
  precedence, and the field families. A hand-made atom outside the vocabulary is refused.
- **8.0d The reader harness:** the prompt, the witness schema, and resuming after the
  usage ceiling. Piloted with stand-ins.
- **8.0e The adjudicator:** confirms the named part of obs mechanically, with no hand
  labels.
- **8.0f The differential runner:** pairs of run-produced proved bodies, run through obs.
- **8.0g Run guards:**
  - refuse to run unless the registration is committed and unedited;
  - check the tree equals `HEAD` before every trial;
  - no edit to `poc/`, `scripts/` or `caps.wit` during a run;
  - a harness fault stops the run and is never charged to a model.

## What the design needs, and what it defers (D1)

| strand | kept | deferred | why |
|---|---|---|---|
| 1 Instrumentation | all, **built regardless** | — | obs is the effect log's projection; the scripted host is replay; 1.5 is AGENTS.md's path coverage |
| 2 Budgets | B1.1, B2.1, B3.1, B3.2, B3.3, 2.9 | B1.2, B2.2, B2.3 | budget atoms need the grammar (B1.1) and the refusal classes (B2.1, B3.2); fuel and a deadline (B3.1) keep the seeder alive through looping mutants, and change the engine, so the band is re-measured (B3.3). No graph states a budget, so meters, shared meters and composition checks have no user |
| 3 Composition | 3.4's evaluator and parser, C2.1, 3.9 | C1.1–C1.3, 3.5, 3.4's implication-check half | the experiment classifies bodies, never edges. The atom is in C(N), the writers' statements and `ComposeDigest`'s. C2.1 holds the figure pins, which a change to `poc/contracts.py` can move. **3.4's Verify is amended** (below) |
| 4 Provenance | all, **built regardless** | — | provenance atoms are in C(N) |
| 5 Proofs | P1.2, P2.1, P2.2, 5.1, 5.2, 5.3, 5.4, 5.9 | P2.3 | O5 and O6 need proved, generated statements, and 5.3 keeps them honest. Receipts (5.1) are adopted regardless (D3), and O6's statement lines are read from them. No outcome uses P2.3 |
| 6 Reflection | 6.3, the Blood entry, done regardless | 6.1, 6.2, 6.4 | no outcome uses it |
| 7 Pipeline | 7.1, and 7.3 for it | 7.2 | B's agent-written bodies and every O5 body come from 7.1; no outcome exercises escalation |

**What deferring means for the spec deltas:**
- **Contract composition.** The atom's requirement is split. The evaluator and parser
  half stays; the half that carries a guarantee across a node moves with C1.x.
- **Proved cores.** P2.3's requirement ("a proved call bound narrows the declared
  budget") moves at 8.2, with the rest of a deferred strand's delta.
- **The pipeline.** The design's "Against Paper 1" row for graph-diff review, and the
  proposal's strand 7, become conditional on 7.2.

Done on the author's approval (19 December 2026): the split and the 3.4 amendment are in
the change; the moves are made at 8.2.

## Decisions for the author

*All four decided on 19 December 2026 as recommended (design D18).*

1. **F-scope:** add customer-support's five subjects to D14's feed-triage graph.
2. **F-models:** readers read F's P0 bodies, and O5 pairs bodies on F's proved nodes; or
   F stays model-free.
3. **The registered prediction:** a coverage threshold c on B's seeded corpus, proposed at
   0.5 and fixed at 8.1, with the field-family breakdown; or a contrast.
4. **The strands kept and deferred**, as in the table above.
