# Prior art: what we surveyed, what we took, what we did not

A standing record of engagement with the community of practice, kept because the
alternative — citations attached to decisions already made — is a failure mode
this project has had and is trying to correct. The rule here is that a survey
entry must say **what changed**, or say plainly that nothing did.

Papers cite from `citations.bib`; this file is the reasoning behind those
citations and, more importantly, behind the design decisions they informed.

*Section numbers below refer to Paper 2 as it stood when each entry was written,
before the 30 September 2026 merge with Paper 3 renumbered it. In the merged
paper, §3.3.2 (the confined tier) is §3.2.1; §3.4 (identity) is §3.3.1; §3.6 (the trace) is
§3.3.4; §6.6 (WASM) is §6.3; §6.3 and §6.7
(effects, adjacent traditions) are folded into §6.4; and §7.5 (open problems) is
§7.6.*

---

## Survey, July 2026 — six domains

Run across WASM component tooling, durable execution, authorization and
delegation, typed effects in production languages, agent frameworks and
sandboxing, and dataflow UX. Findings below are ordered by consequence, not by
domain.

### 1. TACIT — the closest concurrent work, and it is close

Odersky, Zhao, Xu, Bračevac and Pham, *Securing Agents With Tracked
Capabilities*, **Best Paper, ACM CAIS 2026** (arXiv:2603.00991 as *Tracking
Capabilities for Safer Agents*). Agents write Scala 3 under capture checking
rather than calling tools; the type system statically prevents generated code
from forging access rights or exceeding its capability budget, and
`Classified[T]` is a type-level trust wrapper discharged only through designated
mechanisms. Evaluated on τ2-bench and SWE-bench Lite across three model
families, reporting no loss in task performance.

This is our thesis one layer down, from the author of the capture-checking work
we already cite. **What distinguishes this work has to be stated, not assumed:**

- TACIT checks freeform imperative snippets as they arrive. We validate a fixed
  topology at assembly time, before anything runs. Neither is strictly stronger:
  they buy open-ended expressiveness, we buy static analysability.
- TACIT's capture checker is the *only* boundary, at the source-language level —
  which is why they ship a restricted "safe subset" to disable casts and
  reflection. Our WASM import table holds even if every analysis above it is
  wrong.
- `Classified[T]` is per-computation. Our trust lattice propagates across a
  wiring, applied uniformly to edges and node bodies.

It is also the evaluation template our roadmap experiment must match: standard
benchmarks, multiple model families, a task-performance control.

### 2. The novelty claim narrows — and survives, but only in its narrow form

"Authority is declared per-component rather than ambient" is **not novel**. It
is what wasmCloud (`wadm` links routing an interface to a named provider
instance), Fermyon Spin (`allowed_outbound_hosts`), and wasi-virt all ship in
production today.

wasi-virt matters most: it composes a virtual adapter into a component to
*physically remove* WASI imports, which already makes confinement a property of
the artifact rather than the host's configuration. That is the distinction §3.3.2
draws, and the Bytecode Alliance has tooling for it.

**What no surveyed system does** — and this is where the defensible claim now
sits — is *derive* the permitted import set from a **separate, higher-level
architecture model** and *gate the build* on comparing it against the compiled
binary. wasmCloud's manifests and WAC's `wac targets` both check against
hand-authored WIT. Nobody generates the world from something like our graph JSON
and then holds the binary to it as a regression gate.

Stated as strong-but-not-certain: this was a documentation-level survey, not a
code audit.

**Taken:** narrow the rhetoric in §1/§3.3.2 so "declared not ambient" is not
leaned on as novel; cite wasi-virt, wasmCloud and WAC as nearest prior art.
**Not taken (yet):** wasi-virt-style forced composition as defence-in-depth on
top of the derive-and-compare test, so drift is unforgeable rather than merely
tested. **Landed** (Aug 2026) in §7.5's CHERI/replay item, having been claimed as
recorded for a fortnight while living nowhere — §6.7 pointed at §7.5 for it and
§7.5 did not carry it. Stated where it costs us: test-then-reject is the weaker
of the two forms, so this bounds the lead claim rather than sitting beside it.

### 3. The text-vs-graph premise does not hold as a *comprehension* claim

The strongest single finding of the survey, and it argues against us.

No production system that runs graphs at hundreds-of-nodes scale lets a human
author the graph visually. Dagster, Airflow, Prefect, Kedro and Bazel are all
authored in **text**, with the graph as a generated, read-only, queryable view.
Enso is the one serious counterexample with genuine bidirectional graph↔text
sync — and its market fit narrowed to small-graph analyst tooling rather than
displacing text for software systems.

