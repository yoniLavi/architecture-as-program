## ADDED Requirements

### Requirement: The gate owns every proved node's statement
For each proved node, the gate SHALL generate the theorem statement and its prose from the graph as overlaid (contract, capability clause, call budget), conjoin any pinned supplement for what the graph cannot state, and pin both by hash; a proof SHALL be accepted only against that pinned statement, and each clause SHALL say whether it is from the graph or the supplement.

#### Scenario: A contract changes
- **WHEN** a node's `ensures` is edited in the graph, or in the proof overlay
- **THEN** its generated statement and prose change, and the old proof is refused until it is redone

#### Scenario: The generator is checked
- **WHEN** a statement is generated for a proved node
- **THEN** a test proves it equal, by `rfl`, to a statement written independently of the generator

#### Scenario: A clause the graph cannot state
- **WHEN** a node's statement includes a supplement clause
- **THEN** its receipt labels that clause "added at the gate", apart from the clauses generated from the graph

### Requirement: The gate checks the compiled environment, not printed output
The gate SHALL build the proof from an empty build directory, in a sandbox with no network and no writes outside it, SHALL confirm the compiled statements are unchanged after the build, and SHALL audit in a separate process that never elaborates the proof file.

#### Scenario: A proof file redefines the axiom report
- **WHEN** a proof file uses `macro_rules` to make `#print axioms` print a clean list over `sorry` proofs
- **THEN** the gate refuses it, naming `sorryAx`

#### Scenario: A proof file writes outside the build
- **WHEN** a proof file's `#eval` writes a file into the repository during the build
- **THEN** the write is denied and the gate refuses the proof

#### Scenario: A stale build output
- **WHEN** a build output from an earlier run is left where the proof would be built
- **THEN** the gate does not reuse it, and judges the proof as built afresh

#### Scenario: A theorem of the wrong type
- **WHEN** the named theorem proves `True` instead of the pinned statement
- **THEN** the gate refuses it

### Requirement: A proved node's effects carry what its scope constrains
A proved core's effect log SHALL carry the value its capability scope constrains (a lookup's tool, a payment's payee), and its generated statement SHALL state that every effect lies within the granted scope.

#### Scenario: The tool-loop node
- **WHEN** GenerateResponse's statement is generated
- **THEN** it states that every lookup's tool is the granted one, for every model reply

### Requirement: A proved call bound narrows the declared budget
Where a node's proved call bound is smaller than its declared `Calls` budget, the runtime SHALL meter it at the proved bound; a proof SHALL never widen a declared budget.

#### Scenario: A proved bound below the declared budget
- **WHEN** a node declares `Calls<'5'>` and its proof bounds it at 3
- **THEN** the node runs under a meter of 3

### Requirement: A proof never removes a run-time check
A proved node SHALL keep every run-time check it would have without the proof: its `requires`, its `ensures`, its budget meters and its scope checks. A check that fails on a proved property, including a meter narrowed to a proved bound, SHALL be reported as a trusted-base fault, apart from an ordinary contract failure.

#### Scenario: A proved property fails at run time
- **WHEN** a node's `ensures` is proved and its run-time check of that `ensures` fails
- **THEN** the run fails, and the effect log classes the failure as a trusted-base fault naming the node and its proof

### Requirement: A stale proof fails the build
`make build` SHALL fail when a committed proof's statement hash differs from the statement generated from the current graph. Running the prover itself SHALL be opt-in (`make proofs`).

#### Scenario: A contract edited after its proof
- **WHEN** a proved node's contract is edited and `make build` runs without `make proofs`
- **THEN** the build fails, naming the node whose proof is stale

### Requirement: A developer's core is gated whole and runs as proved
A developer agent SHALL be given its node's statement, the core crate with every node's section reduced to its types and traits, its own keeping the entry signature, and the shared lemmas, and never a shipped core or proof. It SHALL return a core and a proof. The component that runs SHALL be its node's fixed shell linking that exact core, so the code proved is the code that runs. A refusal SHALL return as its stage and reason; a harness fault SHALL stop the run.

#### Scenario: A good core and proof are accepted
- **WHEN** a stand-in developer returns the shipped core and the committed proof
- **THEN** the shell builds, its imports equal the clause's, the contract holds, and the proof gate accepts

#### Scenario: A widening core is refused
- **WHEN** a core imports an interface its node was not granted, or widens its host trait
- **THEN** the shell cannot be built or made a component, and the trial is told why

#### Scenario: An unproved core is refused by the proof
- **WHEN** a core changes behaviour its contract does not state, with a proof of the old core, or a proof uses `sorry`
- **THEN** the Rust stages pass where the contract is silent, and the proof gate refuses with Lean's error, free of absolute paths

#### Scenario: A core that could run otherwise than proved is refused
- **WHEN** a core uses `cfg`, an environment read, a file include, `extern`, `unsafe` or a link attribute, or a proof defines syntax or calls Lean's own API
- **THEN** the splice stage refuses it before anything builds, since Charon translates the core for the host and the shell builds it for wasm32, and a build-time read would hand a file back in a refusal

#### Scenario: The brief contains no answer
- **WHEN** any target's brief is checked against every shipped core and proof
- **THEN** no run of twelve tokens of an answer appears in it outside the material shared by design (`poc/withheld.py`)

#### Scenario: A harness fault is not charged to the developer
- **WHEN** the contract checker prints no verdict, the host runs out of memory, a crate is not cached offline, or the proof gate refuses for its environment
- **THEN** the trial stops with a harness fault and no refusal reaches the developer

#### Scenario: A budget is checked apart from the contract
- **WHEN** the node declares a store budget, or a trial is given one, and the body exceeds it on its contract's inputs
- **THEN** the refusal's stage is `budget`, not `contract`
