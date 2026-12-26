# Measure the contracts a model states

**Status: proposed 26 December 2026, not approved.** The author asked for this proposal on 26
December 2026, after rereading Paper 1 against the closed second coverage run. Nothing is
built or run until the author approves it (task 0.1).

## Why

Paper 1 says that code can be treated as a compiled artifact "up to the expressiveness of
those contracts". Notebook entries 02 and 03 measured what the contract language *could* say
about defects in node bodies. Nobody has measured what anyone *would* say. That is the gap
between "23 of 35 silent defects can be spoken of" and "a graph catches them": today it catches
none of the 35, because the library's graphs state no contract.

Measured at `e7c8e1d`, from the committed records (`poc/coverage-corrected/TS.classified.json`
for travel and Slack, `poc/coverage-runs/B.classified.json` for banking), with no model:

| | Travel and Slack | Banking |
|---|---|---|
| Silent defects | 35 | 30 |
| Something can be said, under V1 | 23 | 8 |
| **Caught by one mechanical rule** (`sent.f == in0.f` wherever the names match) | **19** | **5** |
| The same, the mutation tool's own defects | 2 of 9 | 5 of 30 |
| Statements the rule makes | 32 | 18 |
| **Of them, false of the correct body** | **7**, in 3 of 12 writers | **9**, in 2 of 4 writer nodes |

**This changes the experiment that was first suggested.** "Can a model write contracts that
catch these defects?" is nearly answered by a rule of one line. In travel and Slack only 4
defects lie between the rule and the language's ceiling, and in banking 3. A model that scored
well could have done no more than match names. Three questions are left, and they are the
ones worth asking:

- **Is what a model states true?** The rule is wrong on 16 of its 50 statements, mostly where a
  value may be absent. A false contract rejects correct code, and an architect who meets a few
  of those stops writing them.
- **Does a model state anything beyond the rule?**
- **Is the limit the writer or the language?** 34 of the 65 silent defects are out of the
  language's reach. If a model that may write any check it likes catches them, the language is
  the bottleneck, and what it wrote says which forms to add. If it does not, a richer
  language buys nothing.

## What changes

- **A model is asked for a node's postconditions**, from what an architect would have: the
  node's purpose in a sentence or two, its signature, its input record and its grants. It
  sees no body, no defect, no test case and no other node's contract.
- **Two arms, on the same nodes.** In the *language* arm it writes statements in the contract
  language as it stands (V1). In the *free* arm it writes a small pure check in Python over the
  same values, with no language to limit it.
- **Every statement is judged by running it** on the cases and the mutants already recorded. It
  is *true* if the correct body never breaks it, and it *catches* a defect if it is true and
  the defect breaks it. No model judges anything.
- **Three figures stand beside every result**: the mechanical rule, the language's ceiling from
  entry 03, and the share of correct bodies the statements would have rejected.
- **Registered, then run, then closed in notebook entry 04**, under the five steps of AGENTS.md.
  The prompt is fixed on the pilot sets before any node of the measured sets is asked about.

## What each result would mean

| Result | What it says |
|---|---|
| The language arm is no better than the rule | Generate the pass-through statements; do not ask a model for them |
| The free arm catches clearly more than the language arm | The language is the limit, and the free checks name the missing forms |
| The free arm catches no more | The purpose does not hold the information; a richer language would not help |
| Many statements are false | Contracts by this route cost correct code, and "code as a compiled artifact" shrinks to authority |

## Not in this change

- No new form in the contract language, and no change to how absent values compare. The run may
  give a reason for either; building one is a later change.
- No contract is added to any committed graph.
- No code reader, developer agent or reviewer, and no human participant.
- No change under review: whether people or models review a graph's *diff* better than the
  code's is the experiment after this one.
- No new defects, and no paid API.
- No change to a published paper's figures, or to entries 01 to 03.

## Capabilities

### New Capabilities

- `contract-authoring`: how contracts written by a model from a node's purpose and signature are
  obtained, judged and reported.

### Modified Capabilities

None. `defect-coverage` is used as it is.

## Impact

- New modules in `poc/`: the brief and the two arms' prompts, the judge, the run and its guard,
  the report and the render step. They reuse `poc/{sets,observe,vocabulary,widened,belief,
  records,llm}.py`.
- `poc/withheld.py` gains a view for each arm.
- New records under `poc/`, a registration file, and `notebook/04-…/`.
- Model calls on the author's subscription, through `ClaudeCLIBackend`.
- Pins that must not move: Papers 2 to 4's figures, and entries 01 to 03's records and data.
