# Design

## Context

Contracts are parsed by regular expressions in three modules (`poc/contracts.py`, `scripts/contract_composition.py`, `poc/statements.py`), evaluated in the run, compared across edges without a solver, and
rendered to Lean and prose. Nothing here changes that bar: stdlib only, no solver.

## Goals / Non-Goals

**Goals:** the graph says exactly what a node sends; each thing has one way to be said and one meaning in the evaluator, the validator, the Lean and the prose; the old language leaves the live code.

**Non-Goals:** a template that computes; a claim that a stated message is the right one; new results about closed work.

## Decisions

### D1. `sends` is the whole list

```json
{"name": "ConfirmEscalation",
 "sends": [{"send": {"text": "A person on our team has your question. Your ticket is {in0.ticket_id}.{EscalationTopic(in0.intent)}"}}]}
{"name": "RecordSeen",
 "sends": [{"each": "in0.considered", "put": {"key": "{it}", "value": "{in0.date}"}}]}
{"name": "EscalateToHuman",
 "sends": [{"emit": {"event": "{out.ticket_id}: {in0.reason}"}}]}
```

*If the node returns, the outward calls it attempted are exactly these, in this order.*

| Case | Meaning |
|---|---|
| `"sends": []` | It sends nothing |
| `each` over an empty list | No calls |
| An argument that is one hole and nothing else | The value itself, of any type, compared by D3's equality |
| A hole inside text | Must be a string or a table lookup. An enum, number or optional field is refused when the graph is validated |
| `"*"` | The argument is not stated, and the report says so |
| No `sends` on a node that acts outside | A hand-written clause must say it, as today, or the node is exempt |

Fetches count as calls here, though they are not writes. Braces in fixed text are doubled.

*Why not two new atoms, a count and a joined text?* They would be a second way to say part of this, and would leave order and a node with several calls unsaid.

**It must be true that a call is logged once.** On the host tier a facade's call to the handle inside it can be logged as well. "Every write" did not mind; "exactly" does. The log is mended first (task 2.1).

### D2. The words of an enum are a table beside it

```json
"texts": {"EscalationTopic": {"of": "Intent",
  "billing_question": " It is about billing.",
  "technical_support": " It is about a technical problem.",
  "account_change": " It is about a change to your account.",
  "general_inquiry": " It is a general question.",
  "unknown": ""}}
```

It lives in `graphs/records/records.json`. Every value of the enum must appear, and no other. A new intent then stops the build until someone words it.

- *Texts as the enum's own values:* rewording a message would change the type, the component's interface and what the classifier is asked, and two messages could not word one intent differently.
- *A second enum of texts:* says "one of these", not which. The fault found by hand was a wrong "which".

### D3. One meaning for equality, paths and literals

- Two absent values are equal. A path that does not resolve equals nothing, itself included.
- Every path starts with `out`, `inN` or `it`. One module parses a line into a tree, and the evaluator, the validator and the generator read that tree.
- A literal must fit its field: a member of the enum, a number for a number, a string for a string. This is asked where record shapes are known.
- `present` goes. No record shape has an optional field, so it says nothing. If one is added, an optional type is the place to say so.

### D4. Every need is implied

In a graph under obligation, each `requires` must be implied on every edge that can deliver. A need of an entry node, which nothing comes before, is listed as open and enforced in the run. `guaranteed` goes, and `properties` holds only
`after`. Loosening or removing a need leaves the list of harmless differences.

### D5. One live language, and the old one beside the work that used it

- `poc/as_published/contracts.py` is today's `poc/contracts.py`, copied once and held by hash. Closed tools import it. It is read by nothing live.
- The live parser refuses the old forms and names the new one.
- **The published graphs also run through the live runtime**, and feed triage states contracts in the old spelling. They are respelt as they are loaded, by one function that goes one way (`len(date)` to `len(out.date)`). The published
  graphs hold no `sent` atom. The stored bytes do not change. `present` lines are dropped, since they hold of every value.

*Refused: a version in each graph, and code that reads both.* Every checker would carry two meanings for good, for graphs that nobody edits.

### D6. Closed work is not rechecked while unchanged

One committed list names the closed tools, their records and their tests, with hashes. If the hashes hold, their tests do not run, in the hooks or in CI. If a file differs, its tests run, and the list is updated in the same commit.

The limit, stated: such a tool also imports live code, such as the runtime, and nothing would show that it no longer runs at `HEAD`. Its results are committed and do not depend on that. To run it again, use the commit it ran at.

### D7. Proofs

Ten hand-written clauses become `sends`: six in the three graphs, four in `proofs/overlay.json`. Each statement is generated again and its node proved again, though the cores stay as they are. The wording constants in `Hosts.lean` go. The other 26 clauses stay.

## Risks / Trade-offs

- **For a node with a fixed message, `sends` says nearly all that the body does.** → `measure-change-review` reports such nodes apart, and says that the form was designed after its example by hand.
- **A respelling could change a meaning.** → Old and new are evaluated on the same generated values, for every contract line of the published and live graphs, before the old evaluator leaves.
- **A change to a proved statement could hide a weakening.** → Each new statement is proved to imply the clause it replaces, once, before that clause is deleted.
- **A larger change before the experiment.** → One break now, in place of several around it.

## Open questions

1. *Should every path be respelt now?* Recommended: yes. It is what makes the translation in D5 necessary, and it touches 15 lines of the live graphs. Without it the published graphs load as they are, and two ways to write a path stay.
2. *Is D6's limit acceptable?* Recommended: yes. It follows from the author's instruction of 27 December 2026.
