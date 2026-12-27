# State what is sent

**Status: proposed, not approved, 27 December 2026.** `measure-change-review` waits for it at its group 2.

## Why

A graph says which node may send, and cannot say what it sends. Measured at `7d30f00c`:

- **The gap is filled by hand, in Lean.** `proofs/lean/nodes.json` holds 36 hand-written clauses over 17 nodes. 12 of them, on 11 nodes, say what is sent, and 10 of those say
  only "exactly these calls, in this order, from these fields and fixed words".
- **Nothing holds the prose of such a clause to its Lean.** The generator took `out.2.2 = out.2.2` under prose that promised one decided message
  (`measure-change-review`, task 1.1).
- **What the language does say of it is weak.** `sent.text == in0.text` holds of a node that sends nothing. Fixed text, joined text and a count are refused.
- **The proof stops at the core.** A shell with two names swapped told a customer the wrong topic; the core was unchanged, and every contract held on 60 cases.

Smaller faults were found in the same review of the language:

- A contract may compare a field with a value it cannot have: `title >= 3`, of a string, validates.
- The run-time check says null is not equal to null. The Lean of `UpdateScheduledTransaction` says that it is.
- A path may be written with or without its side: `kept == true` stands beside `out.id == in0.item.id` in one node.
- A need that must be guaranteed is written twice, word for word. All three needs in the live graphs are already implied; two are listed.
- `present(f)` is true of every declared field, so its two uses say nothing.

It comes now because `measure-change-review` is about to measure this language, which should not change halfway.

## What Changes

- **A node states `sends`**: the exact list of outward calls it makes, in order, with each argument written as a template over its input and output.
- **A text table over an enum** gives one fixed text for each value, and is refused if a value is missing.
- **The Lean and the prose of what is sent are both generated** from `sends`, and the same line is checked in the run, outside the shell.
- **BREAKING:** `sent.f == in0.g` and `present(f)` leave the language.
- **BREAKING:** every path starts with `out`, `inN` or `it`.
- **BREAKING:** two absent values are equal.
- A literal must fit the type of the field it is compared with.
- Every need must be implied by earlier promises, so the `guaranteed` property goes. Removing or loosening a need always stops the build.
- **One live language.** The old evaluator is copied once beside the graphs as published, for closed work only. No graph carries a version.
- **Closed work is not checked again while its own files are unchanged** (the author, 27 December 2026).

## Not in this change

- `it.url in in0.urls`. It is cheap, and no measured defect needs it.
- `out` stated to be the service's own answer, and limits on calls stated in the graph.
- Conditions, loops or formatting in a template. `PublishDigest`'s page stays a hand-written clause.
- Computed values, such as how a ticket's number is made, and text that a model composes.
- A solver, arithmetic, or relations between two lists.
- Any change to wiring, types or grants of a live graph, to a published paper, or to a closed entry's data.
- A model call.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `contract-composition`: `sends`, text tables, typed literals, rooted paths and one equality are added; the `sent` atom is removed.
- `graph-obligations`: every need is guaranteed; closed work keeps its own evaluator and is not rechecked when unchanged.

## Impact

- `poc/contracts.py`, `scripts/contract_composition.py`, `scripts/graph_obligations.py`, `scripts/graph_validator.py`, `poc/statements.py`, `poc/obligations.py`, `poc/runtime.py`,
  `poc/effects.py`, `graphs/schema.json`, `graphs/records/records.json`.
- The three graphs under obligation: their contract lines only. `proofs/overlay.json`, `proofs/lean/nodes.json`, `proofs/lean/Hosts.lean` and the proofs of the nodes they touch.
- Closed tools change one import: `vocabulary`, `adjudicate`, `authoring_judge`, `generation/check`, `generation/subjects`, `agentdojo/library`, `architect/valueflow`.
- `measure-change-review`: its task 2.2a is answered by `sends`, and both views show the text tables.