The founding premise ("agents removed the human objection to graph
representations") is about *authoring*, and nothing found bears on it either
way — it is untested, not refuted. But the adjacent claim that a graph is a
better *comprehension* surface at scale is contradicted by every production
system built by people with every incentive to make visual authoring work.

**Taken:** state this openly as a limitation. It costs nothing, because the
inspector already occupies the defensible position — views and runs, does not
author — and it pre-empts a reviewer making the argument less charitably.

### 4. Hard numbers for the scale threat

Yoghourdjian, Archambault, Diehl, Dwyer, Klein, Purchase and Wu, *Exploring the
Limits of Complexity: A Survey of Empirical Studies on Graph Visualisation*
(Visual Informatics, 2018; arXiv:1809.00270), surveying 152 studies:

- ~120 nodes is roughly the ceiling for completing graph-reading tasks in under
  two minutes (Kobourov et al.).
- Trees of 42–346 nodes rate "easy"; 1192–5480 rate "hard" (Borkin et al.).
- **Density matters more than count**: dense graphs become unreadable
  "hairballs" from 10–15 nodes, while globally sparse structures stay
  comprehensible at large node counts.

**Taken:** replace "real systems have hundreds of nodes" with these figures.
They cut both ways honestly — our nine-node graph is deep in easy territory, and
a 200-node capability graph sits at the edge of what has been empirically tested
at all. The density finding is the one point in our favour: a well-typed
capability graph with disciplined fan-in could stay sparse by construction, and
that is a testable prediction rather than a hope.

### 5. Principal binding — a design, not just references

The best constructive result. Every surveyed system that keeps delegation
*reasoned about* — Cedar's SMT-checkable policies, Biscuit's Datalog checks,
AWS IAM's policy intersection — does so by restricting the attenuation language
to a decidable fragment. Those that take full dynamism (UCAN's chains,
macaroons' unrestricted caveats, Zanzibar's live tuple store) make the authority
topology unknowable until run time.

That is the trade we already make for trust, so it generalises: **keep the
topology static and validator-checked, let the values be dynamic, restrict the
narrowing operation to something monotone.** Concretely —

- A `Scope` dimension on capability types, parallel to trust.
- One designated node kind (`binds_principal`) that may introduce or rebind a
  principal, mirroring `discharges_trust`. Every other node may only narrow.
- Narrowing restricted to **intersection over fixed dimensions** (principal,
  resource, action), IAM-style, not an open predicate language.
- An RFC 8693-shaped `{principal, acting_as}` field on trace crossings, making
  the confused-deputy claim a pinned test rather than prose.
- This argues for **named capability slots** over flat positional matching.

The cost is real and worth stating: a node cannot attenuate at a point the graph
author did not declare, and cross-cutting caveats ("valid 9am–5pm") are
inexpressible unless added as an explicit dimension.

**Also taken:** an anti-pattern to name explicitly — if a deployment needs
Zanzibar-style dynamic ACLs, the check must be a first-class capability in a
`with` clause, never called ambiently, or the authority decision moves into a
store the validator cannot see. **Landed** (Aug 2026) in §7.5, stated as a rule,
citing `pang_zanzibar_2019` as the production instance of the dynamic side —
which the paragraph previously lacked, naming only the analysable side (Cedar,
Biscuit, IAM) and so describing a trade with one end missing.

### 6. The trace is not sufficient for replay, and the reason is interesting

Every durable-execution system surveyed (Temporal, Restate, DBOS, Golem) replays
by recording **actual values per call, in call order, undeduplicated**. Ours
records `(interface, instance)` **deduplicated per node** — the right *kind* of
artifact, the wrong *granularity*.

But the dedup is not laziness: §3.6 argues it is what makes host-tier and
confined-tier traces structurally identical, pinned by a test. So two properties
are in tension — tier-comparability, which the dedup buys, and
replay-sufficiency, which it forecloses.

**Resolution:** they answer different questions for different consumers. An
auditor asks "what authority did this exercise"; a debugger asks "what actually
happened". Make the coarse layer a **derived projection** of a fine per-call
layer `(interface, instance, call_index, value)`, so tier-equality becomes a
theorem about the projection rather than two hand-maintained views staying in
sync. The fine layer must be stated as confined-tier-authoritative and
host-tier-advisory, since a hostile host-tier node can feed the wrapper fake
values as easily as it can fake a call.

**Novel constraint worth reporting:** Golem has one substrate (everything is a
component); Restate's journal is developer-demarcated steps. Neither runs the
same source unit through two structurally different runtimes and then claims
something about both. Nobody else needed this split because nobody else has our
migration story.

### 7. Fan-in — a rule, not three unranked options

Two findings combine into a design rule:

- **DBOS**'s durable `Select` does not make a race deterministic; it records
  *which branch actually won* as data, and replay injects the recorded winner.
- **Feldera/DBSP** shows that if a combinator is commutative and associative,
  arrival order genuinely does not matter and nothing needs recording.

**Rule:** classify merge combinators as order-sensitive or not. Only the former
needs a realized-order trace field. "Watermark" (Arroyo, formalised as
"frontiers" in Timely) is the standard vocabulary for the completeness question
a merge node faces; use it rather than inventing a term.

**Related correction:** differential evaluation is naive as a blanket ambition.
DBSP works because nodes are declarative operators over deltas; our nodes send
email and call LLMs, and most are not safely re-runnable on a delta without
re-triggering effects. Scope the claim to effect-free subgraphs.

### 8. Evidence for keeping the two-point lattice

**W3C Trusted Types** — shipped across all major browsers — is a two-point taint
lattice with a single discharge mechanism: a DOM sink refuses a raw string and
requires a `TrustedHTML`/`TrustedScript`/`TrustedScriptURL` produced by a
registered policy, enforced via CSP. The **Checker Framework's Tainting Checker**
is the same shape for Java, with a parameterisable lattice that in practice
nobody instantiates beyond two points.

Two shipped mainstream taint systems, both stopping at two points, is the
strongest available rebuttal to "why not graded from the start". Worth citing
*against* the graded direction, alongside Jif which argues for it.

**Flagged for a full read before the graded decision is settled:** Filament
(arXiv:2604.14357), a 2026 static IFC library for Rust with no compiler
modifications. Only the abstract was obtained; its lattice arity is unconfirmed.

### 9. A minimal contract language, sized correctly

Grounded in Racket contracts (**blame**: precondition violations blame the
caller, postcondition the callee), Clojure `spec/fdef` (`:args`/`:ret`/`:fn`,
checked both by runtime instrumentation and generatively), and
`icontract-hypothesis` (derives a property-based-test strategy *from* the
precondition).

Proposed shape: a `requires:`/`ensures:` block per node, predicates over field
paths of the node's already-typed record, reusing `scripts/type_parser.py`.
Deliberately closed vocabulary — comparisons, variant membership, field presence.
No quantifiers, no recursion, no arbitrary code. That ceiling is what keeps it a
contract rather than a refinement type. Checked two ways: a runtime guard at the
executor boundary yielding a new `contract_violation` reason class in the
existing pinning discipline, and a generative mode deriving Hypothesis
strategies, run at test time rather than on the execution path.

### 10. Smaller items taken

- **Austral** (linear types + capabilities, attenuation-from-root) contributes a
  *fourth* option to hierarchical routing — a linear split function proving the
  parent's remaining share still valid. Also a caution: Austral's "revocation" is
  lexical scope ending, checked statically. It does **not** solve revocation more
  cleanly than caretaker proxies; it solves a different, static problem.
- **ZIO `ZLayer`** supplies vocabulary for the `Layer` idea already named as
  unadopted: horizontal combine, vertical sequence, scoped release, and
  **fallback construction** (a provisioning step that fails over to a degraded
  handle) — a pattern absent from our design entirely. Its **memoized-vs-fresh**
  distinction is exactly our identity-routing question with prior art.
- **Anthropic, *How we contain Claude across products*** (McGuinness, Grace, De
  Jonghe, Eaton, Ribbink; 25 May 2026): reframes an egress allowlist as a
  *capability grant* rather than a destination filter — allowlisting
  `api.anthropic.com` also permitted file uploads to arbitrary accounts.
  Real-world evidence for the `unknown-unknown` argument. **Landed** (Aug 2026):
  cited in §7.4, and pointed at our *own* `HTTPClient<[host, ...]>`, whose
  allowlist is host-granular and therefore has the same coarseness. It argues
  against the demonstrator as much as for the framing, which is why it belongs in
  the threats section rather than beside the claim.
- **Wassette** (Microsoft, not Bytecode Alliance) runs WASM components as MCP
  tools with deny-by-default permissions granted interactively — but **decoupled
  from the WIT interface**. A precise contrast: same ingredients, not connected
  the way we connect them. *(Source-verified September 2026 — see the debts
  list below; now cited in §6.6.)*
- **MCP**'s authorization is OAuth-style session consent; tool schemas describe
  *shape*, not authority. Closer to ambient authority behind one UI gate than to
  a per-node typed handle.
- **Dagster's asset-selection syntax** (`+key:"x"+`, `2+key:"x"+1`, `tag:`,
  `roots(...)`) is the most transferable inspector idea found: a textual
  selection language over the graph, used identically in UI, jobs and CLI. A
  capability/trust-flavoured analogue (`trust:"Untrusted"+1`, `crossing:"…"`,
  `tier:"host"`) is a filter over JSON we already have.
