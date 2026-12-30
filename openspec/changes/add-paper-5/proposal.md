# Paper 5: which code must be read

**Status: proposed and approved by the author on 30 December 2026** (task 0.1), who asked for a new attack on today's checker before the paper. That attack's registration needs an approval of its own (task 2.4).

## Why

AI agents write programs faster than people can review them. The experiments of December 2026 (notebook entries 05, 06 and 08 to 11, all closed) add up to one argument for a reader who has seen none of them, and no paper makes it yet:

1. Reviewing only the design of a change lets harmful mistakes through.
2. But a design can say, for each thing a program does to the world, which code decides it. Other code cannot change it, even hostile code, within stated bounds.
3. That line is real, and by itself it saves less reading than one would hope: about seven tenths of the steps are left in a typical workflow that others designed.

**State of the evidence**, at `9fc5cb04`:

| Part of the argument | Source, rendered from committed records | Standing |
|---|---|---|
| Harmful mistakes that get past | `dist/change-review.json`, `dist/unseen-cases.json` | registered: 16%, and 18% on cases that no check's author had seen; 35% if the same checks ran on those cases (not registered) |
| The line, its checker and rule | `scripts/deciding.py`, `proofs/rule/`, `dist/reading-list.json` | built and tested; the proof is of a small model of the rule |
| Hostile code | `dist/hostile-code.json` | registered: 0 of 42 attempts, 20 of 20 controls. **It attacked an earlier checker** (`fbe7f714`): since then the checker was mended and the language grew |
| What is left to read | `dist/others-systems.json` | registered: a median of 69% for one destination, 118 workflows of 200 |
| What shortens it | `dist/stated-steps.json`, `dist/shorter-lists.json` | exploratory: 73% with our faults mended, 72% with promises, 69% with two new statements |

Three gaps in it are closed by this change. No model has attacked the checker as it is now. Nothing committed tries the checker *as it is now* against altered code (a reviewer's trial with made-up graphs found no break, but lives in a scratch folder). And nobody has checked that the lists attacked in the hostile run are the same under today's checker.

## What Changes

- **A new paper**, `papers/05-reading/`, of about 8,500 words. Title: *Which Code Must Be Read: A Checked Line Through Agent-Written Programs*.
- **A second registered attack by models**, on the checker as it is now, on the author's subscription, closed in a notebook entry of its own.
- **A trial of the present checker on made-up graphs**, committed, with its figures rendered for the paper.
- **A comparison** of the lists that the hostile run attacked with those of today's checker.
- **One figure**: the customer-support graph with the listed nodes marked, generated from the graph.
- **Abstract and introduction first.** They are read cold by two agents and then by the author before the body is written. The last draft with this number failed there, on the author's first read.
- The related work is read in its own text before it is cited. Several works have been seen only as search summaries.

Not in this change:

- any other experiment with a model, a fresh sample of workflows, or a paid API;
- a further statement or rule to shorten lists;
- the former grants paper, how well models write contracts, and what a vocabulary can say of a defect, but for a paragraph at most;
- any edit to a published paper or a closed notebook entry;
- the upload, the DOI and the publication, which are the author's.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `paper-corpus`: what the paper may claim of the line, how it states the share left to read, and where its figures come from.
- `trusted-code-boundary`: the checker is tried on made-up graphs, the trial is shown to see faults, and an attack is reported with the checker it met.

## Impact

- `papers/05-reading/proposal.typ`, `Makefile` targets, `citations.bib`, hedge pins in `scripts/check-hedges.py`, a test that pins the figures the paper reads.
- `poc/` for the trial and its rendered record; `scripts/generate-graph.py` for the marked figure.
- `AGENTS.md`, `papers/README.md` and `docs/ROADMAP.md`. "Paper 5" gets its third meaning by date, which `AGENTS.md` has to say.
- No published file and no closed entry moves.
