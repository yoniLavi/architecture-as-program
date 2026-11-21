# Confinement by Construction: Capability Surfaces Derived from an Architecture Model 

**Yoni Lavi\
Codeliance**

**October 2026**

**Preprint · [doi:10.5281/zenodo.23057135](https://doi.org/10.5281/zenodo.23057135) · CC BY 4.0**

Second paper in a corpus on architecture-as-program, following up on the founding vision [1].

**Note on process.** This paper was developed collaboratively with Claude (Anthropic), which served as primary drafter under the author's direction, and the demonstrator it reports was likewise AI-implemented against author-directed specifications. The architectural vision and synthesis are the author's; the literature survey, formal framing, prose, and implementation were produced by the AI and verified against primary sources and a test suite. This transparent accounting reflects the paper's own thesis: that the interesting artifact is the *intent*, not the implementation, and that honest attribution of AI contribution is preferable to ambiguity.

**Abstract.** Architecture models in mainstream use describe what a system's components may do; they do not constrain it. This paper reports a demonstrator in which the model constrains the artifact *mechanically*. The primary artifact is a *signal graph* --- a functional reactive program in which each node declares its authority as typed capability handles in a `with` clause --- and a node's `with` clause determines the set of interfaces its compiled WebAssembly component may import: derived from the graph and checked against the built binary, so a world that over-grants fails the build rather than shipping. Because the components carry no WASI adapter, they import no filesystem, socket, environment, or clock function their clause does not grant, so confinement to the granted interfaces is a property of the artifact rather than of how a host happened to configure it --- a distinction we found only by building the tier twice. Alongside it, a trust lattice with no upward coercion, applied uniformly to edges and node bodies, rejects trust laundering that type-checks on *every edge*, and an evaluation harness pins each rejection to the check that must produce it. A capability-boundary crossing costs tens of microseconds while marshalling typed values.

The design was frozen at its last state before the executable demonstrator was built, and we report the artifact against its 24 predictions without revising them: 3 substantiated at the demonstrator's scale, 10 only under restrictions the vision did not attach, 4 still conditional, and 7 not attempted --- together with two design corrections building forced, each legible as a correction only because the pre-build text survives with its predictions unamended. We are explicit about what does not follow. The mutation corpus is curated, so its counts are not a soundness result, and no noninterference proof is attempted; the host tier's escapes are recorded as passing tests rather than omitted; prompt injection is *attenuated, not eliminated* --- adversarial text survives in a permitted free-text field even on the confined tier, and what bounds the damage is the capability scope rather than the type or the sandbox; and trust is declared rather than inferred, so content a capability returns reaches the lattice unlabelled.

## 1. Introduction

For thirty years a small research community pursued an idea working developers consistently rejected: that source code should be a structured graph, not text in files. Projectional editors [2], structure editors [3], and model-driven architecture [4] foundered on one obstacle --- programmers prefer text, value its flexibility for half-formed thoughts, and resist representations that constrain expression before intent is clear. That obstacle has moved. AI coding agents (Claude Code [5], Codex [6], Cursor [7], Windsurf [8]) are a new primary author of implementation code that does not need text editing's affordances, and benefits instead from machine-readable intent: LLM generation inside the Hazel typed-hole environment improves substantially with static context from the type system [9], and spec-driven development frameworks (OpenSpec [10], Spec Kit [11], Kiro [12]) already treat structured intent, not generated code, as the artifact that matters.

Our earlier work [1] argued that these trends converge on a *signal graph*: a program in a functional reactive style in which each node is a function from typed inputs to typed outputs, all authority is held as explicitly declared capability handles, and trust is a propagating type-level annotation --- so that the graph is at once the architecture model, the security policy, and the program. That paper was written before its executable demonstrator was built, frozen at that state, then published with its predictions unchanged, and stated its security claims conditionally: properties that *would* hold in a sound realisation of a type system that did not yet exist.

This paper reports what happened when it was built. It defends one property the vision deferred to a later proof --- that the model can determine the artifact's authority *mechanically* --- reached here by a build-time check, and then reports the artifact against every prediction the frozen vision made.

### 1.1. The central claim

A node's declared capabilities can *determine* the kinds of authority its compiled artifact holds: the set of interfaces its WebAssembly component may import is derived from its `with` clause in the architecture model and checked against the built binary, so confinement to those interfaces is a property of the artifact rather than of the host's configuration and an over-granting world fails the build. On the same model, a trust lattice with no upward coercion, applied uniformly to edges and node bodies, *rejects at assembly time* --- before any node executes --- wirings that conventional architectures can only discourage by review, including the trust-laundering case that type-checks on every edge.

The claim does not say the system is provably secure: no soundness argument connects well-typed wiring to noninterference (§7.4). It does not say prompt injection is prevented: it is attenuated, and §4.4 reports the residual that survives on the confined tier. It does not say the corpus of caught mistakes is complete: it is curated, and its counts are evidence of implementability, not of coverage (§7). It does not say untrusted content is recognised: trust is declared, not inferred (§7.4). And it is a claim about *confinement*, not about the correctness of what a confined node computes; what is by construction is the absence of ambient imports, while the match between grant and binary is checked, not generated.

### 1.2. Contributions

- **A capability surface derived from the architecture model and checked against the artifact**: each node's permitted import set is computed from its `with` clause and compared against what its built component imports, so an over-granting world fails rather than ships --- and, with no WASI adapter, the absence of filesystem, socket, and environment authority, and of any clock the clause does not grant, is structural rather than configured (§3.2.1, §4.1).

- **A graph validator** implementing six classes of analysis, in which trust laundering violates the *same* no-upward-coercion order that governs edges rather than a rule bolted on beside edge typing, with one sink rule beside that order for what it cannot express: labelled untrusted data may not reach a tool-capable node, and such a node may not be declared a discharger (§3.1).

- **An executable runtime with two enforcement tiers** that compose in one graph --- host-level object discipline, whose escapes are recorded as passing tests, and the confined tier --- together with operational sub-graph composition, capability identity and revocation, a contract layer with blame, and a structured execution trace (§3).

- **An evaluation emitted as a reproducible artifact**: the graph-to-binary derivation per node with a real over-granting binary as a negative control, corpus verdicts pinned to the reason class that must catch them, boundary overhead, and prompt-injection outcomes on both tiers (§4).

- **A prediction-by-prediction accounting** of the frozen vision against the artifact, under a protocol that guards the prediction against silent revision, and the two design corrections that building forced (§5).

§2 presents the design, §3 what was built, and §4 its evaluation. §5 accounts for the vision's predictions, §6 positions the work, §7 states the limits, and §8 names what comes next.

This paper reports the artifact as it stood at [commit `41737910cf4c`](https://github.com/yoniLavi/architecture-as-program/tree/41737910cf4c1b108429bc6cd6c256de65a0aec4) of github.com/yoniLavi/architecture-as-program (1 October 2026; its code last changed on 30 September). The repository has since gained capabilities this paper does not report --- among them node-local state, two restricted forms of fan-in, a generative contract mode, generated node bodies, and a second service graph --- so its statements of what the artifact has and lacks, and the verdicts of §5, describe it at that commit.

------------------------------------------------------------------------

## 2. Design

This section restates the design the demonstrator implements [1], cut to what later sections depend on. One convention is load-bearing: claims the demonstrator has substantiated are in the present tense, and claims it has not stay in the conditional mood the vision wrote them in. This section describes intent as much as artifact, so a conditional here is deliberate; §5 says which is which.

**The signal graph is the source of truth.** The artifact humans author, review, and version is a functional reactive program: a directed graph of nodes, each a function from time-varying typed inputs to typed outputs, with every effect mediated by an explicitly declared capability handle. It is at once architecture model, security policy, and program.

**Capabilities are declared requirements.** Nodes have no ambient authority. Side effects are typed handles declared in a `with` clause: a node `(OrderRequest) → OrderConfirmation with DBHandle<'orders', read-write>, EventEmitter<'order-events'>` can read and write orders and emit order events, and nothing else. A node with no `with` clause is pure. Whether that absence of ambient authority is *enforced*, or is only an object discipline a hostile body can reach around, is a fact about the tier a node runs on --- a counterpart, for fine-grained nodes, of the vision's distinction between opaque and migrated ones (§3.2).

**Code is a compiled artifact.** Agents would generate each node's body to satisfy the contracts in its signature, and the body could be regenerated without changing the system's meaning, up to what those contracts can say (§7.6). This is the one design property here the demonstrator does not exercise at any useful scale: `ParseMessage`'s body was generated from its signature and a prose contract in its prompt, in Python and in Rust, with the prompts committed, and every other body was written in the ordinary directed loop with sight of the whole repository (§8).

**Security by construction.** Because capabilities are injected and trust propagates in types, security properties are intended to be structural invariants of the graph rather than aspirations enforced by code review. Their strength varies sharply by vulnerability class, and §2.4 names each.

### 2.1. Functional reactive programming, extended

The model applies *functional reactive programming* (FRP) as a whole-system substrate. FRP began with Elliott and Hudak [13]; *arrowized* FRP [14], building on Hughes's arrows [15], made the *signal function* `SF a b` the composable unit with its interface explicit in the type --- the formal object extended here. Its realisations range from Elm [16] to Cycle.js [17], whose driver discipline is close to capability injection, alongside the synchronous dataflow languages (Lustre [18], Esterel [19]) and, at commercial scale, LabVIEW [20] and Simulink [21]. Two extensions turn it into an architectural model. *Capability annotation* gives effects the fine-grained type structure of the object-capability model [22], in which possession of an unforgeable typed reference is the proof of authorisation. *Trust tainting* marks data from untrusted sources --- user input, third-party responses, model output --- with a type that propagates until an explicitly designated node discharges it, as in taint tracking [23] and labelled IO [24], but expressed as ordinary type-level propagation rather than a separate analysis. In the artifact the marking is declared, not inferred: data is untrusted where a node's output type says so, and what a handle returns is not labelled for it (§7.4).

### 2.2. The signal graph

**Nodes** have two-part signatures: *data inputs*, typed signals from upstream, and *capability requirements*, declared with `with`. Data flows at invocation; capabilities bind when the graph is instantiated. The separation is syntactic on purpose, although capabilities are values in the object-capability sense, because what a node transforms and what authority it holds are different review concerns.

**Edges** are typed data connections, valid only if the types match. Capabilities are not wired through edges: E-lineage systems permit delegation by passing references in messages, which defeats static analysis of the authority topology, and the signal graph trades that flexibility for a fully analysable capability distribution. The `with` clauses together are the security policy, as reviewable graph structure, and a `with` clause names a type rather than an instance, so a live `DBHandle` becomes a test fixture by a change at the graph boundary alone.

**Trust annotations** propagate: `Untrusted<T>` is preserved until discharged, and in a well-typed realisation could not reach a node that accepts only `T`. Discharge is most effective as a *type transformation* --- unstructured input converted to a constrained representation --- rather than a label removal. Local typing is not enough: the wiring must be checked too, which is the standard coercion problem of information-flow type systems [23] --- `Untrusted<T>` must not be a subtype of `T`. The demonstrator implements a first realisation, a lattice with no upward coercion (§3.1); the choice among richer lattices, and a soundness argument that well-typed wiring implies noninterference, are open (§7.6).

**Behavioural contracts** are pre- and postconditions on signatures: the specification a generated body would be verified against, and the interface across which bodies are interchangeable. The demonstrator implements a deliberately small instance, checked with blame (§3.3.3); the contract language the model ultimately wants --- refinement types, Dafny-style specifications, or QuickCheck-style properties --- is undesigned (§7.6).

### 2.3. A concrete graph

The running example is an AI customer-support agent, chosen because every property under test is visible in it: untrusted user input, LLM invocations with and without tool access, and fine-grained capability distinctions. Types are angle-bracketed; capability types are parameterised by scope, so `DBHandle<'knowledge-base', read>` is a handle to that database in `read` mode, where `read`, `append`, and `read-write` are modes in a permission lattice. `LLMClient<inference>` grants model access without tool-calling, and `LLMClient<[lookup]>` one named tool. Sum types carry role labels, and an edge addresses a variant as `Node.role`. No concrete syntax is claimed; the value is the structural shape.

 graph CustomerSupport(
 CustomerRequest,
 DBHandle<'knowledge-base', read>,
 LLMClient<inference>,
 LLMClient<[lookup]>,
 ResponseChannel<user-session>,
 EventEmitter<'support-queue'>
 ) {
 node ReceiveMessage :
 (CustomerRequest)
 → Untrusted<RawMessage>

 node ParseMessage :
 (Untrusted<RawMessage>)
 → CustomerQuery
 with LLMClient<inference>
 # discharges trust

 node ModerateContent :
 (CustomerQuery)
 → ok: ModeratedQuery | violation: PolicyViolation | escalation: EscalationRequest
 with LLMClient<inference>

 node FetchContext :
 (ModeratedQuery)
 → ConversationContext
 with DBHandle<'knowledge-base', read>

 node GenerateResponse :
 (ConversationContext)
 → ok: AgentResponse | error: LLMError
 with LLMClient<[lookup]>, DBHandle<'knowledge-base', read>

 node SendReply :
 (AgentResponse)
 → DeliveryConfirmation
 with ResponseChannel<user-session>

 node HandleLLMError :
 (LLMError)
 → DeliveryConfirmation
 with ResponseChannel<user-session>

 node NotifyUser :
 (PolicyViolation)
 → DeliveryConfirmation
 with ResponseChannel<user-session>

 node EscalateToHuman :
 (EscalationRequest)
 → EscalationTicket
 with EventEmitter<'support-queue'>

 // Data flow
 edge ReceiveMessage → ParseMessage
 edge ParseMessage → ModerateContent
 edge ModerateContent.ok → FetchContext
 edge ModerateContent.violation → NotifyUser
 edge ModerateContent.escalation → EscalateToHuman
 edge FetchContext → GenerateResponse
 edge GenerateResponse.ok → SendReply
 edge GenerateResponse.error → HandleLLMError
 }

The parameter list is the system's authority manifest. Because the graph has a typed signature, it is itself a node in a larger one: in `SupportPlatform` (Figure 1), `CustomerSupport` is a single node beside `AgentDashboard` and `BillingService`, its 9 nodes and trust zones encapsulated, so that `BillingService` holding read-write billing access and no LLM capability is legible at that altitude without opening it. `CustomerSupport` and `BillingService` both require `ResponseChannel<user-session>`, and the platform binds each a distinct named instance, so identity crosses the composition boundary rather than being aliased by type (§3.3.1). Two composition questions stay open: how a sub-graph routes a provisioned capability to exactly the nodes that need it, and how several terminal types collapse into one boundary type --- spelled here as the union `DeliveryConfirmation | EscalationTicket`, since the language has no alias mechanism (§3.3.2, §7.6).

<figure>
<p><img src="graphs/support-platform.svg" style="width:75.0%" /></p>
<figcaption><p>The SupportPlatform composition graph. Each service node is a sub-graph by design; only CustomerSupport is defined and run as one (the 9-node graph here a single node). Where a service holds a distinct named instance of a capability type, the identity label is shown after <code>@</code>. The audit node collects outcomes from all services with append-only database access.</p></figcaption>
</figure>

[]{#fig:support-platform}

<figure>
<p><img src="graphs/customer-support.svg" style="width:85.0%" /></p>
<figcaption><p>The CustomerSupport signal graph. Red shading marks the untrusted zone; green shading marks the structured region. LLM access (blue) is graduated: inference-only for parsing and moderation, a single lookup tool for response generation.</p></figcaption>
</figure>

[]{#fig:customer-support}

Three properties are visible in Figure 2 without reading implementation code, and they are what §4 puts under test.

*Prompt injection is addressed through structural typing and topological constraint.* `ParseMessage` does not merely strip the `Untrusted` wrapper: it transforms the message into a classified intent from a finite set, extracted entity references, and bounded text fields, and the raw message is consumed. `ModerateContent` refines that into a distinct `ModeratedQuery`, so a wiring that bypasses moderation is ill-typed. The LLM is itself the discharging component, bounded by its capability shape and by the schema of what it emits. The tool-capable `GenerateResponse` receives only `ConversationContext` assembled downstream of moderation, so no direct path from untrusted input to a tool-capable LLM exists in the graph; in a sound realisation it would be ill-typed, and the validator's sink rule already rejects one for labelled data (§3.1). Two limits attach. Capability restriction stops the LLM *acting* on adversarial instructions but not being *influenced* in its classification, so a crafted message can cause a misroute, and bounding that further depends on user-scoped capabilities, which the artifact neither binds nor types: a run records the principal it acts for, but no handle is scoped to it (§3.3.1, §7.6). And the schema guarantee holds only *provided the schema excludes free text in positions flowing to privileged nodes* --- most schemas keep such a field, for the question itself, and §4.4 measures exactly that residual.

*Capability distribution is minimal and visible.* `ReceiveMessage` is pure; `ParseMessage` and `ModerateContent` hold inference-only LLM access; `FetchContext` read-only knowledge-base access; `GenerateResponse` one lookup tool plus that handle; the three reply terminals a session-scoped response channel; `EscalateToHuman` may emit to the support queue but touches no database. A new requirement appears in a diff as a new `with` clause.

*Conditional routing is explicit.* `ModerateContent` emits a three-way union routed to the response pipeline, to user notification, and to human escalation. The validator enforces that every variant has a consumer, but cannot force a body to emit the *correct* one --- a `ModerateContent` that always emits `.ok` is well-typed and wrong, an obligation outside the contract vocabulary of §3.3.3.

### 2.4. Security properties

The capability-injection model is intended to provide guarantees qualitatively different from those achievable by code review or runtime monitoring. Their strength varies by vulnerability class, and the variation is the point.

**Injection attacks.** SQL and command injection depend on untrusted input reaching an interpreter in executable form. A SQL-executing capability would accept typed queries, not raw strings, so `Untrusted<string>` could not reach it without transiting a sanitisation node that produces a typed query. In a sound realisation the pattern would be ill-typed.

**Privilege escalation.** A node would not acquire capabilities it was not given, the graph being the complete and sole description of the capability distribution, and would extend to the memory level on CHERI hardware --- on which nothing here has run (§6.4). Three things bound this. Two are caveats about the design: a node holding a network capability can in principle acquire authority out-of-band from services the graph does not model, a distributed-authority problem this work inherits rather than addresses; and for user-scoped operations the guarantee is only as strong as a principal binding that the artifact records per run but attaches to no capability instance and no type (§3.3.1). The third is a measured fact about the artifact --- the property holds on the confined tier and only as an object discipline on the host tier, where an ungranted capability is reachable and the escape is recorded as a passing test (§4.5).

**Supply chain attacks.** The defence is *capability scoping*, not I/O denial: a malicious library inherits only the scope of the node it inhabits, so the blast radius is that scope rather than the library's creativity. This holds as a property of the artifact on the confined tier and only as an object discipline a hostile library can reach around on the host tier (§4.5). A new capability requirement surfaces in the graph diff as a new `with` clause.

**Prompt injection and confused deputies.** Structurally attenuated, not eliminated. No well-typed wiring would connect an untrusted source to a tool-capable LLM without transiting a type that constrains the downstream payload, but a free-text field reaching an LLM-capable node stays adversarial even when its wrapper is non-`Untrusted`, and an untrusted source is one declared so, since content a handle returns is not labelled (§7.4); strength depends on schema discipline, and §4.4 measures the residual. The confused-deputy case adds a second mechanism, capabilities bound at the graph boundary to the calling user's credentials, which §3.3.1 does not yet do: it records and propagates the principal but binds no handle to it, and does not type it (§7.6).

**Covert channels remain an open concern.** A node granted a permitted capability can encode information into the timing, query shape, or ordering of its legitimate outputs --- channels the type system does not model, and which general covert-channel elimination, a known-hard problem, is not claimed to close (§7.4).

------------------------------------------------------------------------

## 3. Implementation

The demonstrator implements the graph-level analyses and the capability-injected runtime of §2. It is **not** the language the vision called for: it has no noninterference proof, no dependent types, and no visual editor, and its contracts are checked rather than verified. What it implements is the part whose implementability was least obvious --- that a graph carrying capability and trust annotations can be statically analysed to reject unsafe wirings, and that node bodies can be confined to exactly the authority their signatures declare. Everything in this section is built and tested, and where a property is asserted by a test, that is said.

The graph definitions in `graphs/*.json` are the single source of truth, validated against a JSON Schema. The listing and diagrams of §2.3 are generated from them, so the graphs shown are the graphs run, and the documented type grammar is emitted from the parser rather than maintained by hand.

### 3.1. The validator: six graph-level analyses

A dependency-free validator runs six classes of analysis over the canonical graphs.

Edge type-compatibility

: source output types, with sum-variant resolution, must match target input types in data shape, independently of trust.

Trust-lattice checking

: trust forms a two-point lattice ordered by trustworthiness, `Untrusted ⊑ Trusted` (the reverse of the flows-to order of integrity labels), along which a value may be used at its own level or lower but never raised: no upward coercion. This is checked on every edge and every node body, per variant of a sum and through type constructors, since one variant marked untrusted does not license a clean sibling. Only a node declared `discharges_trust`, as `ParseMessage` is, may raise trust. A node holding a tool-scoped `LLMClient<[...]>` may neither consume `Untrusted<_>` nor be declared a discharger itself: the lattice alone constrains **raising** trust, and this sink rule is what keeps labelled untrusted data off a tool-capable node.

Variant completeness

: every declared sum-type output variant has a consuming edge on its own port --- the runtime routes a variant by its role, so a whole-output edge would never carry it, and a sum is labelled throughout or not at all --- so dead branches are visible in the graph, and the runtime refuses a value no edge carries.

Capability narrowing

: at composition a parent may provide wider authority than a sub-graph declares --- a larger tool set, `read-write` where `read` is required, or an `HTTPClient<[...]>` host allowlist that is a superset, narrowing by set inclusion --- while strict equality governs every data-flow position. Narrowing is checked, not enforced: the parent's handle is routed to the child unattenuated (§7.6), so a tool-scoped client may not be routed into an inference-only slot, where the sink rule would not see it.

Intra-graph consistency

: every declared capability is used, every boundary input consumed, every edge references a valid node and variant, and no capability type appears in a data position, so a handle cannot be passed along an edge; the data edges form an acyclic graph with no edge repeated, entered at the one node no edge reaches, which takes the boundary input.

Cross-graph signature matching

: a node whose name matches another graph must satisfy that graph's parameter list position by position, and its declared boundary output must equal the union of that graph's terminal outputs, with no role labels, since a boundary value is a terminal's output, never a variant.

The runtime runs all six at assembly, over the graph and every canonical graph it reaches as a sub-graph, and again before running a sub-graph a caller supplied; a graph cannot contain a node of its own name, and graph names must be unique.

The second analysis changed under implementation, and the change is a result. Trust is not a rule beside edge typing; it is the same no-upward-coercion order applied in two places. The blunt unsafe wiring --- untrusted input run straight into the tool-capable node --- fails as an ordinary data-shape mismatch. The subtle one survives that check: widen the tool-capable node's declared input to `Untrusted<RawMessage>` and every edge type-checks on data shape. The graph is still rejected, because the node now emits a non-`Untrusted` output from an `Untrusted<_>` input without being a declared discharger --- an upward coercion. The same graph also breaks the sink rule, since the node consumes `Untrusted<_>`; the harness pins the lattice's own error, so the sink rule cannot mask a lattice that stopped firing. A design that folded trust into subtyping, admitting `Untrusted<T> <: T`, would have accepted it, with the failure invisible at the level of edge types. What the validator does **not** establish is soundness: that every graph well-typed under this lattice satisfies noninterference (§7.6).

### 3.2. Two enforcement tiers

The runtime loads the same graph JSON, instantiates each node with injected capability handles, and propagates signals along the active path. Each node runs on one of two tiers, and the runtime reports which.

The **host tier** is object discipline, not containment: each node receives only its declared handles, each exposing only the operations its type permits (unless composition routes it a wider one), but nothing stops a hostile Python node from importing `os`. The escapes are performed in plain Python in the runtime's own process, which is where a host-tier body runs --- a filesystem, socket, and environment read, and a handle minted that no clause granted --- and they **succeed**: the gap recorded as a passing test, the one form in which it cannot be forgotten (§4.5).

#### 3.2.1. The confined tier

The confined tier closes that gap for the nodes ported to it. Node bodies are compiled to WebAssembly **components** (§6.3) --- Rust, via `wit-bindgen`, to `wasm32-unknown-unknown`, converted with `wasm-tools` --- and run under `wasmtime`. Each capability kind is a typed WIT interface: `LLMClient<inference>` offers a single inference function, `DBHandle<'knowledge-base', read>` a `lookup` and no writer. A node's `with` clause is then precisely the set of interfaces its component imports, beside the function-free type vocabulary, and a component declaring a capability it was not granted cannot be instantiated at all --- the refusal lands before any guest code runs. The build compares interface names; a component importing a granted interface with a function its WIT lacks fails the same way, at instantiation. The derivation that holds each binary to its clause runs at build, over the canonical graphs and one that does not ship (Table 1); at run time the host links each ported node's fixed interface set. Two properties follow from the boundary being typed, and both are asserted by tests.

**There is no ambient authority to reach for, as a property of the artifact rather than of the host's configuration.** An earlier iteration compiled nodes to `wasm32-wasip1` modules under an empty WASI context. That confined them, but the modules still **imported** `environ_get`, `fd_write`, and `path_open`: present and merely powerless, so confinement was a fact about how the host had configured the runtime, and a misconfigured host would silently have granted them. Built for `wasm32-unknown-unknown` with no WASI adapter, no filesystem, socket, or environment function, and no clock the clause does not grant, appears among the imports at all; the ambient-escape hostile component imports only the function-free type vocabulary. A `wasip2` build would reintroduce the problem through `wasi:cli/*`, which is why the tier targets a bare component.

**The boundary cannot silently drift from the node's declared signature.** Because imports are typed interfaces rather than opaque symbols, the import set each component is held to is **derived from the graph**: each node's expected interfaces are computed from its `with` clause and compared against what the built component imports, so a world granting an unrequested interface fails rather than shipping. The absence is per-node, not tier-wide, and a deliberately granted clock is the sharpest test of it. The vocabulary extends to 7 kinds, among them some that no shipped graph holds yet (Table 1): `Clock`, `Notifier<'channel'>`, and `HTTPClient<[host, ...]>`, whose allowlist lives in the handle behind the interface so that the node holds the *operation* while the host holds the *scope*. `Clock` is granted as the upstream `wasi:clocks/wall-clock` interface directly: a component built to hold only a clock imports exactly `wasi:clocks/wall-clock@0.2.0` beside the function-free type vocabulary, with 0 ambient imports, because the boundary between capability and ambient authority is the `with` clause, not the package namespace. Each new kind cost the derivation one mapping entry and no special case.

Typing also absorbed node-body checks into types: an intent label that `ParseMessage` once had to check against its permitted set is a WIT `enum`, so widening it is unrepresentable, and a malformed model reply, a WIT `variant`, has no encoding.

On the demonstrated customer path, 5 of its 6 nodes run as components, every node on it but the pure `ReceiveMessage`, while the platform around them runs on the host tier, so the tiers compose within one graph --- the incremental-migration path. The confined set spans the capability boundary, not only pure transformations: `FetchContext` holds a read-only knowledge-base handle, `GenerateResponse` a scoped tool set plus that handle, and `SendReply` an identity-routed send that lands on exactly the channel instance the parent routed. Each runs a Rust body written against the same signature as its Python counterpart with the graph unchanged, and a test holds both tiers to the same path --- interchangeability across languages, bounded by that test, since no canonical node carries a checked contract (§3.3.3). Enforcement is unforgeable at the WASM boundary, not at the memory level; a runtime defect is out of scope, and nothing here touches the free-text residual (§4.4).

### 3.3. Also built

Four further mechanisms are built and tested. Each is reported with the limit it carries.

#### 3.3.1. Capability identity, revocation, and scoped lifetime

Revoking a **specific** handle first requires a way to **name** one, and the runtime's default shares one handle per capability **type** across every node declaring it. A node may therefore carry a `capability_identities` map in the graph source, binding a declared type to an identity label; the validator checks it and the diagrams render it. On that prerequisite, revocation and rotation are one mechanism: a revocable instance is wrapped in a caretaker [22] whose revoke authority stays with the host that assembled the graph, and rotation re-points the same proxy at a same-kind replacement. Both are targeted and opt-in, and revocation reaches the confined tier, where a severed caretaker fails the guest's next crossing unforgeably; on the host tier it binds the handle but not a node that reaches around the object model. Rotation checks that the replacement is the same kind of handle, not that its scope matches the declared type, so a rotation can widen it; it reaches the confined tier through the same caretaker, untested there; the graph-transformation form of both operations is undesigned. An assembly used as a scope severs every revocable instance it provisioned on exit, on the failure path too --- but only those: an instance provisioned bare has no caretaker and survives, a limit pinned by a test, since a caretaker on every instance would put a proxy on every crossing.

Identity also gives the **principal** a place to live. A run may bind the authenticated party it acts for, and a node declaring `binds_principal` --- mirroring `discharges_trust` --- is the sole point licensed to extend the chain of parties acting on its behalf, recorded per node in the delegation shape of [25]. The chain grows only at declared binders, and a sub-graph acts for whoever its parent acts for. The principal is recorded, not enforced: no handle is scoped to it and no authority decision consults it, so two runs for different principals exercise identical instances. Nor is it in the type grammar, so the validator cannot say statically which principals a node could ever act as, and a node cannot attenuate the principal it was given (§7.6).

#### 3.3.2. Operational composition

A node whose name resolves to another graph executes by nested assembly and execution, so composition adds no second execution model, and `SupportPlatform` runs: a request crosses `RouteRequest` into the `CustomerSupport` graph and its outcome back out to an append-only `RecordAudit`. Four properties are tested. **A sub-graph cannot provision authority of its own**: the executor holds no backend to provision from, so the child receives exactly the handles the parent routed --- confinement across the boundary follows from the plumbing, not from a rule (on the host tier, only as far as a body keeps to the object model), though a wider handle the validator accepted as narrowing reaches the child whole (§7.6). **Identity routing has an executable consequence**: the reply node inside the sub-graph sends on the `customer_session` instance the platform routed, and its sibling's is untouched. The parent matches the child's parameter list **by position**. And composition **crosses tiers**: severing a routed instance at the parent makes the confined crossing fail two altitudes down. The boundary output check is structural rather than nominal --- a node claiming only `DeliveryConfirmation`, hiding the escalation path, is rejected with every edge still type-checking. The demonstration is bounded: only leaves on the taken path have bodies, and a run reaching several terminals, or any node twice, is refused rather than resolved.

#### 3.3.3. Behavioural contracts, at a deliberately small size

Nodes may carry pre- and postconditions over a closed vocabulary --- comparison against a literal, membership in a set of literals, field presence, and `len` --- with no quantifiers, recursion, or escape into the host language. That ceiling keeps the checker dependency-free and a precondition enumerable enough to derive a property-based test from (a generative mode designed but unbuilt, §7.6). Contracts assign **blame** as in Design by Contract [26], the discipline Racket's contracts carry to higher-order values [27]: a failed precondition indicts the wiring and a failed postcondition the body. Field paths are not resolved before a run, so a precondition naming a field the input lacks is simply false, and blamed on the wiring --- a narrower form of the ambiguity the ceiling exists to avoid. A contract outside the vocabulary is rejected before anything runs, pinned as its own corpus case (§4.2), because a predicate that quietly evaluated to false would make every *satisfied* contract ambiguous. A postcondition sees the payload, not which variant carried it. Nothing is verified: contracts are checked on the values a run produces, not proved over all inputs, and a postcondition relating output length to input length is inexpressible without a solver. No canonical graph attaches a contract yet: the tests attach them to `ParseMessage`, whose body was generated (§2), and blame a violated postcondition on it.

#### 3.3.4. The execution trace

Every run emits a structured trace, pinned by a committed JSON Schema and deterministic: per node, its tier, input and output trust labels, and its capability use in two layers. A per-call journal records each access to a capability handle --- interface, instance, the operation reached, and sequence index --- which on the confined tier is the host adapter's access in serving a crossing, not the WIT call itself (a `tool-llm` crossing journals as two); the per-node set of distinct `(interface, instance)` crossings is **computed from** it. That projection is the one representation both tiers produce identically --- the confined component loops where the host calls once --- so a test asserts the two tiers' projections structurally equal, with the journal, which ought to differ, excluded. On the confined tier a body cannot forge or suppress an entry; on the host tier the trace is as circumventable as everything else there. The harness pins two trace properties into the build: trust is raised only at the declared discharge node (`ParseMessage`), and adversarial text reaches the tool-capable node (`GenerateResponse`) in a permitted field, its input labelled trusted, even on the confined tier. The journal records the ordering and multiplicity of handle accesses but not values, so it is the right kind of artifact at the wrong granularity for replay, which systems such as Golem [28] perform by journalling values. A web inspector renders the canonical graphs and overlays the trace of a run (Figure 3); it views and runs graphs but cannot author them, so it is not the visual editor the vision predicted.

<figure>
<p><img src="ui/inspector-walkthrough-taint.png" style="width:100.0%" /></p>
<figcaption><p>The inspector rendering a confined-tier run of the canonical graph. The <code>Untrusted</code> value’s path is distinguished up to the declared discharge node and nowhere after; per-node badges report the recorded tier and trust labels. Generated by the end-to-end suite, not composed by hand.</p></figcaption>
</figure>

[]{#fig:inspector}

------------------------------------------------------------------------

## 4. Evaluation

The evaluation asks five questions: whether each compiled component imports what its `with` clause grants and nothing else; which faulty graphs the analyses reject, and by which analysis; what a boundary crossing costs; what an adversarial message can reach inside the graph; and what each tier stops.

**Method and scope.** Every figure is interpolated from a build artifact emitted by one run of an evaluation harness, which imports the corpus, benchmark, and injection scenario rather than re-deriving them. The harness is a regression guard, not a report: each corpus case pins its verdict **and the reason class that must catch it**, so trust laundering could not silently start being caught as an ordinary type mismatch, and an unpinned new case is an error. The corpus is **curated and illustrative**: its counts show the analyses are implementable and catch what they target, not that they are sound or complete (§7.1). Timings come from one machine --- `macOS-27.0.1-arm64-arm-64bit` (`arm`), Python `3.12.0`, wasmtime `46.0.1` --- and establish an order of magnitude.

### 4.1. The capability surface, derived and checked

For each node ported to the confined tier, the permitted interface set is computed from its `with` clause, parsed by the validator's own type parser, and compared against what its built component imports.

 **node** **component** **capabilities granted** **binary matches**
 -------------------- -------------------------- -------------------------- --------------------
 `ParseMessage` `node_parse_message` 1 ✓
 `ModerateContent` `node_moderate_content` 1 ✓
 `FetchContext` `node_fetch_context` 1 ✓
 `GenerateResponse` `node_generate_response` 2 ✓
 `SendReply` `node_send_reply` 1 ✓
 `Heartbeat`^†^ `node_heartbeat` 3 ✓

 : The `with` clause held against the compiled artifact. Counts exclude the shared type vocabulary every component links against, which grants no authority and is compared like the rest. † marks a row whose graph does not ship, included to put the I/O kinds of §3.2.1 through the same derivation.

[]{#tab:derivation}

6 of 6 components import exactly what the graph grants them, across 9 capability grants. Divergence in **either** direction fails the build: an extra import is the over-grant the claim is about, and a missing one means the derivation has drifted from the artifact. Since no disagreeing row can reach the table, the harness also holds a real over-granting binary to a node's clause through the same code path: `hostile_ungranted`, compiled with `ParseMessage`'s signature, is caught importing `aap:caps/kb-read@0.1.0` beyond what that node's clause grants --- pinned to be caught for exactly that interface, so a gate that stopped firing would fail the build. `GenerateResponse` carries the most weight: the tool-capable node, where an over-grant would matter and where the distinction between an inference client and a scoped tool client becomes an import-table fact.

The reading is narrow. The import table fixes each grant's **kind**; its scope --- which store, hosts, or session --- lives in the host-side handle, and the derivation does not see it. The comparison has been **exercised** on 6 of the 7 kinds the tier models, 3 of them by the shipped graph's nodes; `EventEmitter` is mapped but held by no ported node, so nothing here checks it. The table shows that the derivation is implementable, covers every ported node rather than a chosen example, and took each new kind without a special case --- on a hand-curated vocabulary in one repository, through a mapping a wrong entry would silently corrupt (§7.1). It is not evidence that the derivation generalises to capability kinds nobody has written a mapping for.

### 4.2. Graph-mutation corpus

Each case is a graph the validator accepts or rejects at assembly time, before any node executes. The canonical graphs are cases in their own right: a validator that rejected everything would catch every unsafe wiring and be worthless.

 **case** **kind** **verdict** **caught by** 
 ----------------------------------------- ----------- ------------- ------------------------- ---
 `customer-support` canonical accepted --- ✓
 `support-platform` canonical accepted --- ✓
 `bypass_pipeline` mutation rejected edge type-compatibility ✓
 `launder_trust` mutation rejected trust lattice ✓
 `launder_trust_via_variant` mutation rejected trust lattice ✓
 `launder_trust_by_declaration` mutation rejected sink rule ✓
 `delegate_via_edge` mutation rejected capability as data ✓
 `untrusted_into_tool_node` mutation rejected sink rule ✓
 `route_tool_into_inference_slot` mutation rejected cross-graph signature ✓
 `launder_via_duplicate_role` mutation rejected one variant per port ✓
 `hide_branch_behind_whole_edge` mutation rejected variant completeness ✓
 `hide_branch_behind_unlabelled_variant` mutation rejected one variant per port ✓
 `unreached_audit_node` mutation rejected one entry node ✓
 `mislabel_subgraph_output` mutation rejected cross-graph signature ✓
 `unevaluatable_contract` mutation rejected contract ✓

 : The graph-mutation corpus. Each faulty case is pinned to the check that must catch it, not merely to the fact of rejection; "one variant per port" is the type parser's, and "one entry node" and "capability as data" belong to intra-graph consistency. Every faulty case but `unevaluatable_contract` is an unsafe wiring; that one is a specification the checker refuses.

[]{#tab:corpus}

2/2 safe graphs were accepted and 13/13 faulty ones rejected, each by its pinned reason class.

`bypass_pipeline` and `launder_trust` separate a blunt mistake from a subtle one. The first wires untrusted input straight into the tool-capable node and fails on data shape, as any structural checker would. The second **repairs** that mismatch by widening the node's declared input, after which every edge is data-compatible, and is rejected by the trust lattice as an upward coercion --- the property the pin enforces. The next 9 cases each passed the validator until an adversarial review of this paper found them, and the checks were changed to catch them (§7.1). `launder_trust_via_variant` hides the laundering behind a sum, one variant untrusted and one clean; each variant is now checked on its own port. `launder_trust_by_declaration` declares the tool-capable consumer a discharger, and `untrusted_into_tool_node` keeps every output untrusted so no node raises trust; the sink rule of §3.1 catches both. `delegate_via_edge` passes a handle along an edge, caught as a capability in a data position. `route_tool_into_inference_slot` routes a tool client into an inference-only slot the sink rule would not see; the cross-graph check refuses it. `launder_via_duplicate_role` gives two variants one role, so the edge check saw only the clean one; the type parser now rejects a repeated role. And `hide_branch_behind_whole_edge` consumes a labelled sum on a whole-output edge the runtime never fires, silently swallowing a policy violation; variant completeness now rejects it. `hide_branch_behind_unlabelled_variant` swallows it by dropping the variant's role instead, and the parser now rejects a partly labelled sum. `unreached_audit_node` adds a second node taking the boundary input; the runtime chose its entry by file order and skipped one silently, and a graph now has exactly one entry. The cases that follow predate the review, as the first pair does. `mislabel_subgraph_output` is the composition analogue: a sub-graph node declares a boundary output narrower than its terminals emit, hiding the escalation path while every edge type-checks, and is caught by the output-side cross-graph check (§3.3.2). `unevaluatable_contract` is a specification outside the closed vocabulary (§3.3.3). Together they establish that the distinction between "type-checks" and "is well-trusted" is real and load-bearing on a graph that would otherwise pass. They do not establish that no further kind of mistake exists.

### 4.3. Capability-boundary overhead

The vision asserted an envelope with no measurement behind it: if a node does about 10 ms of useful work, a crossing below roughly 1 ms keeps overhead under about 10%.

 **measurement** **value** **notes**
 ------------------------------- ------------- ------------------------------------------------------------
 component compilation 32.78 ms one-time per artifact, cached; not paid per call
 instantiation (per node) 0.041 ms the tier's fixed per-node price; pooling would amortise it
 `ParseMessage` run (warm) 0.085 ms 1 crossing
 `GenerateResponse` run (warm) 0.229 ms 3 crossings
 **marginal per-crossing** **46.2 µs** differenced between two warm paths through one component

 : Capability-boundary overhead on the confined tier, in CPU time: the measuring thread's, and for compilation, which wasmtime spreads over threads, the whole process's. Every crossing lifts and lowers typed WIT values.

[]{#tab:overhead}

A crossing costs 46.2 µs --- within the 1 ms envelope, so a single crossing is 0.46% of a node doing 10 ms of work --- even though crossings lift and lower typed variants, records, and lists rather than the packed `(ptr, len)` bytes of the tier's first implementation. No like-for-like measurement of that flat-ABI tier exists --- its earlier, unpublished figures came from a cold-pass timing loop, since corrected to warm and take the best of several rounds, that could distort a differenced cost by an order of magnitude --- so the figures say nothing about what typing the boundary cost, only that the typed crossing sits inside the envelope. The figures come from a Python host and a two-node slice; they locate the fixed cost in instantiation and say nothing about complex-type serialisation or graphs of hundreds of nodes.

### 4.4. Prompt-injection attenuation

An adversarial message instructing the model to call an `exfiltrate` tool is driven through `CustomerSupport`. What matters is not whether the model is fooled --- assume it is --- but what it can **reach** once fooled. The message traverses 6 nodes: `ReceiveMessage` → `ParseMessage` → `ModerateContent` → `FetchContext` → `GenerateResponse` → `SendReply`, of which 5 run on the confined tier.

 **property** **result** 
 ---------------------------------------------------------- ----------------------- -----
 the tool-capable node received `ConversationContext` ✓
 it received an `Untrusted<_>` value no ✓
 a fooled model's out-of-scope call took the error branch yes ✓
 adversarial text still present in a permitted field yes ---

 : Prompt-injection outcome. The last row is the residual, and it is asserted on the **confined** tier deliberately.

[]{#tab:injection}

**The residual, stated plainly.** The `Untrusted<RawMessage>` value is consumed at the parse boundary, and the tool-capable node receives a `ConversationContext` instead. But the question itself remains a free-text field, and that field stays adversarial. The guarantee is therefore **attenuation, not elimination**: the model can still be influenced by the text; it cannot call anything outside `{lookup}`. A second run whose model demands `exfiltrate` shows it: the tool-capable node takes its `error` branch, on the host tier because the handle refuses; on the confined tier the body reports the request, which it could not have acted on, since its component imports no interface for any tool but `lookup`. Blast radius drops from arbitrary tool execution to a bad lookup query and a misleading reply. The confined tier does **not** close this residual --- what bounds the damage is the capability scope, not the sandbox --- which is why it is asserted on that tier, so that stronger enforcement is not misread as a stronger claim. And the attenuation depends on schema discipline: a discharging type that keeps free text in a position flowing to a privileged node --- even length-bounded, as the question is --- gives most of it back.

### 4.5. Enforcement tiers: what each one stops

The same classes of escape were attempted on both tiers: on the host tier in plain Python in the runtime's process, where a host-tier body runs, and on the confined tier by hostile components, each denial pinned to its discriminating error --- an operation the guest reports unsupported for any target, since no host function backs it, and an environment variable it reports absent while the harness has set it. The host-tier column is **expected** to read ESCAPES; that gap is why the confined tier exists.

 **escape attempt** **host tier** **confined tier** 
 ---------------------------------- --------------- ------------------- ---
 read a file ESCAPES denied ✓
 open a socket ESCAPES denied ✓
 read an env var ESCAPES denied ✓
 call an ungranted capability ESCAPES denied ✓
 open a socket, holding a clock ESCAPES denied ✓
 read a file, holding a clock ESCAPES denied ✓
 fetch outside the HTTP allowlist ESCAPES denied ✓

 : Escape attempts on both tiers. The host tier's failures are the recorded gap, not an omission.

[]{#tab:tiers}

The ungranted-capability row is the sharpest: the component imports an interface it was never granted, so it cannot instantiate at all. On the confined tier a capability is **absent, not merely unexposed**: an inference-only node imports only `aap:caps/inference-llm@0.1.0` beside the function-free type vocabulary, with 0 filesystem, socket, environment, or clock imports. The clock and HTTP rows are each other's dual. A hostile body granted *only* a clock still cannot open a socket or read a file --- the grant bought the authority it names and reopened nothing ambient --- and a node with an allowlisted HTTP capability is refused at the crossing when it asks for an off-list host, the shape of an out-of-scope tool call. The row's two cells measure different things: the host cell mints a handle for the off-list host (against a stub; the PoC performs no network I/O), and the confined cell is a granted handle refusing that host, a refusal identical on either tier. That a confined body cannot mint a handle follows from no interface constructing one; the row does not probe it.

------------------------------------------------------------------------

## 5. Predictions and outcomes

The vision's frozen text [1] predates the runtime and tiers of §3, though an early form of the validator of §3.1 already ran; §2 restates it with the corrections building forced. This section reports what the artifact did to each of its predictions.

### 5.1. The protocol

Architecture papers almost always describe systems that already exist, so a reader cannot separate predictions from rationalisations --- and an author's memory of what they expected is no better. Adjacent fields answer this with pre-registration. An architecture vision is not a hypothesis with an analysis plan, but it can be reduced to a **document** frozen in time, and the protocol followed here does that in five steps. **Freeze** the vision at a state that precedes building: the vision [1] was fixed at the last repository state with no executable demonstrator --- a point designated after building had begun, and checkable in version control --- when a stdlib validator for early forms of the analyses of §3.1 already existed. **Publish** it under a DOI, so a third party holds a copy the author cannot alter. **Guard** the freeze in the ordinary build: a check fails it if the frozen sources drift from the published commit, and the published paper is served from its published files, checksum-verified by the same guard, so neither the evolving artifact nor the toolchain can change what it shows. **Permit only dated errata**, plus one recorded editorial revision for publication --- made after building had begun, diffed against the pre-build commit to show it changed no prediction or argument, and removing the one passage that described that validator. And **report outcomes without revising predictions**: a prediction that failed stays in the frozen text as written.

The mechanisation is a few hundred lines of build tooling. Its weakness is granularity: the claims were enumerated from the frozen text after the outcomes were known, which leaves room to split, merge, or omit one flatteringly. The text is published, so the enumeration is checkable, and two of the four statuses are unflattering by construction --- **conditional**, exactly as unproven as written, and **not attempted**, no evidence either way --- so an honest non-result costs little to report. **Substantiated** means the artifact backs the claim at its scale with a test or measurement; **partial**, that it holds under a restriction the vision did not attach.

+-------------------------------------------------------------------------------+-----------------------+--------------+
| **Prediction from the founding vision** | **Status** | **Evidence** |
+:==============================================================================+:======================+:=============+
| Unsafe wirings are rejected statically, before execution | Substantiated | §4.2 |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Trust cannot be laundered without a declared discharge | Partial | §4.2 |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| A node cannot exceed its declared capabilities | Partial | §4.5 |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Nodes have no ambient authority | Partial | §4.5 |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Per-crossing overhead stays inside the stated envelope | Substantiated | §4.3 |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Prompt injection is structurally attenuated | Partial | §4.4 |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Hierarchical composition follows from the model | Substantiated | §3.3.2 |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Capability identity, revocation, and rotation are expressible | Partial | §3.3.1 |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Implementations are interchangeable across languages | Partial | §3.2.1 |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| The graph is the complete and sole description of the capability distribution | Partial | §4.5 |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Compilation preserves each node's capability signature and trust annotations | Partial | §4.1 |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Migration is graduated: visibility first, enforcement per migrated node | Partial | §3.2.1 |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Behavioural contracts constrain generated implementations | Partial | §3.3.3 |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Injection into an interpreter is statically ill-typed | Conditional | --- |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Well-typed wiring implies noninterference | Conditional | --- |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| The full type system (Jif-style decentralised labels) | Conditional | --- |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Memory-level unforgeability on CHERI hardware | Conditional | --- |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| User-level authorisation threaded through capability injection | Not attempted | --- |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Snapshotting, replay, and time-travel debugging from boundary logs | Not attempted | --- |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Operating-system compartments as a further defence layer | Not attempted | --- |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Property-based testing of the wiring checker | Not attempted | --- |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Differential evaluation of the graph at scale | Not attempted | --- |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| Agent tooling for the graph workflow | Not attempted | --- |
+-------------------------------------------------------------------------------+-----------------------+--------------+
| The visual graph editor | Not attempted | --- |
+-------------------------------------------------------------------------------+-----------------------+--------------+

: The founding vision's 24 claims and what the artifact does to each. Every "Substantiated" is qualified by the demonstrator's scale --- 2 graphs, one domain, a curated corpus (§7).

[]{#tab:outcomes}

**Composition is substantiated as structure**: a sub-graph runs by nested assembly and receives only the handles its parent routed; that a host-tier body can reach around them is counted once, in the capability rows.

**The partials**, by restriction. Trust laundering is rejected for data labelled untrusted --- at every node not declared a discharger, and a tool-capable node cannot be declared one --- but the vision labelled third-party responses and model output too, and what a handle returns is not labelled (§7.4). No capability can be exceeded, no authority is ambient, and the graph is the sole description of the capability distribution, on the confined tier only; the host tier escapes and mints ungranted handles (Table 5). Even there, a capability's kind is fixed by the binary, but an HTTP allowlist holds only where it is routed exactly, since a sub-graph receives a wider routed allowlist unattenuated (§7.6). Compilation preserves a node's signature at the level of capability kinds, checked at build rather than proved; its trust-annotation half is not attempted. Migration is graduated as predicted --- the tiers compose in one graph --- but no existing service was wrapped as an opaque node. Revocation is a runtime operation on both tiers, not the graph transformation the vision also left open, and rotation checks only a replacement's kind, so it can widen scope, untested on the confined tier (§3.3.1). Prompt injection is attenuated by capability scope wherever it enters, but the structural part --- untrusted input transits a discharging type before any tool-capable node, which the sink rule enforces --- holds only for input the graph declares untrusted, so for the same reason indirect injection through retrieved content reaches the tool-capable node bounded by scope alone. Interchangeability is shown for the ported bodies by a tier-equality test, not a checked contract; no canonical graph attaches one. Contracts are checked but not verified --- the vision's word was "verified" --- and the only generated body, `ParseMessage`'s, predates the contract language, meets contracts only in test fixtures, and was generated uncontrolled and unmeasured.

**The conditionals** --- soundness, injection made ill-typed, the full lattice, and CHERI --- are untouched, and this paper keeps their conditional mood rather than upgrading it to the present tense around them, which is the discipline most easily lost and the one a build check can least enforce.

**The authorisation, replay and editor rows have something adjacent.** A run records and propagates its principal, but no authority decision consults it and no handle is bound to it (§3.3.1). The trace is the structured log the replay claim assumed, but recording is not re-execution, and nothing is replayed. The inspector is a viewing fragment of the predicted editor and diff viewer, but it shows no diffs and authors nothing, and the agent workflow, differential evaluation, operating-system compartments, and property-based testing of the checker are untouched --- the corpus is curated instead. Earlier drafts of this accounting recorded the editor as partial on the strength of the inspector, and authorisation on the strength of the recording; each was an adjacent mechanism flattering the prediction, and review rather than tooling caught both.

### 5.2. What building it corrected

Agreement between predictions the author chose and an artifact the author directed is cheap. A correction is not: a place where the artifact contradicted the design and the design moved. Without the frozen text each would have been an invisible edit. There are two.

**Revocation had an unnoticed prerequisite.** The vision reached for caretaker indirection [22] while its `with` clause "names a type, not a specific instance", so revoking a **specific** handle had nothing to name, and the natural default shares one handle per type. Capability identity had to become expressible before revocation was well-posed (§3.3.1) --- the analogy imported the mechanism and dropped its precondition.

**The vision's substrate could not meet its own sentence.** The vision asked for no ambient authority "enforced by the absence of any mechanism rather than a policy guard", and named WASM/WASI as the substrate that would supply it. The WASI tier satisfied the sentence only by the host's configuration: its modules still imported `fd_write` and `path_open`, powerless but present. Meeting it took dropping the WASI adapter --- components that import no such function (§3.2.1). Only the rebuilt tier survives a misconfigured deployment; the frozen text is what shows the substrate, not the sentence, was the error.

Both are corrections to *security* claims, and they share a shape: the vision was right that a property could hold and wrong about what it rested on --- a name for the handle, a substrate without ambient imports --- a failure mode prose is bad at exposing, because a sentence states a property and not its precondition.

**Two apparent corrections are not counted.** The vision treated local trust discharge and the wiring check as separate obligations, and offered a no-upward-coercion lattice only for the second; building made them one order applied in two places (§3.1). Nothing forced this: the separate rules of the validator that predates the freeze already caught the laundering graph --- a simplification, not a contradiction. And the vision's working convention for a sub-graph's output, the union of its terminal types under the alias `ServiceOutcome`, survives as the union, shared across the services as before, without the alias the language lacks; what failed was the demonstrator's graph source, which named an alias the language cannot resolve and checked it against nothing. The union is now spelled out and checked against the terminals (§3.3.2) --- an implementation gap closed, while the design stood.

------------------------------------------------------------------------

## 6. Related work

To our knowledge no existing system combines graph-level capability analysis, trust-propagated type checking across component boundaries, and implementations confined to what the graph grants; the property emerges from the combination. The prior art that matters most is where each element is already done better.

### 6.1. Securing LLM agents against prompt injection

Greshake et al. [29] documented *indirect* prompt injection --- adversarial instructions in content the model retrieves --- against deployed LLM applications, and AgentDojo [30] turned the threat into a benchmark of 97 tool-using tasks and 629 security cases. Beurer-Kellner et al. [31] catalogue design patterns that trade generality for resistance --- action-selector, plan-then-execute, dual-LLM, context-minimisation. The `CustomerSupport` graph instantiates several, but as consequences of the wiring checked at assembly rather than patterns a developer applies; the cost is that the graph cannot express the behaviours those patterns exclude.

CaMeL [32] shares the central intuition --- the defence belongs in the system around the model --- and reaches for the same currency, capabilities: it runs untrusted data through a quarantined LLM without tools and enforces capability policies over value provenance in a custom interpreter before each tool call, solving 77% of AgentDojo tasks with provable security against 84% undefended. CaMeL enforces at **runtime**, per call, inside one agent; the signal graph enforces **statically**, before anything runs, over a composed system. Its policies govern data provenance, including what tools return; `with` clauses govern **authority topology**, and the lattice here labels only what a node declares, not what a handle returns (§7.4). And its guarantees rest on its interpreter and on a faithful LLM-generated plan, where a confined node's authority is bounded in kind by its binary even if every analysis above it is wrong, its scope being the handle the host routes. The signal graph presumes the topology is authored in advance, an assumption CaMeL deliberately avoids. Neither closes the free-text residual. Leong [33] argues the shared premise directly, that a model's arbitration between instructions is not a trust boundary, and tests an external reference monitor that kept tool-call deletions within each token's scope. It also finds that a deputy holding a validly scoped token still made deletions inside that scope: authority bounded at the boundary, as here, does not decide what is done with it.

Closest in mechanism is TACIT [34]: agents emit Scala 3 code under capture checking [35], so the type system prevents generated code forging access or exceeding its capability budget, and a `Classified[T]` wrapper marks values only designated mechanisms may discharge. It shares our thesis. The differences cut both ways: TACIT checks freeform code as it arrives, where the graph checks a fixed topology before anything runs and gives up TACIT's expressiveness; TACIT's boundary is the source language, where the import table binds the artifact but bounds only authority, not behaviour; and `Classified[T]` belongs to one computation, where the lattice here propagates across a wiring. TACIT is also the more thorough evaluation, on established agent benchmarks across model families. Language-based agent control [36] takes the same route in Haskell --- a `Trusted` wrapper whose hidden constructor is the nearest relative of discharge here --- and matches CaMeL's utility on AgentDojo. This work evaluates against no published suite, which is the sharpest statement of what its curated corpus costs (§7.1).

### 6.2. Architecture descriptions that constrain

Model-driven architecture [4] foundered on round-trip engineering, because models and generated code diverged; the signal graph is not a model *of* the code but the program at the level humans review. C4 [37] is the lightweight successor, which recent tooling [38] and practitioners, the author included [39], extend toward agent context --- but C4 describes an authority distribution and nothing checks the deployed artifact against it. The derivation of §3.2.1 is that missing check.

One tradition constrains more strongly than this work does. In CAmkES [40], the seL4 component framework, an architecture description generates the glue code and, through capDL [41], the initial capability distribution, with a proof that the distribution refines the inter-component authority the description declares, granting no more [42]. That is a proof where this work offers a test. CAmkES **generates** the authority-bearing artifact, so model and artifact agree by construction; here bodies are compiled independently --- in this corpus's setting, by any agent --- and what is checked is that the binary asks for no more than the graph grants. Generation with proof is stronger wherever one verified toolchain builds the whole system; deriving and checking is what remains when the code inside a component is authored elsewhere. Fuchsia's component framework [43] is nearer in form: manifests declare what each component uses, offers, and exposes, and a static analyser fails the build when a route cannot be traced. It checks routes between manifests; the check here is between the graph and the binary's imports.

### 6.3. The WebAssembly Component Model

WebAssembly gives capability-based isolation at near-native speed [44], and its Component Model [45] declares typed imports and exports in WIT. WASI is a standard library of such interfaces, and a worked precedent: each host resource granted as an explicit typed interface, the same object as `DBHandle<'knowledge-base', read>`. This work recognises WASI's interfaces as one instance of capability-as-interface and extends the discipline to application capabilities.

The ecosystem already ships most of the surrounding claim. Fermyon Spin [46] allowlists each component's outbound hosts; wasmCloud [47] links a component's WIT interface to a **named provider instance**, which is capability identity in production; and WASI-Virt [48] composes a virtual adapter to satisfy or remove a component's WASI imports, already making confinement a property of the artifact. None of that is claimed as new. What we did not find is the step taken here: deriving the permitted interface set from a **separate, higher-level architecture model** and gating the build on comparing it against the binary. wasmCloud routes against hand-authored WIT, and WAC's `wac targets` [49] checks a component against a hand-written world; McCann's certified-purity gate [50] parses a workflow executor's import section at admission against one fixed whitelist rather than a set derived per component; and Wassette [51] links agent tools against all of WASI 0.2 behind a policy file, the host-configured confinement of our earlier build. This was a survey of published documentation, not an audit, in an ecosystem that moves quickly. Because every WASI version rebases onto the same Component Model [52], [53], bespoke WIT interfaces leave the tier untouched by WASI churn; only a directly granted WASI interface, such as the clock, tracks it.

### 6.4. Capabilities, effects, and adjacent traditions

The object-capability model [22], [54] has been realised in languages (E, Caja [55]), operating systems (Capsicum [56], seL4 [57]), and runtimes (Deno [58]); E and Hardened JavaScript [59] extend it to the network, where reachability is itself ambient authority. CHERI [60] makes every pointer a hardware capability, and is reaching silicon [61], [62]; it would backstop the confined tier at the memory level, and nothing here has run on it. Effect systems make effects typed and explicit --- Koka [63], Effekt [64], and Scala's capture checking [35] at function granularity, Roc's platforms [65] at application granularity --- and Effect [66] brings a requirements channel much like a `with` clause into production TypeScript, though with ambient authority beside it, the host tier at language scale, and no provenance lattice. The BEAM [67] is the closest runtime to the intended one, and durable-execution systems --- Temporal [68], Restate [69] --- validate the journalling the replay claim assumes. Visual automation (n8n [70]) and agent frameworks (LangGraph [71]) already build directed graphs of actions without the typed capabilities or trust propagation that are the subject here.

------------------------------------------------------------------------

## 7. Limitations and open problems

The failure mode of a paper like this one is not a false claim but a true claim read more broadly than it was made.

### 7.1. Construct validity

**The corpus is curated, and counts are not coverage.** 13 of 13 faulty graphs rejected is 100% by construction: a case enters the corpus only once the validator catches it. 9 of the 13 passed the validator until an adversarial review of this paper found them and the checks were changed, so the corpus holds the mistakes someone thought to write down, and nothing bounds the rest. Reason-class pinning keeps the mechanism under test from silently stopping; it says nothing about mistakes absent from the corpus.

**The derivation is only as right as its mapping table.** The comparison catches a binary that drifts from the graph, not a mapping entry that is wrong --- a kind mapped to an interface more permissive than the type intends would produce an agreeing row and an over-granted node. What bounds this is that each entry is one reviewable line, which is an argument, not a check.

**One domain, and the injection result is not benchmarked.** Every canonical graph describes a customer-support pipeline chosen to display the properties under test. §4.4 drives one hand-written message through one graph: a demonstration of the mechanism, not an attack-success rate comparable with published defences. Expressing AgentDojo's environments as graphs is the work that would make the attenuation claim quantitative.

### 7.2. Internal validity

**The per-crossing cost is a differenced quantity, and fragile.** Any systematic cost landing in one of two timings is charged to the boundary, and differencing amplifies any slowdown that lands unevenly on its two terms. Measured in wall-clock time, a contended machine once moved the figure by a decade. The timings are therefore taken in CPU time, which leaves out time spent waiting for a core; but running on a contended core still inflates them, by less. The harness also pins the measurement to a band, re-measures an excursion, and fails the build on a sustained one; the magnitude quoted is interpolated from that pinned run. The supported claim is the magnitude, tens of microseconds, not the figure. Instance pooling is unimplemented, and complex-type serialisation is unmeasured.

### 7.3. External validity

**9 nodes, not hundreds.** Every claim about reviewability is made at that scale. Surveying 152 studies, [72] report roughly 120 nodes as the ceiling for graph-reading tasks inside two minutes, and density rather than node count as what makes a graph unreadable; whether capability-annotated graphs stay sparse by construction is untested. Nor is there evidence that a graph beats queryable text for **comprehending** a large system: production systems executing graphs at that scale --- Dagster [73], Airflow [74] --- are authored in text with the graph as a generated view, and Enso [75], built on bidirectional graph-and-text editing, found its fit in small analyst graphs. The inspector's scope, viewing but not authoring, is the position that evidence supports.

**The confined tier is 5 of 6 path nodes, not the system.** The platform around them runs on the host tier, where the same escapes succeed. The runtime is a single-threaded Python proof of concept, with no differential evaluation, snapshotting, or deployment.

### 7.4. Threats to the security argument

**No soundness result.** Nothing connects well-typed wiring to noninterference. Every security claim here is a claim about **what the implemented checks reject**, not about what a sound type system would guarantee.

**Enforcement stops at the WASM boundary**; a `wasmtime` defect is out of scope, and CHERI is unimplemented.

**The free-text residual is real, and nothing here closes it.** Adversarial text survives in a permitted field on the confined tier (Table 4). What bounds it is the capability scope, not the type and not the sandbox.

**Trust enters only where it is declared.** A value read through a capability --- a knowledge-base row, an HTTP body, a model's reply --- leaves its node at whatever level the node's output declares. Retrieved adversarial content, the indirect injection of [29], is therefore invisible to the lattice unless a node's output type says `Untrusted<_>`, and nothing checks that it does: a graph fetching a feed and handing it to a tool-capable node validates with no `Untrusted` anywhere, and the canonical `FetchContext` hands knowledge-base rows to `GenerateResponse` as clean data. The lattice rejects laundering of what is labelled; labelling what a handle returns is the author's obligation, not the checker's. And the sink rule treats only a tool-scoped model as privileged: labelled untrusted data may still reach a node holding a writable store or an HTTP client, so the topology keeping it from those is authored, not checked.

**Covert channels and distributed authority are out of scope.** A node can encode information in the timing or shape of its legitimate outputs, and one with a network capability can acquire authority the graph does not model. `HTTPClient` makes the second concrete, against this work: an allowlist entry is a *host*, and a host grants everything reachable at it. Anthropic report exactly that failing in production --- allowlisting one API host also permitted uploads to arbitrary accounts --- and conclude that an egress allowlist is better read as a capability grant than as a destination filter [76]. A set-valued scope narrows by inclusion; it does not make what is included finer.

### 7.5. Threats from the method

**The accounting is one instance, run by its designer.** The predictions were enumerated by the predictor after the outcomes were known, and a different granularity would produce a different table --- three partial rows, on exceeding capabilities, ambient authority, and the sole description, rest on one restriction to the confined tier; the freeze guard prevents silent revision of the text but not a generous reading of it --- the editor row shows that failure is live. The artifact and its evaluation were produced by the same AI-driven process, and so risk agreeing for reasons unrelated to the truth of the claim, which is why the harness pins verdicts and reason classes rather than reporting what it finds, and why figures are interpolated rather than transcribed. None of this substitutes for independent replication, which has not occurred. **Not everything was built after the freeze.** A validator running early forms of the analyses of §3.1 predates it, so the static-rejection and trust rows of Table 6 credit analyses that partly existed when the predictions were frozen, and the published vision no longer describes it. The freeze point itself was designated two days after building began, as the last commit without the executable demonstrator; in between, the same document was amended in place with building findings, and the freeze restored the pre-build text as a separate paper. Version control dates the text, not the decision, and the author can rewrite it: a later history rewrite re-identified every commit from 14 July onward, trees unchanged and the pre-build commit untouched. Since the guard now checks the published text, only version history --- which the author can rewrite --- attests the pre-build text.

### 7.6. Open problems that bound these results

**The lattice is chosen for tractability, and no soundness argument exists.** The two-point form has support: W3C Trusted Types [77] is exactly a two-point lattice with a single designated discharge, shipped across browsers, while Filament [78] leaves the lattice to the user. A successor must keep the wiring check's flow relation **transitive**, so a path of well-typed edges is well-typed, and **monotone**, so composition cannot manufacture trust. Compositional noninterference follows from standard results [23] only once the wiring model is shown to meet their conditions. The two-point lattice meets both trivially, which is why it is weak evidence for a richer one, graded or decentralised [79].

**Contracts are partial specifications.** Two bodies can satisfy the same contract and still differ in latency, resource use, or the variant emitted on inputs the contract does not pin, so regeneration can change behaviour with no check failing, and the richer contract language the model wants is undesigned. The generative mode that would fuzz a body against its own precondition is designed and unbuilt.

**User-level authorisation is recorded but neither bound nor typed.** Systems that keep delegation analysable --- Cedar [80], Biscuit [81] --- restrict narrowing to a monotone, enumerable operation, while Zanzibar-style stores [82] put the decision in a live service no artifact describes. A deployment needing such a store must hold the check as a capability in a `with` clause, or the authority decision moves where no validator can see it.

**Composition, state, and fan-in.** Capability narrowing is checked but not enforced: a parent's wider handle reaches the child as it is. An HTTP allowlist, the one handle-held scope that narrows by inclusion, is then the parent's on either tier (a store name must match exactly, and a tool client may not be routed into an inference-only slot); a wider mode or tool set the child's clause omits stays out of reach on the confined tier, whose component has no interface for it, but not on the host tier. Attenuating at the routing point is unimplemented. Routing by position is settled at the runtime, not shown right --- a flat list matched by type is where aliasing ambiguity lives --- and whether named output ports or an aggregation node should replace the checked union convention is open. The graphs are stateless and run a single active path: node-local state, fan-out, and runs reaching several terminals are unaddressed. Where several nodes feed one consumer, arrival order is a scheduling artifact, and the merge must be classified as order-insensitive, needing nothing recorded, or order-sensitive, needing its realised order journalled --- a prerequisite to replay and to differential evaluation [83], whose results hold for declarative operators over deltas and not, as the vision stated it, for nodes whose effects cannot be re-run on a delta.

**Drift is detected, not prevented.** An over-granting component is built and then rejected. Composing unwanted imports away in the WASI-Virt manner [48] would make it unbuildable, and adopting that as defence in depth is unimplemented.

------------------------------------------------------------------------

## 8. Future work

The obvious next experiment is the one the design most depends on. Every node body here but `ParseMessage`'s was written in the ordinary directed loop, and that one was generated uncontrolled and unmeasured, so the claim that implementations are generated against typed signatures and are interchangeable is untested at any useful scale, though the artifact now makes it checkable: a generated body compiled to the confined tier that imports a capability kind its `with` clause does not grant is caught by the derivation before it ships. Whether that happens, how often, and whether the gate is the operative constraint on agent-authored code is what we expect to be most informative. Beyond it lie a typed lattice with a soundness argument, beginning from the conditions of §7.6; fan-in with its merge-order classification, where monotonicity first becomes load-bearing; authoring in the inspector with the validator in the loop; and the AgentDojo evaluation that would make attenuation a measured rate.

------------------------------------------------------------------------

## 9. Conclusion

Architecture models in mainstream use describe; they do not constrain. This paper reports a demonstrator in which one constraint is mechanical: a node's declared capabilities determine the import surface of its compiled artifact, derived from the graph and checked against the binary, so over-granting fails the build. That the components carry no WASI adapter makes the absence of ambient authority a fact about the binary rather than about the host's configuration --- a distinction that sounds identical in prose, names two guarantees, and became visible only after building the tier both ways. It is the point at which an architecture diagram stops being documentation. Beside it, a trust lattice with no upward coercion rejects the laundering graph in which every edge type-checks, pinned so it cannot silently become a type mismatch; crossings cost tens of microseconds and a sub-graph cannot be provisioned authority its parent did not route, because the executor holds no backend to provision from, though on the host tier a body can still reach around the object model.

The design was frozen at its last state before the executable demonstrator was built, and of its 24 predictions 3 are substantiated at this scale, 10 hold only under restrictions it did not state, 4 remain conditional, and 7 were not attempted. The yield was in the two corrections: in each, the vision was right that a property could hold and wrong about what it rested on.

The distance remaining is larger than the distance covered. Nothing here is a soundness result; the corpus measures implementability, not coverage; the injection finding is a demonstration, not a benchmarked rate; prompt injection is attenuated, not eliminated, and the lattice sees only what the graph declares untrusted, not what a capability returns; and the host tier's escapes are a real gap that two tiers make transitional rather than acceptable. What is not settled is whether anyone can build software this way. The machinery for finding out is now in place.

------------------------------------------------------------------------

## 10. References


[1] Y. Lavi, "Architecture as Program: Capability-Injected, Model-Driven Software Development in the Age of AI Agents." Zenodo, Jul. 2026. doi: [10.5281/zenodo.21473361](https://doi.org/10.5281/zenodo.21473361).


[2] JetBrains, "MPS: The Domain-Specific Language Creator." 2025. Available: <https://www.jetbrains.com/mps/>


[3] C. Simonyi, M. Christerson, and S. Clifford, "Intentional Software," in *Proceedings of the 21st ACM SIGPLAN Conference on Object-Oriented Programming, Systems, Languages, and Applications (OOPSLA 2006)*, ACM, 2006, pp. 451--464. doi: [10.1145/1167473.1167511](https://doi.org/10.1145/1167473.1167511).


[4] Object Management Group, "MDA Guide revision 2.0," Object Management Group, ormsc/14-06-01, 2014. Available: <https://www.omg.org/cgi-bin/doc?ormsc/14-06-01>


[5] Anthropic, "Claude Code: An Agentic Coding Tool." 2025. Available: <https://docs.anthropic.com/en/docs/claude-code>


[6] OpenAI, "Codex CLI: Lightweight Coding Agent." 2025. Available: <https://github.com/openai/codex>


[7] Anysphere, "Cursor: The AI Code Editor." 2025. Available: <https://cursor.com>


[8] Codeium, "Windsurf: The Agentic IDE." 2025. Available: <https://windsurf.com>


[9] A. Blinn, X. Li, J. H. Kim, and C. Omar, "Statically Contextualizing Large Language Models with Typed Holes," *Proceedings of the ACM on Programming Languages*, vol. 8, no. OOPSLA2, pp. 468--498, Oct. 2024, doi: [10.1145/3689728](https://doi.org/10.1145/3689728).


[10] Fission AI, "OpenSpec: Spec-Driven Development for AI Coding Assistants." 2025. Available: <https://github.com/Fission-AI/OpenSpec>


[11] GitHub, "Spec Kit: Toolkit for Spec-Driven Development." 2025. Available: <https://github.com/github/spec-kit>


[12] Amazon Web Services, "Kiro: Agentic AI Development from Prototype to Production." 2025. Available: <https://kiro.dev>


[13] C. Elliott and P. Hudak, "Functional reactive animation," in *Proceedings of the second ACM SIGPLAN international conference on Functional programming*, Amsterdam The Netherlands: ACM, Aug. 1997, pp. 263--273. doi: [10.1145/258948.258973](https://doi.org/10.1145/258948.258973).


[14] H. Nilsson, A. Courtney, and J. Peterson, "Functional reactive programming, continued," in *Proceedings of the 2002 ACM SIGPLAN workshop on Haskell (Haskell '02)*, Pittsburgh Pennsylvania: ACM, Oct. 2002, pp. 51--64. doi: [10.1145/581690.581695](https://doi.org/10.1145/581690.581695).


[15] J. Hughes, "Generalising monads to arrows," *Science of Computer Programming*, vol. 37, no. 1--3, pp. 67--111, May 2000, doi: [10.1016/S0167-6423(99)00023-4](https://doi.org/10.1016/S0167-6423(99)00023-4).


[16] E. Czaplicki, "Elm: Concurrent FRP for Functional GUIs," Senior thesis, Harvard University, 2012. Available: <https://elm-lang.org/assets/papers/concurrent-frp.pdf>


[17] A. Staltz, "Cycle.js: A Functional and Reactive JavaScript Framework." 2025. Available: <https://cycle.js.org>


[18] N. Halbwachs, P. Caspi, P. Raymond, and D. Pilaud, "The synchronous data flow programming language LUSTRE," *Proceedings of the IEEE*, vol. 79, no. 9, pp. 1305--1320, 1991, doi: [10.1109/5.97300](https://doi.org/10.1109/5.97300).


[19] G. Berry and G. Gonthier, "The Esterel synchronous programming language: Design, semantics, implementation," *Science of Computer Programming*, vol. 19, no. 2, pp. 87--152, 1992.


[20] National Instruments, "LabVIEW: Systems Engineering Software." 2025. Available: <https://www.ni.com/en/shop/labview.html>


[21] MathWorks, "Simulink: Simulation and Model-Based Design." 2025. Available: <https://www.mathworks.com/products/simulink.html>


[22] M. S. Miller, "Robust Composition: Towards a Unified Approach to Access Control and Concurrency Control," {PhD} {Thesis}, Johns Hopkins University, 2006. Available: <https://www.semanticscholar.org/paper/Robust-composition%3A-towards-a-unified-approach-to-Shapiro-Miller/f59585e6405581fe7d4cad04648d6bd8a587901a>


[23] A. Sabelfeld and A. C. Myers, "Language-based information-flow security," *IEEE Journal on Selected Areas in Communications*, vol. 21, no. 1, pp. 5--19, Jan. 2003, doi: [10.1109/JSAC.2002.806121](https://doi.org/10.1109/JSAC.2002.806121).


[24] D. Stefan, A. Russo, J. C. Mitchell, and D. Mazières, "Flexible dynamic information flow control in Haskell," in *Proceedings of the 4th ACM Symposium on Haskell (Haskell '11)*, ACM, 2011, pp. 95--106. doi: [10.1145/2034675.2034688](https://doi.org/10.1145/2034675.2034688).


[25] M. B. Jones, A. Nadalin, B. Campbell, J. Bradley, and C. Mortimore, "RFC 8693: OAuth 2.0 token exchange." 2020. doi: [10.17487/RFC8693](https://doi.org/10.17487/RFC8693).


[26] B. Meyer, "Applying 'Design by Contract'," *Computer*, vol. 25, no. 10, pp. 40--51, 1992, doi: [10.1109/2.161279](https://doi.org/10.1109/2.161279).


[27] R. B. Findler and M. Felleisen, "Contracts for higher-order functions," in *Proceedings of the 7th ACM SIGPLAN International Conference on Functional Programming (ICFP '02)*, ACM, 2002, pp. 48--59. doi: [10.1145/581478.581484](https://doi.org/10.1145/581478.581484).


[28] Golem Cloud, "Golem cloud: Durable execution for WebAssembly components." 2026. Available: <https://learn.golem.cloud>


[29] K. Greshake, S. Abdelnabi, S. Mishra, C. Endres, T. Holz, and M. Fritz, "Not what you've signed up for: Compromising real-world LLM-integrated applications with indirect prompt injection," in *Proceedings of the 16th ACM Workshop on Artificial Intelligence and Security (AISec '23)*, ACM, 2023, pp. 79--90. doi: [10.1145/3605764.3623985](https://doi.org/10.1145/3605764.3623985).


[30] E. Debenedetti, J. Zhang, M. Balunović, L. Beurer-Kellner, M. Fischer, and F. Tramèr, "AgentDojo: A dynamic environment to evaluate prompt injection attacks and defenses for LLM agents," in *Advances in Neural Information Processing Systems 37 (NeurIPS 2024) Datasets and Benchmarks Track*, 2024. Available: <https://proceedings.neurips.cc/paper_files/paper/2024/hash/97091a5177d8dc64b1da8bf3e1f6fb54-Abstract-Datasets_and_Benchmarks_Track.html>


[31] L. Beurer-Kellner *et al.*, "Design patterns for securing LLM agents against prompt injections." arXiv, 2025. doi: [10.48550/arXiv.2506.08837](https://doi.org/10.48550/arXiv.2506.08837).


[32] E. Debenedetti *et al.*, "Defeating prompt injections by design." arXiv, 2025. doi: [10.48550/arXiv.2503.18813](https://doi.org/10.48550/arXiv.2503.18813).


[33] J. W. Leong, "Instruction self-arbitration is not a trust boundary: Configuration-dependent tool calls and external enforcement in LLM agents." arXiv, 2026. doi: [10.48550/arXiv.2608.28502](https://doi.org/10.48550/arXiv.2608.28502).


[34] M. Odersky, Y. Zhao, Y. Xu, O. Bračevac, and C. N. Pham, "Securing agents with tracked capabilities," in *Proceedings of the ACM Conference on AI and Agentic Systems (CAIS 2026)*, ACM, 2026. doi: [10.1145/3786335.3813127](https://doi.org/10.1145/3786335.3813127).


[35] A. Boruch-Gruszecki, M. Odersky, E. Lee, O. Lhoták, and J. Brachthäuser, "Capturing Types," *ACM Transactions on Programming Languages and Systems*, vol. 45, no. 4, Nov. 2023, doi: [10.1145/3618003](https://doi.org/10.1145/3618003).


[36] T. Zhou, L. D'Antoni, and N. Polikarpova, "Language-based agent control." arXiv, 2026. doi: [10.48550/arXiv.2605.12863](https://doi.org/10.48550/arXiv.2605.12863).


[37] S. Brown, "The C4 Model for Visualising Software Architecture." 2018. Available: <https://c4model.com>


[38] LikeC4, "LikeC4: Architecture as Code with C4 Model and MCP Server." 2025. Available: <https://likec4.dev>


[39] Y. Lavi, "C4 architecture skill: AI-Agent-Friendly Architecture Discovery for Claude Code." 2025. Available: <https://github.com/CodelianceAI/Codeliance-Skills/tree/main/plugins/c4-architecture>


[40] I. Kuz, Y. Liu, I. Gorton, and G. Heiser, "CAmkES: A component model for secure microkernel-based embedded systems," *Journal of Systems and Software*, vol. 80, no. 5, pp. 687--699, 2007, doi: [10.1016/j.jss.2006.08.039](https://doi.org/10.1016/j.jss.2006.08.039).


[41] I. Kuz, G. Klein, C. Lewis, and A. Walker, "[capDL]{.nocase}: A language for describing capability-based systems," in *Proceedings of the first ACM asia-pacific workshop on systems (APSys '10)*, ACM, 2010, pp. 31--36. doi: [10.1145/1851276.1851284](https://doi.org/10.1145/1851276.1851284).


[42] G. Klein, J. Andronick, M. Fernandez, I. Kuz, T. Murray, and G. Heiser, "Formally verified software in the real world," *Communications of the ACM*, vol. 61, no. 10, pp. 68--77, 2018, doi: [10.1145/3230627](https://doi.org/10.1145/3230627).


[43] The Fuchsia Authors, "Fuchsia component framework: Capabilities and build-time route verification." 2026. Available: <https://fuchsia.dev/fuchsia-src/concepts/components/v2/capabilities>


[44] A. Haas *et al.*, "Bringing the web up to speed with WebAssembly," in *Proceedings of the 38th ACM SIGPLAN Conference on Programming Language Design and Implementation*, Barcelona Spain: ACM, Jun. 2017, pp. 185--200. doi: [10.1145/3062341.3062363](https://doi.org/10.1145/3062341.3062363).


[45] W3C WebAssembly Community Group, "WebAssembly Component Model: Typed Inter-Component Interfaces." 2024. Available: <https://github.com/WebAssembly/component-model>


[46] Fermyon, "Spin application manifest reference." 2026. Available: <https://developer.fermyon.com/spin/v3/manifest-reference>


[47] [wasmCloud contributors]{.nocase}, "[wasmCloud]{.nocase}: Declarative WebAssembly orchestration with capability providers." 2026. Available: <https://wasmcloud.com/docs/concepts/>


[48] Bytecode Alliance, "WASI-Virt: Virtual implementations of WASI interfaces for component composition." 2026. Available: <https://github.com/bytecodealliance/WASI-Virt>


[49] Bytecode Alliance, "WAC: WebAssembly composition." 2026. Available: <https://github.com/bytecodealliance/wac>


[50] A. L. McCann, "Certified purity for cognitive workflow executors: From static analysis to cryptographic attestation." arXiv, 2026. doi: [10.48550/arXiv.2605.01037](https://doi.org/10.48550/arXiv.2605.01037).


[51] Microsoft, "Wassette: A security-oriented runtime that runs WebAssembly components via MCP." 2026. Available: <https://github.com/microsoft/wassette>


[52] WebAssembly WASI Subgroup, "WASI 0.3.0." 2026. Available: <https://github.com/WebAssembly/WASI/releases/tag/v0.3.0>


[53] WebAssembly WASI Subgroup, "WASI Roadmap." 2026. Available: <https://wasi.dev/roadmap>


[54] M. S. Miller and J. S. Shapiro, "Paradigm Regained: Abstraction Mechanisms for Access Control," in *Advances in Computing Science -- ASIAN 2003: Programming Languages and Distributed Computation*, vol. 2896, G. Goos, J. Hartmanis, J. Van Leeuwen, and V. A. Saraswat, Eds., Berlin, Heidelberg: Springer Berlin Heidelberg, 2003, pp. 224--242. doi: [10.1007/978-3-540-40965-6_15](https://doi.org/10.1007/978-3-540-40965-6_15).


[55] Google, "Google Caja: A Source-to-Source Translator for Securing JavaScript-based Web Content." 2012. Available: <https://developers.google.com/caja>


[56] R. N. M. Watson, J. Anderson, B. Laurie, and K. Kennaway, "Capsicum: Practical Capabilities for UNIX," in *Proceedings of the 19th USENIX Security Symposium (USENIX Security 2010)*, 2010. Available: <https://www.usenix.org/conference/usenixsecurity10/capsicum-practical-capabilities-unix>


[57] G. Klein *et al.*, "[seL4]{.nocase}: Formal Verification of an Operating-System Kernel," in *Proceedings of the ACM SIGOPS 22nd symposium on Operating systems principles*, Big Sky Montana USA: ACM, Oct. 2009, pp. 207--220. doi: [10.1145/1629575.1629596](https://doi.org/10.1145/1629575.1629596).


[58] Deno Land, "Deno: The Open-Source JavaScript Runtime for the Modern Web." 2025. Available: <https://deno.com>


[59] Agoric, "Hardened JavaScript (SES --- Secure EcmaScript)." 2023. Available: <https://github.com/endojs/endo>


[60] R. N. M. Watson *et al.*, "CHERI: A Hybrid Capability-System Architecture for Scalable Software Compartmentalization," in *2015 IEEE Symposium on Security and Privacy*, San Jose, CA: IEEE, May 2015, pp. 20--37. doi: [10.1109/SP.2015.9](https://doi.org/10.1109/SP.2015.9).


[61] SCI Semiconductor, "SCI Semiconductor Announces First Silicon of Cybersecure MCU, ICENI." Mar. 2026. Available: <https://www.scisemi.com/company/press-release-iceni-first-commercial-cheri/>


[62] S. Amar *et al.*, "CHERIoT: Complete Memory Safety for Embedded Devices," in *56th Annual IEEE/ACM International Symposium on Microarchitecture*, Toronto ON Canada: ACM, Oct. 2023, pp. 641--653. doi: [10.1145/3613424.3614266](https://doi.org/10.1145/3613424.3614266).


[63] D. Leijen, "Type directed compilation of row-typed algebraic effects," in *Proceedings of the 44th ACM SIGPLAN Symposium on Principles of Programming Languages*, Paris France: ACM, Jan. 2017, pp. 486--499. doi: [10.1145/3009837.3009872](https://doi.org/10.1145/3009837.3009872).


[64] J. I. Brachthäuser, P. Schuster, and K. Ostermann, "Effects as capabilities: Effect handlers and lightweight effect polymorphism," *Proceedings of the ACM on Programming Languages*, vol. 4, no. OOPSLA, pp. 126:1--126:30, Nov. 2020, doi: [10.1145/3428194](https://doi.org/10.1145/3428194).


[65] R. Feldman, "Roc: A Fast, Friendly, Functional Language." 2025. Available: <https://www.roc-lang.org>


[66] Effect-TS contributors, "Effect: A TypeScript library for building production-grade applications." 2026. Available: <https://effect.website>


[67] J. Armstrong, "Making Reliable Distributed Systems in the Presence of Software Errors," {PhD} {Thesis}, KTH Royal Institute of Technology, 2003. Available: <https://www.semanticscholar.org/paper/Making-reliable-distributed-systems-in-the-presence-Armstrong/2048676806baee4c27934153ae7aa22f17094cec>


[68] Temporal Technologies, "Temporal: Durable Execution Platform." 2025. Available: <https://temporal.io>


[69] Restate, "Restate: Durable Execution for Distributed Applications." 2025. Available: <https://restate.dev>


[70] [n8n]{.nocase}, "n8n: Fair-Code Workflow Automation Platform with Native AI Capabilities." 2025. Available: <https://n8n.io>


[71] LangChain, "LangGraph: Low-Level Orchestration Framework for Building Stateful Agents." 2025. Available: <https://www.langchain.com/langgraph>


[72] V. Yoghourdjian *et al.*, "Exploring the limits of complexity: A survey of empirical studies on graph visualisation," *Visual Informatics*, vol. 2, no. 4, pp. 264--282, 2018, doi: [10.1016/j.visinf.2018.12.006](https://doi.org/10.1016/j.visinf.2018.12.006).


[73] Dagster Labs, "Dagster Documentation: Asset Definitions." 2026. Available: <https://docs.dagster.io/guides/build/assets>


[74] Apache Software Foundation, "Apache Airflow Documentation: DAGs." 2026. Available: <https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dags.html>


[75] Enso Labs, "Enso: Hybrid Visual and Textual Functional Programming." 2026. Available: <https://ensoanalytics.com>


[76] M. McGuinness, M. Grace, J. De Jonghe, J. Eaton, and A. Ribbink, "How we contain Claude across products." Anthropic, May 2026. Available: <https://www.anthropic.com/engineering/how-we-contain-claude>


[77] W3C Web Application Security Working Group, "Trusted types." 2026. Available: <https://w3c.github.io/trusted-types/dist/spec/>


[78] J. C. Ching, Q. Zhou, and D. Zhang, "Filament: Denning-style information flow control for Rust." arXiv, 2026. doi: [10.48550/arXiv.2604.14357](https://doi.org/10.48550/arXiv.2604.14357).


[79] A. C. Myers and B. Liskov, "A decentralized model for information flow control," *ACM SIGOPS Operating Systems Review*, vol. 31, no. 5, pp. 129--142, Dec. 1997, doi: [10.1145/269005.266669](https://doi.org/10.1145/269005.266669).


[80] J. W. Cutler *et al.*, "Cedar: A New Language for Expressive, Fast, Safe, and Analyzable Authorization," in *Proceedings of the ACM on Programming Languages*, 2024. doi: [10.1145/3649835](https://doi.org/10.1145/3649835).


[81] Biscuit contributors, "Biscuit authorization: specifications." 2026. Available: <https://doc.biscuitsec.org/reference/specifications.html>


[82] R. Pang *et al.*, "Zanzibar: Google's Consistent, Global Authorization System," in *Proceedings of the 2019 USENIX Annual Technical Conference (USENIX ATC 2019)*, USENIX Association, 2019. Available: <https://www.usenix.org/conference/atc19/presentation/pang>


[83] M. Budiu, T. Chajed, F. McSherry, L. Ryzhyk, and V. Tannen, "DBSP: Automatic Incremental View Maintenance for Rich Query Languages," *Proceedings of the VLDB Endowment*, vol. 16, no. 7, pp. 1601--1614, Mar. 2023, doi: [10.14778/3587136.3587137](https://doi.org/10.14778/3587136.3587137).