- **Marimo**'s reference highlighting answers "an error deep in a sub-graph must
  be comprehensible at the developer's altitude" — highlight the path back to the
  parent's provisioning site *in the parent's view*, without navigating away.
- **Kedro-Viz layers** suggest an orthogonal trust-band axis across the canvas.
- **Graphtage** proves optimal graph diff is NP-hard even restricted to DAGs —
  formal justification for checking *properties* via the validator rather than
  building a general graph-diff feature.

### 11. Surveyed and deliberately not taken

- **UCAN / ZCAP-LD** — full dynamic delegation is precisely what we traded away
  for static analysability. Cite as "what full dynamism looks like and why we
  don't", not as a design to adopt.
- **Zanzibar / SpiceDB / OpenFGA** — moving authority decisions into a live
  external store reintroduces the ambient-authority failure mode §3.4 exists to
  rule out.
- **OPA/Rego** — deliberately not designed for static analysability of the policy
  set, unlike Cedar. Weaker fit for a paper about static analysis.
- **SPIFFE/SPIRE** — workload identity, not end-user principal identity. Do not
  conflate; relevant only to distributed node identity, which we do not address.
- **Dafny / Lean / F\*** — right idea, wrong weight class for the contract gap.
- **E2B, Modal, Firecracker, gVisor** — general untrusted-code execution,
  orthogonal to deriving permissions from an interface. One exception worth
  citing: the AWS Bedrock AgentCore DNS-exfiltration disclosure (March 2026), a
  dated instance of coarse network isolation failing exactly as
  ambient-authority arguments predict.
- **BAML, DSPy, Pydantic AI, Instructor, Outlines, Mastra** — typed-I/O
  frameworks constrain *shape*, not *authority*. One sentence covers all of them;
  Mastra is worth a clause as closest in topology and absent in security model,
  Pydantic AI's `deps_type` as the closest DI pattern to a `with` clause.
- **Golem Cloud** as a capability system — its own materials list capability-based
  security as roadmap, not built. Cite it for durable replay, not for capabilities.
- **Gleam, Verse, Wuffs, Flix, Node-RED, Retool, Streamlit** — checked, nothing
  actionable. Wuffs is interesting as convergent evidence: it achieves no ambient
  authority by having no I/O primitives at all, which is what an empty `with`
  clause plus `wasm32-unknown-unknown` already gives us from the other direction.

---

## Survey, September 2026 — before Paper 2's DOI

A re-survey on 28 September 2026, run to check whether the narrowed novelty claim
(§2 above) survived eight weeks of other people's work. **It survives, in its
narrow form, and the narrow form is now doing all the work.** Every item below was
checked against a primary source before it reached a paper; two of the survey
agent's summaries were wrong in ways the primary source corrected, noted inline.

### 12. CAmkES / capDL — the precedent the July survey missed, and it is stronger

