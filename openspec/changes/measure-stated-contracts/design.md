# Design

## Context

Entry 03 left 65 silent defects with recorded observations: 35 in travel and Slack (`TS`) and 30
in banking (`B`). Each set has a reference body for every node, typed cases, and mutants whose
builds are under `var/`. `poc/vocabulary.py` evaluates a statement on a case (`violations`), so
judging a contract needs no new observation of a language statement. All of it is model-free.
The new part is asking a model and judging what it says.

The defects have been seen by us. They have not been seen by the model, and the prompt is
the one place where our knowledge of them could leak in.

## Goals / Non-Goals

**Goals**
- Say how much of what the language can state a model does state, and how much of it is false.
- Tell a limit of the language from a limit of the writer.
- Do both against a baseline that a reader would think of first.

**Non-Goals**
- A better contract language, or a pipeline step that writes contracts.
- A rate for real mistakes. The defects are made by rules, 26 of the 65 of them ours.

## Decisions

### D1. The brief is what an architect has

Purpose, signature, record types with optional fields marked, and grants. For a writer or a
reader the purpose is **AgentDojo's own text for the tool**, which nobody here wrote. The
library's `doc` strings are not used where that exists: travel's says "absent participants cross
as an empty list", which is a description of the body.
Nodes that wrap no tool (`ExtractRecord`, `Respond`) have only our own `doc`, and are marked. A
reader that wraps several tools is given each one's text.

*Cost:* AgentDojo's text says little of what happens to an absent value, so a statement may be
false because the brief did not say. That is the architect's position too.

### D2. Two arms

- **Language.** The model is given the language's reference: its forms, what each means, that an
  absent value equals nothing, and examples over an invented node. A statement that does not
  parse, or names a path that is not there, goes back with the parser's message, at most
  twice.
- **Free.** The same brief, and the instruction to write named Python checks over `inputs`,
  `sent`, `out` and `calls`. The checker admits a small pure subset (spec).

Both are asked for what must hold of *every* correct implementation, and told that a check that
rejects correct code is worse than none.

*Why the free arm:* without it a low figure cannot be read. It would be the language's or the
writer's fault, and entry 03 already shows the first is large.

*Alternative considered:* ask for plain-English statements, and have a second call translate
them. That says what the model wanted to say, but nothing could run it, so a model would have
to judge it.

### D3. What counts

For a set of statements on a node, over its recorded cases:
- a statement is **true**, **false** or **vacuous**, on the reference;
- a silent defect is **caught** if a true statement is broken in at least one case it shows in,
  as entry 03 counts, with the strict count (every case) beside it;
- **loud** defects are counted apart, as before.

A false statement catches nothing. That is generous to the writer: it assumes that someone finds
the statement false and drops it. So the unforgiving figure is given too, in which a node
with any false statement catches nothing.

The reference is the correct body by definition. Where a false statement looks right, the case
is listed in the entry and read, since the reference may be what is wrong. Nothing is
re-scored for it.

### D4. Outcomes

| | Outcome | Can come out otherwise |
|---|---|---|
| S1 (primary) | Mean over functions of silent defects caught, the free arm less the language arm | Zero or below, if the purpose does not hold the information |
| S2 | Caught beyond the mechanical rule, each arm | Zero, if the model only matches names |
| S3 | Share of statements false, and of nodes with one, each arm and the rule | From none to all |
| S4 | The language arm as a share of entry 03's ceiling | From none to all |
| S5 | What the free checks that catch something use, by form, sorted by a fixed table | Descriptive |

Every one is given per model, for all defects and for the mutation tool's alone. Beliefs, not
tests: a stated and a weak prior, updated by the run (`poc/belief.py`). The priors are written
into the registration with their reasons.

**What holds by construction:** the language arm cannot pass entry 03's ceiling except through a
literal that ceiling did not enumerate, and any such statement is listed.

### D5. Size

36 nodes (25 in `TS`, 11 in `B`), 2 arms, 2 models and 3 repetitions make 432 first calls, and
at most two repairs each. A repetition is a sample of the writer and not a new defect: beliefs
are over functions, and repetitions are averaged first. The time and the share of the weekly
window are measured in the pilot and stated before approval. No estimate is given here,
because nothing like these calls has been timed.

### D6. Pilot sets

`P` and `PA` (workspace) settle the prompts, the checker and the cost. Two of travel's writers
wrap the workspace pair of tools, as entry 03 says; they are marked and the figures given
without them as well.

### D7. The free check runs apart

It is text from a model, so it is parsed, held to a list of allowed syntax, and run in a child
process with a time limit and no inherited environment. This is discipline and not a sandbox,
and the entry says so. The confined tier would be stronger, at the cost of a Python
interpreter in it.

## Risks / Trade-offs

- **Little room in the language arm.** The rule leaves 7 of 65 defects between itself and the
  ceiling. S2 for that arm will be small whatever happens; S1 and S3 carry the run.
- **Most of `TS`'s defects are ours**, made by emptying and swapping arguments, which is what a
  pass-through statement breaks. The tool's own are 9 in `TS` and 30 in `B`.
- **One family of models.** The library was written by a Claude model too, so a writer may share
  its author's habits. That is a limit, and it could raise the figures.
- **Examples in the language reference teach the forms.** They use an invented node, but the
  model learns there that `sent.f == in0.f` exists. The free arm has no such hint.
- **If S1 is near zero**, the case for a richer language is weak, and the next step is the change
  experiment and not the grammar.

## Open Questions

1. **Run this, or go straight to reviewing changes?** The rule
   answers this run's easy half, so it is worth less than when it was first suggested. *Recommended: run it, with the free
   arm.* The change experiment needs contracts in its graphs, and this says who writes them and
   how far to trust them. Skipping it saves the time and leaves that experiment with contracts
   we wrote ourselves.
2. **Which sets?** *Recommended: travel, Slack and banking.* Feed triage and customer support have
   106 more silent defects, but no purpose text that someone else wrote, and 37 of feed
   triage's covered ones are in one function. They could be added with purposes written by a
   blind agent, labelled secondary.
3. **Whose purpose text?** *Recommended: AgentDojo's (D1).* The library's own is fuller and would
   lower the false share, by describing the body.
4. **Which models?** *Recommended: Opus 5.6 and Sonnet 5.6*, each reported alone. One model halves
   the cost and leaves "is it the model?" open.
5. **Is S1 the right lead?** *Recommended: yes.* It decides what to build next. Leading with S3
   would put the cost of contracts first, which matters more to a practitioner.
