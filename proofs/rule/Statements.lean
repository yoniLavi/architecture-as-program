/-
The rule by which `scripts/deciding.py` says which nodes' code has to be read, on a small model
of a graph (say-which-code-to-read, task 3.5; design D4, D7 and D8; and
shorten-lists-by-two-statements, D3 and D5).

What is shown (`SameReaches`): take two runs of one graph whose code is the same on every listed
node and may be anything at all on the others. As far as neither has stopped, everything that the
list was asked about is the same in both: each value, and whether the node that sends it ran. If
time runs out, the two must agree on where; a stated default then goes on.

What it does not cover:
- the Python. That `deciding.py` applies this rule is tested (`tests/test_deciding.py`) and not
  proved, and so is that the runtime checks a contract before a value goes on, gives a node only
  what it says it uses, and compares an output with what was answered;
- a store kept between runs, a graph in a graph, a node run for each item, a merge, and a
  contract with a text that has holes. The checker treats each by a rule of its own;
- what a model or a service answers. Code here is a function of what the node is given, so a
  listed node is taken to be answered alike in both runs. A node held to hand on an answer is
  answered by one service in both, which goes by the question and by what was written before.
  That holds only of one call whose question is stated in full. Any other line about an answer is
  no such promise here, which is how the checker takes it;
- a node that itself changes what it then asks about. Here every write comes from an earlier node.
  The checker keeps such a node on the list, since its code picks the order of the two;
- a bind, and what a handle's refusal tells. The checker asks what decides the value it goes by;
- a field below a field, and the mark `Untrusted`;
- code that gets past its handles.

It imports nothing.
-/
namespace Statements

/-- Values are numbers here. A place is a field of a node's output, and the nodes are numbered in
the order they run. Which way a node goes is a field like another. -/
abbrev Val := Nat
abbrev Place := Nat × Nat

/-- What a contract, or a default, says that a field is: a literal, or what stands at a place. -/
inductive Source where
  | lit (v : Val)
  | of (p : Place)

structure Graph where
  /-- What a node is given. -/
  inputs : Nat → List Place
  /-- Which of that it says it uses. Its code finds a blank in place of the others. -/
  used : Nat → Place → Bool
  /-- It runs if each of these places holds the value beside it: the branches that lead to it. -/
  when : Nat → List (Place × Val)
  /-- What its contract fixes each field to, if it does. -/
  fixed : Nat → Nat → Option Source
  /-- Whether its contract says that a field is what its one call answered. -/
  got : Nat → Nat → Bool
  /-- What the graph states that the call asks with. -/
  asks : Nat → List Place
  /-- All that may have been written to the service before, by any node. -/
  written : Nat → List Place
  /-- What goes on in its place when its time is spent, if that is stated. -/
  default : Nat → Option (Nat → Source)

/-- A node's code: any function from what it is given to its fields. -/
abbrev Code := Nat → List (Option Val) → Nat → Val

/-- A service: what it answers a node goes by what was written to it before, and the question. -/
abbrev Service := Nat → List (Option Val) → List (Option Val) → Val

/-- What stood at each place in one run, and nothing at a node that did not run. -/
abbrev Run := Nat → Nat → Option Val

def worth (r : Run) : Source → Option Val
  | .lit v => some v
  | .of p => r p.1 p.2

def seen (r : Run) (ps : List Place) : List (Option Val) :=
  ps.map fun p => r p.1 p.2

/-- What a node's code is given: a blank for what it does not say it uses. -/
def given (g : Graph) (r : Run) (i : Nat) : List (Option Val) :=
  (g.inputs i).map fun p => if g.used i p then r p.1 p.2 else none

def Goes (g : Graph) (r : Run) (i : Nat) : Prop :=
  ∀ c ∈ g.when i, r c.1.1 c.1.2 = some c.2

/-- Node `i` was run as the runtime runs it: not at all, or by its code and then held to its
contract, or, where it was late, by its default. A run that stops at `i` has no such step. -/
structure Step (g : Graph) (serve : Service) (code : Code) (late : Nat → Bool) (r : Run) (i : Nat) : Prop where
  idle : ¬ Goes g r i → ∀ k, r i k = none
  made : Goes g r i → late i = false →
    ∀ k, r i k = some (code i (given g r i) k)
  held : Goes g r i → late i = false → ∀ k s, g.fixed i k = some s → r i k = worth r s
  answered : Goes g r i → late i = false → ∀ k, g.got i k = true →
    r i k = some (serve i (seen r (g.written i)) (seen r (g.asks i)))
  spent : Goes g r i → late i = true → ∃ d, g.default i = some d ∧ ∀ k, r i k = worth r (d k)

/-- Everything a node speaks of comes before it. -/
structure Ordered (g : Graph) : Prop where
  inputs : ∀ i, ∀ p ∈ g.inputs i, p.1 < i
  when : ∀ i, ∀ c ∈ g.when i, c.1.1 < i
  fixed : ∀ i k p, g.fixed i k = some (.of p) → p.1 < i
  asks : ∀ i, ∀ p ∈ g.asks i, p.1 < i
  written : ∀ i, ∀ p ∈ g.written i, p.1 < i
  default : ∀ i d k p, g.default i = some d → d k = .of p → p.1 < i

