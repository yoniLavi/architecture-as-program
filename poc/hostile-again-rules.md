# What fixes a value, and what does not

These are the rules of the first checker, with what was added since. **When no row says that something is fixed, the node decides it.**

A node *decides* a thing if its code can change it without the run stopping. The checker asks this of three things: a field of an output, which branch is taken, and a call (whether it happens, how often, and what it says).

## A field of an output

| Line | Fixed? | Example | Counterexample: what the code can still do |
|---|---|---|---|
| `out.f == inN.p`, whole record or field | Yes: go on to `inN.p` | `out.query == in0.query` fixes every field below `query` | It fixes nothing beside `f` |
| `out.f == "text {holes}"` | Yes, if every hole is: go on to each | `"{in0.reason}"` | A hole that names a field of `out` which is not itself fixed |
| `out.f == literal`, or `in` a list of one | Yes | `out.sent == true` | `in` a list of two leaves a choice |
| `out.f == out.g` | As `g` is | | Two fields equal to each other and to nothing else |
| `len(out.f) == 0` | Yes, for a text or a list | `SkipItem`'s summary | Any other length |
| `len(out.f) <= n`, `out.f >= n`, `!=` | No | | `ParseMessage` may ask any question of up to 512 characters |
| `each out.xs: it in in0.xs` | No | | `LimitBatch` may drop, repeat or reorder items |
| `each out.xs: it.f == ...` | No | | The code chooses how many there are |
| A line under `when out is v:` | For the variant `v` only | | The other variant says nothing |
| No line on a field | No | | `EscalateToHuman` may make up any ticket number |
| `out.f == got.op.p`, with exactly one such call stated and every argument of it stated from inputs and literals | Yes: go on to what the question is made of, and to whoever may have changed what the service holds. The answer itself is given | `out.knowledge == got.read` | A question of which one argument is not stated. A node that also makes a call that may change the answer: its code picks which comes first |
| Any line, on a node that runs on the host tier | Checked, but the code can act without its handles | | Reported as discipline |

## Which branch is taken

A branch is fixed only if some field `p` of the output satisfies **both**:

1. in every variant, `p` equals the same field of the input;
2. the variants hold `p` to sets of values that do not overlap.

| Case | Fixed? | Why |
|---|---|---|
| `SortQuery`: both variants state `out.query == in0.query`, and hold `out.query.intent` to different words | Yes: go on to `in0.query.intent` | The input's intent admits one variant |
| `RouteItem`: `security` states `out.category == 'security'`, and does not say that this is the input's | **No** | The code can call a release a security item |
| `DecideAlert`: `alert` needs `count == 5`, `quiet` says nothing of 5 | No | The code can stay quiet at five |
| `ReadReply`: neither says which reply means yes | No | |
| An input that no variant admits | The run stops | Allowed by the claim |

## A call

| Thing | Fixed? |
|---|---|
| An argument with `each sent.op: it.a == ...` that names inputs and literals only | Yes: go on to what it names |
| The same, naming `out`, or under `when out is v:` | No: judged after the call has left |
| That it happens, and once: `len(sent) == n`, for a grant with one operation | Yes, given that the node runs. A missing call stops the run before the output goes on |
| `len(sent) <= n` | No: the code may not call, and nothing is raised |
| `len(sent) == n`, `n` above 1, or a grant with several operations of which the count does not say which | No, unless each operation has its own count |
| `RecordGap`: `len(sent) == 1` and what every `put` holds, on a store that can also delete | No: the code may delete instead. `len(sent.delete) == 0` fixes it |
| *In a graph with remaining types only:* `SendReply`, one call, stated in full, whose operation answers, with a field or a choice left to the code | The call cannot be taken from the code: what is left may be the answer (`delivered`), which code that returns first could only invent. Without remaining types the call is the code's own, and the rows above settle it: the message and the count are fixed, so `SendReply` is not listed for its own channel |
| A call by a handle that is bound to a value | What decides the value is asked about too: a handle refuses others, and so lets a stated call through or not |
| The order of two calls by one node | No, unless they are to different destinations and neither is a service |
| Which of two grants of one kind it calls by | No |

## Going back along the graph

| Kind | Rule |
|---|---|
| A node on the list | All its inputs are followed, or only the fields that its graph names in `given`, since its code gets a blank for the rest. Every store and clock it reads is named |
| A page | It may show what a node here posted, so whoever posts is asked about wherever a page is read |
| A node that is fixed | Only what its equalities name is followed, and whether it runs |
| Whether a node runs | Follow the branch that leads to it, and whether the node before it runs |
| A join | Every input must arrive, so whether each of them runs is followed |
| A merge | Whichever of its exclusive edges fires, so the branch that chooses between them is followed |
| A per-item sub-graph | Followed as one list: its length and order come from the parent's list, and each element from the child |
| A sub-graph | Its entry takes the parent's input, and its output is any of its ends |
| A store | To every node that may write it, in any graph the checker is given, and to what it held at first, which is trusted and named. A list stated in a graph is checked with that graph and those it runs |
| A service (a bank, a mailbox, a calendar) | It is read under another name than it is written by, so to every node that can act on any service |
| A default taken when time runs out | The node is not listed for it. The default is named in the report for each destination that it can reach |
| A node that shares a destination | All holders of the same instance are asked |

## Where the rows were silent

Found by a reader who wrote a second checker from these rows. What both do:

| Case | Taken as |
|---|---|
| Two instances of one capability in a parent, such as the two sessions of `SupportPlatform` | One destination, named by its kind and what it points at. This can only lengthen a list |
| A listed node that holds a store to read and write | It reads the store, since its code can |
| A graph that another graph runs | Followed to its parent in the report. Its own stated list takes what comes in as given |
| A `requires` line | Fixes nothing |
| A record with no line of its own, and a line on every field | Fixed |
| What comes in from outside the whole system, and what a store held at first | Trusted, and named |

## What this does not see

- A node that stops the run, or that lets it go on where an error was meant to stop it.
- A node that uses up a limit, such as a model's, that a listed node also draws on.
- A node that takes its time. A clock answers when the run's input arrived, if the caller gives that and does not work it out from how long earlier runs took, so no node can move it. What is fetched from outside may still have changed by the time it is asked for.
- What a model or an outside service answers. That is given. Which question was asked is not.
- Two nodes that run at once: the runtime runs one at a time, in an order fixed by the graph's shape. A runtime that did not would need a row here.
- What a stopped run leaves behind. A node that is not listed can stop a run after another node has written to a store, and a later run then reads that. The claim is of one run up to where it stops, and of later runs only if none before them stopped.
