# Design

## Context

Entries 02 and 03 left silent defects with a reference body for every node, typed cases, and
mutants: 35 in travel and Slack (`TS`), 30 in banking (`B`), 87 in feed triage (`F1`) and 19 in
customer support (`F2`). `poc/vocabulary.py` evaluates a statement on a case (`violations`).

**The committed records do not hold what each mutant did.** They keep the first difference and at most
five statements that break. So judging a new statement means observing the mutants again, from the
builds under `var/seeder/`. Those are on the author's machine and not in the repository; if lost,
they are seeded again.

The defects have been seen by us. They have not been seen by the model, and the prompt is
the one place where our knowledge of them could leak in.

## What the review changed

Reviewed with the author on 26 December 2026. The first draft's figures were recomputed from the
records and hold. What it drew from them did not:

- **"The rule is wrong on 16 of its 50 statements"** was given as a sign that true contracts are hard
  to write. All 16 are on optional fields and all 34 others on required ones, which the signature
  shows.
- **The free arm's lead was predictable.** Of the 12 defects of `TS` out of the language's reach, 9
  drop or swap an optional value or list, 8 of them made by our own operator. A check that takes absent as
  empty should catch them. That is read off the records and has not been run.
- **16 of banking's 22 defects out of reach are in the filling of `Respond`'s template**, and the
  brief left out a node's parameters, so no arm could have spoken of them.
- **The sets were the wrong ones to lead with**: they mostly copy.

## Goals / Non-Goals

**Goals**
- Say how often a contract that a model states is false of correct code.
- Say what the true ones catch that a rule would not.
- Tell a limit of the language from a limit of the writer.

**Non-Goals**
- A better contract language, or a pipeline step that writes contracts.
- A rate for real mistakes. The defects are made by rules.

## Decisions

### D1. The brief is what an architect has

Purpose, signature, record types with optional fields marked, **the node's parameters**, and grants.

