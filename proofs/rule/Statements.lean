/-
The rule by which `scripts/deciding.py` says which nodes' code has to be read, on a small model
of a graph (say-which-code-to-read, task 3.5; design D4, D7 and D8).

What is shown (`SameReaches`): take two runs of one graph whose code is the same on every listed
node and may be anything at all on the others. As far as neither has stopped, everything that the
list was asked about is the same in both: each value, and whether the node that sends it ran. If
time runs out, the two must agree on where; a stated default then goes on.

What it does not cover:
- the Python. That `deciding.py` applies this rule is tested (`tests/test_deciding.py`) and not
  proved, and so is that the runtime checks a contract before a value goes on;
- a store kept between runs, a graph in a graph, a node run for each item, a merge, and a
  contract with a text that has holes. The checker treats each by a rule of its own;
- what a model or a service answers. Code here is a function of what the node is given, so a
  listed node is taken to be answered alike in both runs;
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
  /-- It runs if each of these places holds the value beside it: the branches that lead to it. -/
  when : Nat → List (Place × Val)
  /-- What its contract fixes each field to, if it does. -/
  fixed : Nat → Nat → Option Source
  /-- What goes on in its place when its time is spent, if that is stated. -/
  default : Nat → Option (Nat → Source)

/-- A node's code: any function from what it is given to its fields. -/
abbrev Code := Nat → List (Option Val) → Nat → Val

/-- What stood at each place in one run, and nothing at a node that did not run. -/
abbrev Run := Nat → Nat → Option Val

def worth (r : Run) : Source → Option Val
  | .lit v => some v
  | .of p => r p.1 p.2

def Goes (g : Graph) (r : Run) (i : Nat) : Prop :=
  ∀ c ∈ g.when i, r c.1.1 c.1.2 = some c.2

/-- Node `i` was run as the runtime runs it: not at all, or by its code and then held to its
contract, or, where it was late, by its default. A run that stops at `i` has no such step. -/
structure Step (g : Graph) (code : Code) (late : Nat → Bool) (r : Run) (i : Nat) : Prop where
  idle : ¬ Goes g r i → ∀ k, r i k = none
  made : Goes g r i → late i = false →
    ∀ k, r i k = some (code i ((g.inputs i).map fun p => r p.1 p.2) k)
  held : Goes g r i → late i = false → ∀ k s, g.fixed i k = some s → r i k = worth r s
  spent : Goes g r i → late i = true → ∃ d, g.default i = some d ∧ ∀ k, r i k = worth r (d k)

/-- Everything a node speaks of comes before it. -/
structure Ordered (g : Graph) : Prop where
  inputs : ∀ i, ∀ p ∈ g.inputs i, p.1 < i
  when : ∀ i, ∀ c ∈ g.when i, c.1.1 < i
  fixed : ∀ i k p, g.fixed i k = some (.of p) → p.1 < i
  default : ∀ i d k p, g.default i = some d → d k = .of p → p.1 < i

/-- The rule. `asked` are the places whose value matters, and `listed` the nodes to read. -/
structure Closed (g : Graph) (asked : Nat → Nat → Prop) (listed : Nat → Prop) : Prop where
  /-- Whether the node runs is asked too. -/
  when : ∀ i k, asked i k → ∀ c ∈ g.when i, asked c.1.1 c.1.2
  /-- An equality hands the question on. -/
  fixed : ∀ i k p, asked i k → g.fixed i k = some (.of p) → asked p.1 p.2
  /-- What nothing fixes, the node decides. -/
  free : ∀ i k, asked i k → g.fixed i k = none → listed i
  /-- Then everything it is given is asked about. -/
  inputs : ∀ i, listed i → ∀ p ∈ g.inputs i, asked p.1 p.2
  /-- A default may go on instead. -/
  default : ∀ i k d p, asked i k → g.default i = some d → d k = .of p → asked p.1 p.2

/-- The claim: what was asked about is the same in both runs, as far as neither has stopped. -/
def SameReaches : Prop :=
  ∀ {g : Graph}, Ordered g →
  ∀ {asked : Nat → Nat → Prop} {listed : Nat → Prop}, Closed g asked listed →
  ∀ {code code' : Code}, (∀ i, listed i → code i = code' i) →
  ∀ {late late' : Nat → Bool}, (∀ i k, asked i k → late i = late' i) →
  ∀ {r r' : Run} {stop stop' : Nat},
    (∀ i, i < stop → Step g code late r i) →
    (∀ i, i < stop' → Step g code' late' r' i) →
    ∀ i, i < stop → i < stop' → ∀ k, asked i k → r i k = r' i k

/-! ## That it says something

Three nodes. Node 0 is given nothing and chooses. Node 1 hands field 0 on by its contract and is
free in field 1. Node 2 sends field 0 of node 1, if field 1 of node 0 is 7. The list for what node
2 sends is node 0 alone. -/

def small : Graph where
  inputs := fun | 1 => [(0, 0)] | 2 => [(1, 0), (1, 1)] | _ => []
  when := fun | 2 => [((0, 1), 7)] | _ => []
  fixed := fun | 1, 0 => some (.of (0, 0)) | 2, 0 => some (.of (1, 0)) | _, _ => none
  default := fun _ => none

def asked : Nat → Nat → Prop := fun i k => (i = 0 ∧ k ≤ 1) ∨ (i = 1 ∧ k = 0) ∨ (i = 2 ∧ k = 0)

/-- The rule gives node 0 alone. -/
def SmallClosed : Prop := Closed small asked (· = 0)

/-- With no contract to hold node 1, its code changes what node 2 sends: two runs, each made by
its own code, that agree on node 0 and differ at node 2. So the claim rests on `held`. -/
def WithoutTheContract : Prop :=
  ∃ (g : Graph) (code code' : Code) (r r' : Run),
    (∀ i, Step g code (fun _ => false) r i) ∧ (∀ i, Step g code' (fun _ => false) r' i) ∧
    code 0 = code' 0 ∧ g.fixed 1 0 = none ∧ r 2 0 ≠ r' 2 0

end Statements
