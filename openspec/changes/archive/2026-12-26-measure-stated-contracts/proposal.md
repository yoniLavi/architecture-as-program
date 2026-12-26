# Measure the contracts a model states

**Status: proposed and approved 26 December 2026.** The author asked for this proposal after
rereading Paper 1 against the closed second coverage run. It was reviewed with the author the same
day and redesigned (`design.md`, "What the review changed"). The measured run needs
the author's approval of its registration as well (task 4.7).

## Why

Paper 1 says that code can be treated as a compiled artifact "up to the expressiveness of
those contracts". Notebook entries 02 and 03 measured what the contract language *could* say
about defects in node bodies. Nobody has measured what anyone *would* say, or whether it would be
true. A false contract rejects correct code, and an architect who meets a few of those stops
writing them.

From the committed records, with no model (`poc/coverage-corrected/TS.classified.json`, and `B`, `F1`
and `F2` in `poc/coverage-runs/`):

| | Travel and Slack | Banking | Feed triage and customer support, but `StartRun` |
|---|---|---|---|
| Silent defects | 35 | 30 | 44 |
| Something can be said, under V1 | 23 | 8 | 9 |
| **Caught by matching names** (`sent.f == in0.f`) | **19** | **5** | **0** |
| Statements that makes on required fields | 25, none false | 9, none false | |
| Statements it makes on optional fields | 7, all false | 9, all false | |

`StartRun` is left out of the table and not of the run: 62 more defects are in its one function,
which turns a time into a date, and its graph's own contract catches 37 of them.

**A rule that reads the signature is enough for nodes that copy.** Skip the optional fields, and
matching names makes 34 statements, none false, and catches the same 24 defects. So travel, Slack
and banking cannot show that a model states anything a generator would not. The nodes that classify,
filter and compose can: there the rule catches nothing.

What is left to ask:

- **Is what a model states true?** This leads.
- **Does it state anything beyond the rule**, on nodes where the rule has nothing to say?
- **Is the limit the writer or the language?** Outside `StartRun`, 69 of the 109 silent defects are
  out of the language's reach.

## What changes

- **A model is asked for a node's postconditions**, from what an architect would have: the
  node's purpose in a sentence or two, its signature, its records, its parameters and its grants. It
  sees no body, no defect, no test case and no stated contract.
- **50 nodes.** The 14 of feed triage and customer support are primary. The 36 of travel, Slack and
  banking are secondary, and always apart.
- **Two arms, on the same nodes.** In the *language* arm it writes statements in the contract
  language as it stands (V1). In the *free* arm it writes a small pure check in Python over the
  same values, with no language to limit it.
- **Every statement is judged by running it** against the correct body and the seeded mutants. It
  is *true* if the correct body never breaks it, and it *catches* a defect if it is true and
  the defect breaks it. No model judges anything.
- **Two rules and a ceiling stand beside every result**: the rule on required fields, the same rule
  as a free check that takes absent and empty as equal, and what entry 03 found could be said.
- **Registered, then run, then closed in notebook entry 04**, under the five steps of AGENTS.md.

## What each result would mean

| Result | What it says |
|---|---|
| Few statements are false, and they catch defects where the rule catches none | A model can write contracts worth stating, and the change-review experiment can use them |
| Few are false, and they catch little | They are true and empty: generate the pass-through statements and ask a model for nothing |
| Many are false | Contracts by this route cost correct code, and "code as a compiled artifact" shrinks to authority |
| The free arm catches clearly more, beyond its own rule | The language is the limit, and the free checks name the missing forms |

## Not in this change

- No new form in the contract language, and no change to how absent values compare. The run may
  give a reason for either; building one is a later change.
- No contract is added to any committed graph.
- No code reader, developer agent or reviewer, and no human participant.
- No change under review: whether people or models review a graph's *diff* better than the
  code's is the experiment after this one.
- No new defects in the measured nodes, and no paid API.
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
- `poc/withheld.py` gains a view for each arm and one for the agent that writes purposes.
- New records under `poc/`, a registration file, and `notebook/04-…/`.
- The mutants' builds under `var/seeder/`, which are not in the repository, are read again.
- Model calls on the author's subscription, through `ClaudeCLIBackend`.
- Pins that must not move: Papers 2 to 4's figures, and entries 01 to 03's records and data.