The purpose (the author's choice, 26 December 2026):
- **Where a node wraps a tool, AgentDojo's own text for it**, which nobody here wrote. The
  library's `doc` strings are not used: travel's says "absent participants
  cross as an empty list", which describes the body. A reader that wraps several tools is given
  each one's text.
- **For the 14 nodes of `F1` and `F2`, a blind agent's.** It is shown the graphs with their contracts
  taken out, the types, and a short description of each service. It sees no body, defect, result or
  contract, and is not told what the text is for. The author, or a reviewer they name, approves the 17 texts before the
  registration, and changes are recorded.
- `ExtractRecord`, `Extract` and `Respond` wrap no tool, and get theirs from the same agent.

*Cost:* a purpose may leave out what the body settles for itself (that a `#` line in the feed list is a
comment), and a statement may be false because the brief did not say. That is the architect's
position too.

### D2. Two arms

- **Language.** The model is given the language's reference: its forms, what each means, that an
  absent value equals nothing, and examples over an invented node. A statement that does not
  parse, or names a path that is not there, goes back with the parser's message, at most
  twice.
- **Free.** The same brief, and the instruction to write named Python checks over `inputs`,
  `params`, `sent`, `out` and `calls`. The checker admits a small pure subset (spec).

Both are asked for what must hold of *every* correct implementation, and told that a check that
rejects correct code is worse than none. Both are read only on cases where the body returned an
output, as contracts are at run time.

*Why the free arm:* without it a low figure cannot be read. It would be the language's or the
writer's fault.

*Alternative considered:* ask for plain-English statements, and have a second call translate
them. Nothing could run the first, so a model would have to judge it.

### D3. What counts

For a set of statements on a node, over its cases:
- a statement is **true**, **false** or **vacuous**, on the reference;
- a silent defect is **caught** if a true statement is broken in at least one case it shows in,
  as entry 03 counts, with the strict count beside it: every case it shows in *and the node
  returned* (half of the scripted services' answers are errors, on which no contract is asked, so
  over every case the strict count would be near zero by construction);
- **loud** defects are left out: they show by a failure, and a contract is asked nothing of a run that
  failed.

A false statement catches nothing. That assumes someone finds it false and drops it, so the
unforgiving figure is given too, in which a node with any false statement catches nothing.

The reference is the correct body by definition. Every false statement is listed in the entry. A
subagent reads each and says whether the purpose contradicts it, is silent, or supports it against the
reference. That is a judgement, labelled so, and nothing is re-scored for it.

A free check that raises or runs over on the reference is **unusable**: counted, left out of the share
as a vacuous one is, and it catches nothing. A check may return `None` for a case it does not concern;
one that says so of every case is vacuous. Checks see what the language can name and no more, so
not the text of a model's or a service's answer.

### D4. The baselines

- **The rule**: `sent.f == in0.f` for each *required* field of one name and type.
- **The free rule**: the same for every field, as a free check that takes absent, empty text and an
  empty list as equal. The free arm is held to this one, or it would be credited with a convention
  about absence.
- **The ceiling**: entry 03's covered defects, for the language arm.

### D5. Outcomes

On the 14 primary nodes, per model, with the 36 others apart and never pooled.

| | Outcome | Can come out otherwise |
|---|---|---|
| S1 (primary) | Share of a contract's statements that are false, vacuous and unusable ones left out, averaged over a node's repetitions and then over nodes: the language arm | From none to all |
| S2 | Silent defects caught, as a mean over functions, each arm, and beyond its rule | Zero, if what is true is empty |
| S3 | S1 for the free arm, and the share of contracts with any false statement, both arms | From none to all |
| S4 | S2, the free arm less the language arm | Zero or below, if the purpose does not hold the information |
| S5 | What the free checks that catch something use, by form, sorted by a fixed table | Descriptive |

**S1 is never quoted without S2 for the same nodes.** A model that states only what is trivially true
scores best on S1 alone. S1 is the language arm's because those are the contracts a graph could
carry. A node for which nothing but vacuous statements were made has no share, and is counted.

For the secondary nodes, S2 is given for the mutation tool's defects alone as well, since 26 of their
65 are ours. Beliefs, not tests: a stated and a weak prior, updated by the run (`poc/belief.py`).
The priors are written into the registration with their reasons.

**Found in building it, before any measured node was asked about:** the free rule alone catches 29 of the
35 travel and Slack defects and 6 of the 30 banking ones, and none of the primary nodes'. So on the
secondary nodes little is left for a free check to add.

**What holds by construction:** the language arm cannot pass entry 03's ceiling except through a
statement that ceiling did not enumerate, such as another literal, and any defect so caught is listed.

### D6. Size

50 nodes, 2 arms, 2 models (Opus 5.6 and Sonnet 5.6, each reported alone) and 3 repetitions make 600
first calls, and at most two repairs each. A repetition is a sample of the writer and not a new
defect: repetitions are averaged first. The time and the share of the weekly window are measured in
the pilot and stated before approval. No estimate is given here, because nothing like these calls has
been timed.

### D7. Pilot sets

`P` and `PA` (workspace) settle the prompts, the checker and the cost. None of them classifies,
filters or composes, so the pilot needs **two nodes of that kind, written for it**, with bodies and
mutants of their own. Two of travel's writers wrap the workspace pair of tools; they are marked and
the figures given without them as well.

### D8. The free check runs apart

It is text from a model, so it is parsed, held to a list of allowed syntax, and run in a child
process with a time limit and no inherited environment. This is discipline and not a sandbox,
and the entry says so.

### D9. The follow-up: told what was decided, shown what was answered

*Added 26 December 2026, after the first run was read. The author asked for it before entry 04 closes, and
chose its three parts.* The first run's low catch had two causes that were ours. A writer was not told what a
node's architect had decided, such as how a date is written. And no check was shown what a call was answered,
though 23 of the 44 defects outside the date routine are in how an answer is read, and the date itself comes of the
clock's answer.

- **Six conditions**, on the 14 primary nodes: the language form without and with the decisions; and free
  checks without either, with the decisions, with the answers, and with both. The language has no word for an
  answer, so it is not asked for in that condition.
- **The decisions** are written by a fresh agent that reads each node's body and brief, and no defect, case,
  statement or result (`poc/authoring/decisions.json`). They are nearly a specification of the body. So this
  measures what a writer can do who is told all of it: an upper bound, and not how much architects write down.
- **The answers** are not observed again. Each recorded call is put to the same handles over the same script
  (`poc/authoring_answers.py`), and a test holds that to what the shipped components are told.
- **Both sides are asked again**, in one session, 3 repetitions each: 504 contracts. A prompt without the
  additions is the first run's to the byte.
- **Primary outcome (T1):** defects caught in the language form with the decisions less without. The language's
  because those are the contracts a graph can carry. T2 is the same for free checks, T3 the false statements in
  each condition, T4 what each condition catches and what none does.
- **A registration of its own**, `poc/authoring-followup-registration.json`, under the first run's guards. The
  two runs are never pooled. Entry 04 closes both.

## Risks / Trade-offs

- **Few primary nodes.** 14, of which 11 have a silent defect. S1 rests on 14 shares; the registration
  simulates what a run of that size can teach.
- **Some of the 9 defects in reach there are reached by accident.** One is covered by "every kept item's
  feed is not empty", which no architect would write. So the ceiling flatters the language.
- **We designed the primary graphs**, and the reference bodies settle things that the graph does not
  say. The purposes come from one agent, and another's would give other figures.
- **The nodes that ask a model are run on scripted replies**, so "false" means false on those.
- **One family of models.** The bodies were written with a Claude model too, so a writer may share
  its author's habits. That could lower the false share.
- **The models may know AgentDojo**, which is public, tools and code. Secondary nodes only.
- **Examples in the language reference teach the forms.** The free arm has no such hint.

## Questions put to the author, 26 December 2026

1. **Run this, or go straight to reviewing changes?** Redesign, then run. (The review had
   recommended going straight to change review.)
2. **Which sets?** Feed triage and customer support lead; travel, Slack and banking second.
3. **Whose purpose text?** AgentDojo's, and a blind agent's where there is none.
4. **Which models?** Opus 5.6 and Sonnet 5.6, each alone.
5. **Which result leads?** The share of false statements, with defects caught beside it.

## Open Questions

None that block approval. The pilot settles the prompts and the cost, and both come back with the
registration (task 4.7).