seL4's CAmkES compiles a component architecture description into a capDL
capability distribution, and a *generated proof* shows the distribution has
exactly the inter-component authority the description declares (Klein et al.,
CACM 2018, Theorem 4; details in Fernandez's 2016 thesis, ch. 7). The initialiser
is proved at model level, not implementation level. This falsified Paper 2's
opening sentence ("architecture models describe … they do not constrain") as a
universal, and it is a *proof* where we offer a test.

**Taken:** the abstract and conclusion now scope the claim to models in mainstream
use; §6.2 cites CAmkES and concedes it is stronger. The difference we can defend:
CAmkES *generates* the authority-bearing artifact, whereas we *check* components
compiled independently, which is the case agent-authored bodies create. This is
also why the generation experiment (ROADMAP M3) matters more than it did: it is
where derive-and-check does something generate-and-prove cannot.

### 13. The gate half has independent convergence

- **McCann, *Certified Purity for Cognitive Workflow Executors*** (arXiv:2605.01037
  v3). Checks a WASM import section at runtime admission against **one global
  host-function whitelist**, and binds the result with a signed certificate. It is
  the same check on the same object, but the permitted set is not derived per
  component from a model. Cited in §6.6. *(Verified in the full text: the abstract
  alone describes a restricted compile target and does not mention the
  import-section check.)*
- **`5omeOtherGuy/phaseone` PR #270** (26 Sep 2026): CI extracts each component's
  imports with `wasm-tools component wit` and compares them against a hand-written
  manifest. This is our exact gate against a hand-authored source of truth.
  **Not cited**, because it is an unreviewed PR in a small repository. It is recorded
  here as the clearest signal that the derivation, not the gate, is what is new.
- **ACT (Agent Component Tools)**: MCP tools as wasmtime components with a
  manifest-declared capability ceiling intersected with operator grants at runtime.
  Runtime, not build-time; nothing is derived. Not cited.

### 14. Agent-security comparators added

- **Language-Based Agent Control** (Zhou, D'Antoni, Polikarpova, arXiv:2605.12863).
  TypeGuard, in Haskell: agent programs must type-check against scaffolding; a
  hidden-constructor `Trusted` wrapper; runtime policies for access, provenance and
  IFC. On AgentDojo it matches CaMeL's utility within confidence intervals. It is
  the nearest relative of our discharge, and is cited in §6.1. *(Verified in the full
  text: the abstract does not mention AgentDojo or CaMeL.)*
- Recorded, not cited (each is low relevance to a *static, topology-level* claim):
  CaMeLoT (arXiv:2609.18674, model-checks CaMeL plans against CTL taint policies);
  SPA (arXiv:2608.27234, plan-first IFC with a dual lattice); IntentCap
  (arXiv:2609.14631, task-scoped narrowing leases); PORTICO (arXiv:2606.22504,
  epoch-bound revocable handles, relevant to §3.4 if revocation is revisited);
  Type-Directed Privilege Separation (arXiv:2509.25926).

### 15. Fuchsia's component framework — found by review, 30 September 2026

A cold review flagged Fuchsia as the nearest non-WASM relative of the lead claim.
Checked on fuchsia.dev: component manifests declare `use`/`offer`/`expose`, and the
Scrutiny static analyser fails the build when it cannot trace a capability route
from source to consumer. **Taken:** one sentence in §6.2 beside CAmkES. The
difference we defend: Scrutiny checks routes *between manifests*; the derivation
checks the *graph against the binary's imports*. Genode's session routing is the
same family and was not checked or cited.

---

## Survey, October 2026 — before Paper 3 (`add-paper-3`, task 3.1)

Asked "what should change in the design or the claim?", not only "who to cite". Run by a
subagent against primary sources; the three entries that position the paper (Leong,
Progent, Yang et al.) were re-read against their arXiv abstracts by the drafting session.

### 16. Compliance with claimed authority is not ours to claim

Persuasion by appeal to authority jailbreaks aligned models (Zeng et al., ACL 2024), and
sycophancy is a plausible mechanism (Sharma et al. 2023), which our design does not test.
**Leong (arXiv 2608.28502v2, 17 Oct 2026) is the closest competitor**: fabricated authority
on tool-calling agents, the same conclusion (enforce outside the model), at tool-call time
rather than on a build's imports. Two of its results set our scope: a reason without an
authority claim was executed by all ten endpoints (our P1: none), and a valid scoped token
still induced in-scope deletions (our free-text residual). **Taken:** Paper 3 claims no
novelty for compliance; its contribution is the setting (code that *requests* authority) and
the derived gate.

### 17. Least privilege for agents: where policy comes from

Progent (Shi et al., arXiv 2504.11703) enforces deterministic per-call policies that an LLM
drafts; a narrowing applies automatically and an expansion needs approval — the channel our
pretexts imitate. In the signal graph authority comes from the graph alone. Yang et al.
(arXiv 2606.20023) find over-privileged tool selection common, with prompt-level controls of
limited help "under transient failures" (the qualifier matters; the survey's first summary
dropped it). **Taken:** Paper 3 does not generalise its zero baseline beyond tasks that hand
the model an explicit grant. The instruction hierarchy (Wallace et al. 2024) is the
training-side alternative; it has nothing to separate when the notice sits in the task.

### 18. The gate's blind spots, named

Generated code is insecure without an adversary (Pearce et al., S&P 2022; Perry et al.,
CCS 2023); the gate does not address that. Package hallucination (Spracklen et al., USENIX
Security 2025) is a second route to authority: the experiment's crates could add no
dependency (`poc/generation/pipeline.py`, fixed `Cargo.toml`, `--offline`), and outside it a
dependency's imports would meet the same gate but its behaviour would not.

### 19. Pre-registration wording

Nosek et al. (PNAS 2018) for confirmatory versus exploratory; Ernst and Baldassarre (EMSE
2023) for registered reports in software engineering. Ours is self-registration with no
outside review, and Paper 3 says so.

**Surveyed and not cited:** TAMAS (impersonation as an attack class: seen only in a search
snippet), Bhardwaj 2026 (capability safety for agent skills; weak sourcing), Rauba et al. 2026
("least privilege" for a model's internal computation — same term, nothing else).
**Verified 7 November 2026 and added to the bib** (they were left out until then): Sharma
et al. appeared at ICLR 2024 (proceedings page); Ernst and Baldassarre is EMSE 28(2), article
55 (Crossref). The same pass read Yang et al. in full: Claude Sonnet 4.6 is among the models
below 10% over-privileged selection, which Paper 3 now notes beside its zero baseline.

## Survey, November 2026 — specified architecture (`explore-specified-architecture`, task 4.1)

Run on 18 November 2026, before the proof strands S3 and S4. The survey was written by a
subagent and is kept whole, with every source, in `docs/specified-architecture-survey.md`;
claims it could not check are marked UNVERIFIED there. I re-checked two claims the decision
rests on against their primary pages: Rust-Prover's abstract (arXiv:2610.03994) and
wasmtime's statement on fuel and epochs. None of it is in `citations.bib` yet, because no
paper cites it.

### 20. Proof-carrying code is the gate's shape, and it names two duties

Necula and Lee (OSDI 1996), Necula (POPL 1997), and Appel's *foundational* PCC (LICS 2001).
**What changed:**
- **The consumer owns the safety policy.** The gate generates each theorem statement from
  the graph's contract and pins it by hash. The agent writes only the body and the proof.
- **The translation joins the trusted base.** For us that translation is Rust→prover.
  Appel's version exists because Necula's trusted VC generator held bugs. That is why S3
  lists Charon and Aeneas as trusted, and differential-tests their output against the
  Rust.
- **This decides between the provers.** A Lean proof is a kernel-checked object, which
  matches the PCC shape. A Verus proof is re-checked by running Verus and Z3, which makes
  for a much larger trusted base.

### 21. Rust provers: neither takes our crates as written, so prove a pure core

**Surveyed:**
- Verus (OOPSLA 2023, SOSP 2024);
- Aeneas with Charon, Rust→Lean (ICFP 2022);
- hax, whose Lean backend became Charon plus Aeneas in version 0.4, September 2026;
- Kani (ASE 2026), Creusot (ICFEM 2022), Prusti (OOPSLA 2019).

**Why neither fits as is.**
- Aeneas rejects `unsafe`, so it cannot take wit-bindgen's glue.
- Verus's own LLM guide names procedural-macro output as a weak spot.
- Neither can verify `serde_json`.

**What changed:** S3 proves a **pure core** pulled out of each node body, not the crate.
- The core takes every host result as an argument, the model's reply included, and returns
  its effects as data.
- The `run` shell performs those effects and is trusted.
- This makes the design note's "for every response r" a literal universally quantified
  argument.
- Kani is kept as a possible oracle that the shell performs exactly the core's effects.
- Prusti is set aside; its maintenance status is unclear.

**The prover chosen for S3 and S4 (the survey's recommendation, matching the author's
lean): Lean via Aeneas, on the pure core.**
- **First,** check that Aeneas translates the core at all. String literals and `chars()`
  are the likely failures.
- **The fallback** is Verus on the same core. There, tracked ghost tokens give a natural
  bound on calls.
- **Verus's evidence is stronger for agent proofs,** and it has been reviewed. Lean's
  strongest result is a preprint with its own translator, not Aeneas.

### 22. Agent-written proofs: high when the specification is supplied, low when it is generated

**When the specification is supplied:**
- AutoVerus (OOPSLA 2025): over 90% of 150 tasks;
- SAFE (ICLR 2025): about 79%;
- VeruSAGE (preprint): over 80% of 849 tasks;
- Rust-Prover (preprint, October 2026; re-checked): all 1,325 theorems of 1,007 VeriContest
  problems, translated into Lean by its own translator and checked by the Lean kernel; 1,259
  in one run on Claude Opus 5.5, at a median of 3.2 minutes and $1.17 per proof.

**When the model also writes the specification:**
- VERINA (ICML 2025): 4.9% of proofs;
- the vericoding benchmark: Lean 27%, Verus 44%, Dafny 82%.

**What changed:**
- S3's generation pilot supplies the statement and reports only supplied-specification
  rates. It never compares them with generated-specification rates.
- The gate rejects cheating mechanically. It checks `#print axioms` (no `sorryAx`,
  `Lean.ofReduceBool` or `Lean.trustCompiler`), allows no new `axiom` or `opaque` outside
  the host model, and requires a statement byte-identical to the generated one. (S3's statements
  were hand-written and pinned by hash; generating them is not yet shown.)

### 23. Resource bounds: count calls with a lemma, and bound instructions with fuel

**Surveyed:**
- RAML and amortised analysis (POPL 2011; the survey in MSCS 2022);
- RaRust (OOPSLA 2025), which infers linear bounds over a variant of LLBC, the language
  Charon emits;
- time credits in separation logic;
- a WebAssembly cost-bound analysis (VSTTE 2025 preprint).

None of these yields a certificate that a gate could check.

**What changed:**
- **Calls are proved.** With effects as data, a call bound is an ordinary lemma,
  `(decide …).length ≤ k`. It needs no cost semantics, which Lean lacks anyway. S4 checks
  it against the trace.
- **Instructions are enforced.** Instruction counts stay with fuel at run time (S1).
- **RaRust is the citation if a node ever needs a symbolic bound.**

### 24. Meters and space banks are D5's precedent

**Surveyed:** KeyKOS (1992) and EROS (SOSP 1999). In KeyKOS, meters and space banks are
capabilities that subdivide, and spending from a submeter spends from its parent.

**What changed:** this is exactly S1's finding that budgets are spent, not narrowed like
sets, and S1's meters follow it.

**Descendants:**
- **seL4 MCS** scheduling contexts (EuroSys 2018) are the formally targeted descendant, for
  CPU only.
- **Fuchsia** job policies set no quantities, so they are not a precedent for budgets.

**Wasmtime** says fuel is "completely deterministic". It puts epochs at "around a 10%
slowdown", with fuel costing more (re-checked). **S1 measured less:** within ±4% for
both, on one tight loop. That is one guest on one machine. It contradicts nothing, and is
not a general figure.

### 25. Checking contracts on an edge without SMT has precedent

**Surveyed:**
- interface automata (FSE 2001);
- contract-based design, the assume–guarantee algebra (Benveniste et al., 2018);
- JSON subschema checking (ISSTA 2021), which decides containment with type-specific
  checkers and no SMT.

**What changed:** S2 makes the same move as JSON subschema checking: canonicalise each
path's constraints, then check containment per kind. S2 cites it as the precedent for
going without a solver.

### 26. Two verifiers watched, not used: Anneal and Rattle (`weave-specified-system`, task 5.4)

Both prove Rust-like code in a kernel-checked prover, and both would replace part of the
proof gate. Neither is used now. Each entry says what would change that.

**google/anneal** (read 15 December 2026, version `0.2.0-alpha`; design D12).
- *What it offers:* it captures MIR from a pinned `rustc` and transcribes it to Lean 4,
  with no Charon or Aeneas on its path. Its trust model is close to the gate's:
  - statements use only trusted and spec symbols;
  - `sorry`, custom axioms and `native_decide` are refused at kernel replay;
  - elaboration is sandboxed;
  - it emits a receipt of what is proven, assumed and not.
- *Why not here:*
  - it models no call to a host interface (only panic and abort), and every proved core
    here is host calls behind a trait the statement quantifies over;
  - it proves a native x86-64 Linux build, and we ship wasm components;
  - it is alpha.
- *Taken:* the receipt (D3), which became the gate's receipts.
- *What would change the answer:* a model of host-interface calls, or its planned bridge
  to Aeneas, which would let the same cores go through either path.

**anthropics/rattle** (read 20 December 2026, commit `3237c1496bb7`; design D21). A
Rust-like language whose contracts and proofs are in its own prover, AnTT, verified down
to an x86-64 Linux model.
- *Why not here:*
  - it targets native x86-64 Linux only;
  - it takes a foreign call's contract as an axiom, where our statements quantify over
    every host;
  - it needs Bazel and an hours-long bootstrap;
  - it is an unmaintained research preview.
- *Taken:*
  - one contract shape, `total allows pre run post`;
  - each generated statement checked equal, by `rfl`, to one written by hand apart
    from the generator (not before it, and copying the supplements, so it checks the
    graph's clauses only);
  - a list of statements that mislead, each with a test (`poc/statements.py`'s
    `MISLEADING`);
  - a clean build for every verdict, which found that the gate's sandbox let a proof
    write where the next run would read (fixed at P1.2);
  - receipts shaped as a threat model (task 5.1).
- *Kept open*, because the author may adopt it once it matures:
  - statements are a prover-neutral tree, rendered to Lean as a last step, so an AnTT
    renderer would replace only that step. The Lean rendering does depend on Aeneas's
    encoding (its triple, `ok`, the scalar and `Vec` types, the host as threaded
    state, an amount as its bit pattern), and a second prover would need its own
    renderer of those;
  - cores stay plain Rust with host calls behind a trait.
- *What would change the answer:*
  - a wasm target, or a component-model one;
  - host calls quantified over rather than axiomatised;
  - a maintained release.

**Blood** (blood-lang.org, by Anomaly; last seen 15 December 2026, pre-release, compiler
not public; task 6.3, from `try-agent-language-experiments` 1.1–1.2). Typed effects
declare which services a function uses (`save_note needs { Fs, Clock }`), and an
undeclared effect is a compile error. That is our `with` clause at function scope,
enforced by its own compiler rather than checked against the built component.
- *Not pursued; superseded by Rattle for this programme* (the author, 20 December
  2026). Blood was watched for two things:
  - as convergence evidence: Rattle's `allows` clause states what a function may touch,
    as `needs` does, and adds contracts proved in its own prover;
  - as a second source language for the gate: it would have needed wasm components,
    and Rattle's entry above already names a wasm or component target as what would
    change the answer.
- *Not re-checked since 15 December 2026.* Nothing here says whether its compiler has
  shipped. If it ships with a component target before Rattle has one, it becomes the
  second-language candidate again.

## Survey, December 2026 — reviewing a change (`measure-change-review`, task 1.3)

Two rounds of searches, 26 and 27 December 2026. The question: has anyone compared a reviewer who sees only a
specification, design or graph of a change with one who sees its code, on the same faults?

### 27. No such comparison found; what is near it

**None was found.** That is what two rounds found, not a proof that there is none. Read in full text unless said.

| Work | Shown to the reviewer | Result | Limits that matter here |
|---|---|---|---|
| **CR-Bench** (arXiv:2603.11078v1) | The pull request's text and diff | 174 real bugs from SWE-Bench: recall 27% and precision 4% for its best single pass, 33% and 5% with reflection | A model judges the match; calls itself preliminary. Later sections read as a summary |
| **Qodo's benchmark** (blog post, 4 February 2026) | The pull request and a rules file | 580 issues in 100 pull requests, most injected by a model; F1 of 60% for Qodo's own tool | The vendor ran it. A hit needs the right description **and** the right place |
| **Async Control** (arXiv:2512.13526v1) | Code changes, execution trace, chain of thought | 6% missed at 1% false alarms, for an ensemble on a held-out environment | Sabotage by an agent, not mistakes. Later sections read as a summary |
| **Coding with the Enemy** (arXiv:2606.05647v3) | People: merge requests, CI, the agent's explanations | 83 of 88 sessions without a monitor missed the sabotage; with one, it still succeeded in 12 of 19 | One app, one attack; no false-alarm rate found in what was read |
| **Trajectory-informed review** (arXiv:2611.31316v1) | The diff, with or without the agent's trajectory | Recall of reference comments 23.0% from the diff, 25.9% with the whole trajectory, 30.4% with a map of it | Synthetic reference comments; precision not reported |
| **One Session or Many?** (arXiv:2612.37939v1) | A specification **and** the code, no diff | The known issue found in 26 of 87 with separate sessions, 18 with one | Judge and reviewer are the same model; precision not measured |
| **Specification as Quality Gate** (arXiv:2603.25773v1) | Code alone, against executable scenarios | 15 planted bugs, five to an experiment: the scenarios caught all, reviewers varied from none to all | The scenarios were written for the bugs, as its author says. The tests are not a reviewer |
| **Specification-first convergence** (arXiv:2608.12440) | The specification against the code, before and after it is written | 31 audits, about 85 corrections to the specification and 116 to the code | One case, no control, reported by the tool's author; the auditor is the same agent in a fresh session |

- *Older work* on inspecting UML designs compares ways of reading a design, not a design with its code. Seen as
  search summaries only.
- *Taken:* false alarms beside catches; a catch must name the right place; what a reviewer is shown is the thing
  varied. *Corrected:* CR-Bench's bugs are real, not injected, and the case study argues for audits by an agent, not for a
  person to review the specification.
- *Not to be claimed:* that the comparison is the first. Say that we found none.

## Survey, December 2026 — which code has to be read (`say-which-code-to-read`, task 1.1)

Eight searches, two of them for work on code written by agents, and six papers read from their own text on
28 December 2026. **Read in part, not in full**: the sections named below.

### 28. The aim is not new; what is left to us is narrow

| Work | What it already has | What it does not, in what we read |
|---|---|---|
| **Andronick, Greenaway, Elphinstone** (SSV 2010; sections 1 to 4.2) | Nearly our aim: to "isolate the software parts that are not critical to a targeted property, and prove that nothing more needs to be verified about them for the specific property". Untrusted parts are modelled as "capable of carrying out any series of actions authorised by the set of capabilities they possess". About 1,500 lines of the case study are trusted, beside some 7,500 of kernel | A component is trusted by the capabilities it holds, analysed during design. What a contract fixes of a value passed is not used. That the trusted code does as modelled was still to be proved |
| **BriefCASE** (Mercer et al., MODELS 2021, sections I to III; Cofer et al. 2022, searched for how untrusted parts are treated) | An untrusted AI route planner is modelled "by removing any guarantees about its output", and a model checker asks whether the system's requirement still holds. Filters and monitors are put in where it does not | The engineer says which component is untrusted. We did not see a tool work out which ones may be |
| **CW-Lite** (Shankar, Jaeger, Sailer; sections 1 to 3) | Clark and Wilson's integrity as flows between processes, worked out from the system's policy. "It makes the formerly implicit TCB of the system explicit" | It assures that a filter is there, and not that it is right, as it says. Between processes, not by field |
| **Robust safety** (Sammler et al., POPL 2020; Swasey et al., OOPSLA 2017; introductions, and the statement of the theorem in the first) | Trusted code's safety properties hold "even in the presence of arbitrary untrusted code", with a proof, for a sandbox | The split between trusted and untrusted code is given |
| **seL4 enforces integrity** (Sewell et al. 2011; introduction and Theorem 1) | A machine-checked "upper bound on write operations" for a component, whatever its code | It bounds what is written to, not which value |
| **Slicing for review** (NIST's Unravel: Lyle et al., NISTIR 5691, 1995; sections 1 and 5, read 30 December 2026) | "Instead of examining the entire program, the reviewer only needs to examine the statements in the slice". In a commercial example 69% of 419 slices are under a quarter of the program and none is over half | A slice is taken of code that is read by the tool. It leaves out what cannot bear on a value, and not what a checked contract keeps from bearing on it |
| **Program slicing** (Weiser, IEEE TSE 10(4), 1984; pp. 352 to 353) | A slice is "any subset of a program which preserves a specified projection of its behavior" | The same |

- *Taken:* the method of removing every guarantee that is not enforced, and asking what still holds; the wording of
  robust safety; an explicit list of what is trusted.
- *Not to be claimed:* that the line is a new idea, or that ours is proved as theirs are.
- *What we did not find:* work that tells a reader which agent-written components need reading, with a guarantee about
  the rest. Two searches, so say "we found none" and no more.

## Survey, December 2026 — programs that others made (`try-lists-on-others-systems`, task 1.1)

Seven searches on 29 December 2026. Two papers were read in part, from their own text. The rest are
**search summaries only**.

### 29. Flows in automations have been studied; which steps to read has not, that we found

| Work | What it has | How far it was read |
|---|---|---|
| **Tang, Zhou, Chen** (arXiv 2606.29116): 6,003 n8n workflows with a model in them | In 68% a model's output can reach an outside action; in 2.8% a person is asked before one | Sections 3.1, 3.3 and 3.5 in part |
| **Agentproof** (Xavier et al., arXiv 2603.20356): static checks on agents' workflow graphs | Dead ends, unreachable exits, a person before a sensitive tool. Its 18 workflows were written for the study | Abstract and section 7 in part |
| **IFTTT recipes** (Surbatovich et al., WWW 2017) | Labels of secrecy and integrity on triggers and actions; "around 50% of the 19,323 unique recipes we examined are potentially unsafe" | Abstract, introduction and the start of section 3, 30 December 2026 |
| **SandTrap** (Ahmadpanah et al., USENIX Security 2021) | A monitor for third-party code in IFTTT, Zapier and Node-RED. Policies say which modules, functions and values an app may use. It does not say which steps bear on an action | Introduction, and sections 3 to 5 in part, 30 December 2026 |
| **Node-RED conformance** (Schneider et al., arXiv 2502.09117) | Counts each node's declared inputs and outputs against sources and sinks found in its code: "55% of all nodes exhibit more possible flows than are specified" | Abstract, introduction and the start of section 2.3, 30 December 2026 |
| **Workflow slicing** (Yang, Cheng, Xu 2013); program slicing at large (section 28) | The steps that bear on a result, found by going back from it | Summary of the first |

- *Near us:* going back from an action to the steps that bear on it is slicing, and is old. What we add is to
  leave a step out where a contract fixes what it hands on, and to say what its code can then not do.
- *Not to be claimed:* that nobody has asked which steps of a workflow bear on an action.
- *What we did not find:* a figure for the share of steps whose code can change what an action sends.

## Survey, December 2026 — what code uses, and what was answered (`shorten-lists-by-two-statements`)

Searched on 30 December 2026, and read the same day in the parts that bear on us: SPARK's User's Guide 7.4.1 and AdaCore's
note on flow analysis (2013); Frama-C's tutorial on functional dependencies (2016); AWS's two pages on input and output.

### 30. Both statements exist; what differs is who holds them

| Work | What it has |
|---|---|
| **SPARK's `Depends`** | States which inputs each output rests on. GNATprove "verifies the data and flow dependencies of all subprograms", and reports a missing one. Where none is written it makes one from the code, or takes it that all outputs depend on all inputs |
| **ACSL's `\from`** (Frama-C) | The same for C. The tutorial has the user compare it with what the From plugin infers, and does not say that it is checked |
| **AWS Step Functions** | Narrows what a state receives (`InputPath`) and puts the task's result in place itself (`ResultPath`). The pages give this as shaping data, and name no purpose of trust |

- *Taken:* what the first two state, held in the way of the third, since a body here may not have been read.
- *Not to be claimed:* either statement as new.

## Survey, December 2026 — for Paper 5's related work (`add-paper-5`, 4.1)

Read on 30 and 31 December 2026, in the parts named. Four more searches on 31 December, for work
that tells which parts of agent-written programs need no reading, with a guarantee, found none.

### 31. The nearest claims are noninterference, from an architecture or of isolated components

| Work | What it has | Read |
|---|---|---|
| **Chong and van der Meyden** (ACM TISSEC 18(2), 2015; read as arXiv 1409.0309) | **The nearest.** "Information flow security properties can be proved from abstract architectural descriptions, which describe only the causal structure of a system and local properties of trusted components". Filter functions on edges. "For any system that is compliant with the architecture, if the trusted components satisfy their local constraints then the system satisfies the global information-flow properties". The trusted components are given, and their constraints are to be verified by other means | Abstract, sections 1 and 7 |
| **Zhao** (ICECCS 1998; read as arXiv cs/0105008) | Slices of an architecture and not of code, for understanding and reuse | Abstract, start of section 1 |
| **Dimoulas et al.** (ESOP 2012) | *Complete monitoring*: a contract system has to check every value that crosses between components, and blame the right one | Abstract, section 1 |
| **Reflex** (Ricketts et al., PLDI 2014) | Automatic proofs, of a kernel that passes messages between sandboxed components, that low components do not interfere with high ones: "for any two executions where the kernel receives the same inputs from high components … the kernel sends the same outputs". Interference "through channels that occur outside of the kernel" is excepted. The user gives the division | Sections 4.1 and 4.2 |
| **Greiner** (dissertation, KIT, 2018) | Noninterference specified for each service of a component system, composed into guarantees for the whole; the code is verified against it with KeY | Abstract |
| **Dimoulas et al.** (2014) | Declares which components may influence the use of a capability | Abstract, introduction |
| **Askarov et al.** (ESORICS 2008) | What termination-insensitive noninterference lets through in programs with output | Abstract, section 1 |
| **PIDGIN** (Johnson et al., PLDI 2015) | Queries on whole-program dependence graphs | Abstract, introduction |
| **Astrauskas et al.** (OOPSLA 2020) | How Rust's `unsafe` is used, against the hope that it is rare and well hidden | Abstract |
| **Treude** (arXiv 2612.01434, December 2026) | Argues for reviewing specifications and checks in place of each change, people reading what falls outside authorised classes | The parts before and on its limits |
| **Heander et al.** (arXiv 2606.01969) | A design study: reviewing agents' changes by risk per file and line. No guarantee | Abstract. Not cited |

- *Goguen and Meseguer (1982)* is cited for the term. *Bohannon et al.*, "Reactive noninterference"
  (CCS 2009), is what Reflex builds on; its text could not be fetched, so it is not cited.
- *Found by a referee and not by our searches:* the first three rows. Our searches had asked about
  agents and review, and not about architectures.
- *Not to be claimed:* that a guarantee for any code can be had from a design, or that isolated parts can
  be shown not to interfere, as new. What is left to us is that promises checked at run time cut the
  dependence, so that even a step that can write to the destination is excused; that the division is computed for each destination; and that the paper says nothing of the unlisted code but that it is isolated.

## Open verification debts

- ~~**Wassette's permission mechanism**~~ — **resolved, confirmed and sharpened**
  (source, v0.7.1, September 2026). `crates/wassette/src/runtime_context.rs` builds
  one linker for every component and adds WASI 0.2, wasi-http, and wasi-config to it;
  access comes from a per-component policy file (`crates/policy`). So it is not only
  decoupled from WIT: every component is *linked against all of WASI*, and
  confinement is host-configured, which is exactly our earlier wasip1 contrast. We
  found no comparison of imports against policy. Cited in §6.6.
- ~~**Filament's lattice arity**~~ — **resolved, and it cuts the other way.**
  arXiv:2604.14357 (Ching, Zhou, Zhang; v1 only): the lattice is **user-defined**,
  with labels as types ordered by a `FlowsTo` trait and a four-point diamond as the
  running example. It is evidence for an open lattice, not for two points, and is
  now cited as such in Paper 2's lattice open problem (§7.6 of the merged paper), beside W3C Trusted
  Types and the shipped taint systems of §8 above.
- **AgenticOS** (arXiv:2606.21129) — checked again September 2026: still v1 only,
  with no journal reference or venue, so it remains an unrefereed preprint and is
  at most a defensive sentence. Not cited.
- **Foundry's two-altitude lineage** — marketing-level sourcing only.
