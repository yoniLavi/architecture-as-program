# Design

## Context

Contracts are parsed by regular expressions in five modules (`poc/contracts.py`, `poc/statements.py`, and `contract_composition`, `graph_validator` and `graph_obligations` in `scripts/`), evaluated in the run, compared across edges without a solver, and
rendered to Lean and prose. Nothing here changes that bar: stdlib only, no solver.

## Goals / Non-Goals

**Goals:** the graph says exactly what a node sends; each thing has one way to be said and one meaning in the evaluator, the validator, the Lean and the prose; the old language leaves the live code.

**Non-Goals:** a template that computes; a claim that a stated message is the right one; new results about closed work.

## Decisions

### D1. `sent` is a second return value

A node returns its output and the calls it made. In the terms of functional programming it is a Writer: `sent` is the log. Its type needs no new declaration, since the node's grants say which calls there can be.

```json
{"name": "ConfirmEscalation",
 "ensures": ["len(sent) == 1",
             "each sent.send: it.text == \"A person on our team has your question. Your ticket is {in0.ticket_id}.{EscalationTopic(in0.intent)}\""]}
{"name": "RecordSeen",
 "ensures": ["each sent.put: it.value == in0.date", "each sent.put: it.key in in0.considered"]}
```

- `sent` is the list of every outward call the body attempted, whatever came of it. `sent.<operation>` is the list of those calls of one operation, and each element has that operation's arguments as fields.
- The existing forms apply: `len`, `each`, `when out is V`. None is special to `sent`.
- **Two grants may share an operation's name** (`send` belongs to six kinds). Then `sent.send` is refused, and the kind is named: `sent.Payments.send`. Two grants of one kind, such as two channels, cannot be told apart; this is a limit, and the report says so.
- **An argument the body left out is null**, not missing, so it equals an optional field that is null.
- A field of an element may be held to a list of the input, `it.key in in0.considered`, and a list argument may be ranged over, `each sent.send.recipients: it in in0.allowed`.
- Each call's arguments have types, in a table made for the live language. `WRITE_OPERATIONS` stays as it is, since closed tools read it.
- **A body that raises returns nothing**, so its promises are not evaluated, `len(sent) <= 3` among them. The run has failed, and what it had sent is in the trace.
- An operation that no grant of the node has is refused when the graph is validated. So is `sent` on a sub-graph node or in a `requires`.
- **What is not promised is reported**: for a node that acts outside, whether the number of calls is bounded, and each argument that no line settles. A bound on a length does not settle a value, nor does a text made from an output that nothing else settles. A gap is allowed and never silent.
- Fetches count as calls here, though they are not writes. Reads of a store and calls to a model do not.

| A node that | Can promise |
|---|---|
| sends one message | `len(sent) == 1`, and its text |
| sends on one outcome only | `when out is ok: len(sent) == 1` |
| may retry | `len(sent) <= 3` |
| chooses its calls as it goes | the limits that always hold |

**Joined text.** The right side of an equality may be a quoted text with holes, each `{path}` or `{Table(path)}`. It may be compared with any string field, sent or not. A hole must be a string or a table's text: an enum, a number or an optional field is refused when the graph is validated. Braces in
fixed text are doubled. Braces are special only in a double-quoted text; a single-quoted literal is taken as written, and a quote inside either is escaped by a backslash.

*Refused: a `sends` block holding the exact, ordered list of calls* (this change's first draft). It fitted the nodes we have. A node that retries, or sends on one outcome, could not have used it.

*Refused: a full monad, where the type says how each call depends on the answers before it.* It is the general answer for interactive nodes, and amounts to writing the program in the graph. Such a node may exist, and promises less.

*Left as a pattern, not a rule: effects as data.* A pure node returns the message and a small generic node sends it. The graphs can say that today. Requiring it would change the wiring of the live graphs.

**A call must be logged once.** "Every write" did not mind a repeat; a count does. The runtime warns that a facade's inner call may be logged as well. The reviewer ran a write through two nested narrowings and found one entry, so this is held by a test, and mended only if a real path repeats (task 2.1).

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

In a graph under obligation, each `requires` must be implied on every edge that can deliver. A need of an entry node, which nothing comes before, is listed as open and enforced in the run. So is a need on an input that no edge feeds, which gives no finding today, and a need that relates two inputs, which is never decided. `guaranteed` goes, and `properties` holds only
`after`. Loosening or removing a need leaves the list of harmless differences.

### D5. One live language, and the old one beside the work that used it

- `poc/as_published/contracts.py` is today's `poc/contracts.py`, copied once and held by hash. Closed tools import it, and no live contract is judged by it. `agentdojo/library.py` is used by live code too, for its `where` selectors only, which read one value and have no side.
- The live parser refuses the old forms and names the new one.
- **The published graphs also run through the live runtime**, and feed triage states contracts in the old spelling. They are respelt where closed work enters the live validator or runtime, and not when loaded, because the old evaluator reads the old spelling. So is Paper 3's overlay (`poc/generation/contracts.json`). One function does it, and it goes one way (`len(date)` to `len(out.date)`). The published
  graphs hold no `sent` atom. The stored bytes do not change. `present` lines are dropped, since they hold of every value.

*Refused: a version in each graph, and code that reads both.* Every checker would carry two meanings for good, for graphs that nobody edits.

### D6. Closed work is not rechecked while unchanged

One committed list names the closed tools, their records and their tests, with hashes. If the hashes hold, their tests do not run, in the hooks or in CI. If a file differs, its tests run, and the list is updated in the same commit.

The limit, stated: such a tool also imports live code, such as the runtime, and nothing would show that it no longer runs at `HEAD`. Its results are committed and do not depend on that. To run it again, use the commit it ran at.

### D7. Proofs

Eight hand-written clauses become contract lines: four in the three graphs, four in `proofs/overlay.json`. `HandleLLMError` and `NotifyUser` also prove that the channel's own answer is returned; that half stays by hand, as a clause of its own. Each statement is generated again and its node proved again, though the cores stay as they are. The wording constants in `Hosts.lean` go. 30 clauses stay by hand.

## Risks / Trade-offs

- **For a node with a fixed message, its contract says nearly all that the body does.** → `measure-change-review` reports such nodes apart, and says that the form was designed after its example by hand.
- **A respelling could change a meaning.** → Old and new are evaluated on the same generated values, for every contract line of the published and live graphs, before the old evaluator leaves.
- **A change to a proved statement could hide a weakening.** → Each new statement is proved to imply the clause it replaces, once, before that clause is deleted.
- **A larger change before the experiment.** → One break now, in place of several around it.

## The author's answers

1. *Should every path be respelt now?* **Yes** (the author, 27 December 2026). It is what makes the translation in D5 necessary, and it touches 15 lines of the live graphs. Without it the published graphs load as they are, and two ways to write a path stay.
2. *Is D6's limit acceptable?* **Yes** (the author, 27 December 2026). It follows from the author's instruction of 27 December 2026.