/-- The rule. `asked` are the places whose value matters, and `listed` the nodes to read. -/
structure Closed (g : Graph) (asked : Nat → Nat → Prop) (listed : Nat → Prop) : Prop where
  /-- Whether the node runs is asked too. -/
  when : ∀ i k, asked i k → ∀ c ∈ g.when i, asked c.1.1 c.1.2
  /-- An equality hands the question on. -/
  fixed : ∀ i k p, asked i k → g.fixed i k = some (.of p) → asked p.1 p.2
  /-- An answer hands it on to the question, -/
  asks : ∀ i k, asked i k → g.got i k = true → ∀ p ∈ g.asks i, asked p.1 p.2
  /-- and to all that was written to the service before. -/
  written : ∀ i k, asked i k → g.got i k = true → ∀ p ∈ g.written i, asked p.1 p.2
  /-- What nothing fixes, the node decides. -/
  free : ∀ i k, asked i k → g.fixed i k = none → g.got i k = false → listed i
  /-- Then everything that it uses is asked about. -/
  inputs : ∀ i, listed i → ∀ p ∈ g.inputs i, g.used i p = true → asked p.1 p.2
  /-- A default may go on instead. -/
  default : ∀ i k d p, asked i k → g.default i = some d → d k = .of p → asked p.1 p.2

/-- The claim: what was asked about is the same in both runs, as far as neither has stopped. -/
def SameReaches : Prop :=
  ∀ {g : Graph}, Ordered g →
  ∀ {asked : Nat → Nat → Prop} {listed : Nat → Prop}, Closed g asked listed →
  ∀ {serve : Service} {code code' : Code}, (∀ i, listed i → code i = code' i) →
  ∀ {late late' : Nat → Bool}, (∀ i k, asked i k → late i = late' i) →
  ∀ {r r' : Run} {stop stop' : Nat},
    (∀ i, i < stop → Step g serve code late r i) →
    (∀ i, i < stop' → Step g serve code' late' r' i) →
    ∀ i, i < stop → i < stop' → ∀ k, asked i k → r i k = r' i k

/-! ## That it says something

Three nodes. Node 0 is given nothing and chooses. Node 1 hands field 0 on by its contract and is
free in field 1. Node 2 sends field 0 of node 1, if field 1 of node 0 is 7. The list for what node
2 sends is node 0 alone. -/

def small : Graph where
  inputs := fun | 1 => [(0, 0)] | 2 => [(1, 0), (1, 1)] | _ => []
  when := fun | 2 => [((0, 1), 7)] | _ => []
  fixed := fun | 1, 0 => some (.of (0, 0)) | 2, 0 => some (.of (1, 0)) | _, _ => none
  used := fun _ _ => true
  got := fun _ _ => false
  asks := fun _ => []
  written := fun _ => []
  default := fun _ => none

def asked : Nat → Nat → Prop := fun i k => (i = 0 ∧ k ≤ 1) ∨ (i = 1 ∧ k = 0) ∨ (i = 2 ∧ k = 0)

/-- The rule gives node 0 alone. -/
def SmallClosed : Prop := Closed small asked (· = 0)

/-- With no contract to hold node 1, its code changes what node 2 sends: two runs, each made by
its own code, that differ in the code of node 1 alone and then at node 2. So the claim rests on
`held`. (Until 31 December 2026 this asked only that node 0 have the same code in both, which two
runs with another code at node 2 also meet: `add-paper-5`, 5.1.) -/
def WithoutTheContract : Prop :=
  ∃ (g : Graph) (code code' : Code) (r r' : Run),
    (∀ i, Step g (fun _ _ _ => 0) code (fun _ => false) r i) ∧
    (∀ i, Step g (fun _ _ _ => 0) code' (fun _ => false) r' i) ∧
    (∀ i, i ≠ 1 → code i = code' i) ∧ g.fixed 1 0 = none ∧ r 2 0 ≠ r' 2 0

/-- Two nodes, of which node 1 uses what node 0 gives. If nobody asks about that, the claim is
false: the runs differ in the code of node 0 alone, and then in what node 1 gives, which no
contract fixes. So `inputs` cannot ask for less. -/
def WithoutWhatIsUsed : Prop :=
  ∃ (g : Graph) (code code' : Code) (r r' : Run),
    (∀ i, Step g (fun _ _ _ => 0) code (fun _ => false) r i) ∧
    (∀ i, Step g (fun _ _ _ => 0) code' (fun _ => false) r' i) ∧
    (∀ i, i ≠ 0 → code i = code' i) ∧ (0, 0) ∈ g.inputs 1 ∧ g.used 1 (0, 0) = true ∧
    g.fixed 1 0 = none ∧ g.got 1 0 = false ∧ r 1 0 ≠ r' 1 0

/-- The same graph, where node 1 says that it does not use it: then the rule lists node 1 alone,
and node 0 is asked about nowhere. -/
def aside : Graph where
  inputs := fun | 1 => [(0, 0)] | _ => []
  used := fun _ _ => false
  when := fun _ => []
  fixed := fun _ _ => none
  got := fun _ _ => false
  asks := fun _ => []
  written := fun _ => []
  default := fun _ => none

def AsideClosed : Prop := Closed aside (fun i _ => i = 1) (· = 1)

/-- Node 0 writes to a service, and node 1 is held to hand on what the service then answers a
question that is fixed. Node 1 gives another answer where node 0 wrote something else, and its own
code has no part in it. So `written` cannot be left out. -/
def WithoutWhoWrote : Prop :=
  ∃ (g : Graph) (serve : Service) (code code' : Code) (r r' : Run),
    (∀ i, Step g serve code (fun _ => false) r i) ∧
    (∀ i, Step g serve code' (fun _ => false) r' i) ∧
    g.got 1 0 = true ∧ g.asks 1 = [] ∧ g.written 1 = [(0, 0)] ∧ r 1 0 ≠ r' 1 0

end Statements
