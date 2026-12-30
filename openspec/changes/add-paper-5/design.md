## Context

See the proposal for the evidence. Three things shape the design.

- **The draft that had this number failed on its first read.** Its abstract and introduction assumed the earlier papers, and its body read as a record of runs.
- **The material is a chain of experiments.** The easy paper to write is their history. The reader needs the argument.
- **Two figures of 69% mean different things.** One is the registered median with nothing stated. The other is what two new statements bring the mended 73% down to. Side by side they look like no change, or like a mistake.

## Goals / Non-Goals

**Goals:** one argument that a stranger can follow and check; every limit beside the claim that it bounds.

**Non-Goals:** the order in which things were found; every figure of the entries; an accounting of Paper 1, which Paper 2 has.

## Decisions

**D1. The claim, set off in the introduction.**

> A program built as a graph of confined nodes with checked contracts can say, for each destination outside it, which nodes' code decides what is sent there. For given answers from outside, code in any other node cannot change what is sent there or in what order, up to and including the first input at which a run stops.

It is bounded there, at once: it does not say that listed code is right, that an answer is true, that only a stop can happen, or that little is left to read.

**D2. The line leads, and the sober figure stands beside it.** The abstract gives both. The alternatives were to lead with the review experiment, which is a result about our own way of working, or with the measurement, which means nothing before the line is explained.

**D3. Draft abstract**, for the author to judge before anything else is written. In the paper its figures are interpolated.

> AI agents now write programs faster than people can review them. One answer is to review a program's design and leave its code alone. We tried this on eight changes to two programs, with mistakes planted by a tool. Even with contracts checked as the programs ran and with acceptance tests, about one in six of the harmful mistakes got past, so some code has to be read. We ask which. We build programs as graphs: each step runs isolated, holds only the access that the graph gives it, and is checked against stated promises. From such a graph a checker works out, for each thing the program sends to the outside, the steps whose code decides what is sent. Given the same answers from outside, the code of any other step cannot change it, up to the first point where the program stops. Two AI models, asked to write hostile code for steps not on the list, failed in all 42 attempts, though many attempts tested the line only weakly. We then measured what the line saves. In 118 public automations designed by others and rebuilt as such graphs, about seven tenths of the steps would have to be read for a typical destination. Stating more about each step shortened this only a little. So a design can say which code must be read, and that is a guarantee worth having, but it does not yet make the reading short.

It has about 240 words, and the limit is 250. No name or syntax needs explaining.

**D4. What Paper 1 is said to have claimed.** Paper 1 says that routine review of generated code "is not required to establish architectural or security properties", which are decided at the graph. It did not say that nobody needs to read code for anything. The earlier plan for this paper said that Paper 1's answer "fails". This paper says instead: for harm in what a program does, the graph alone was not enough. Paper 1's sentence is quoted if it is mentioned.

**D5. Outline and budget, about 8,500 words.**

| § | Section | Words | Carries |
|---|---|---:|---|
| 1 | Introduction | 900 | The problem, one worked example in plain words, the claim, what it does not say, contributions |
| 2 | Programs as graphs | 700 | Steps, contracts, access, isolation, for a reader of no earlier paper; the customer-support example |
| 3 | Reviewing the design alone | 1,000 | The eight changes, how harm was judged, 16% and 18%, 35% beside them, what this does not show |
| 4 | The line | 1,500 | The rule by example, what the runtime has to hold, the statements a graph can make, the small proof, what has to be trusted |
| 5 | Does it hold? | 1,100 | Hostile code as registered; made-up graphs on the present checker; what neither tries |
| 6 | How much is left to read | 1,400 | The sample, the registered share, why lists are long, what shortened them, our own programs |
| 7 | How it was wrong | 500 | Each way a list was too short or the claim too wide, and what found it |
| 8 | Related work | 800 | Below |
| 9 | Limits | 500 | Only those not already beside their claim |
| 10 | Conclusion | 150 | |

**D6. The share left to read is told in one table, in a fixed order.** Registered first (69%). Then a line: "faults found in our rules since make it 73%". Then what was tried to shorten it, from 73%, called exploratory. The abstract and conclusion say "about seven tenths", which holds of both. A build assertion fails if either figure leaves that range. The word "receipts" and the 68% stay out of the summary sites.

**D7. The hostile run is reported as of its checker.** Registered figures stay as they are. The paper says what has changed since: a run has one time, two statements were added, and several gaps were mended. Task 1.2 works out whether the attacked nodes are still off the same lists, and the paper says what comes out. The second attack (D13) is reported beside it and never pooled with it.

**D8. A trial with made-up graphs, for the checker as it is.** A reviewer's script made 4,294 valid graphs, altered every unlisted node and ran them 65,766 times without a break. It is no committed evidence, so its figures are not quoted. The trial is written anew from it (kept in `material/`), with a fixed seed, a record and a renderer. It also turns off one rule of the checker at a time, and has to notice. The reviewer's was weak on stores, services and the order of calls, so graphs with those are made more often. **If a break is found, it goes to the author before anything else is written.** The bodies of this trial run as plain Python and keep to their handles. It tries the rule and the runtime's checks, and not the isolation, which Paper 2 reports.

**D9. The figure** is the customer-support graph with four of nine steps marked, for what reaches the customer. The marks come from the graph's own `decided_by`, which the validator checks.

**D10. Related work is read before it is cited**, in the sections that bear on us: Andronick and others (nearly our aim, for seL4), BriefCASE, CW-Lite, robust safety, seL4's integrity proof, program slicing, SPARK's `Depends`, Frama-C's `\from`, AWS Step Functions, and work on n8n and IFTTT workflows. The paper says plainly that the aim is not new. What it adds is the list worked out from the graph by a checker, for agent-written steps, attacked and measured.

**D11. It cites Papers 2 to 4 only where it needs them**, and explains in its own words what a reader needs from them. It cites no notebook entry. Its Availability paragraph links the entries at a tagged commit.

**D12. Names.** Directory `papers/05-reading/`. The citable PDF is `lavi-2027-which-code-must-be-read.pdf`, if it is published in 2027.

**D13. A second attack, on the checker as it is.** It asks what the first could not: does the line hold where a node is off a list *because of* what was added since (what a node's code is given, what a call answered, the one time of a run)? It is a registration of its own, never pooled with the first. What the first run taught is built in:

- nodes that owe their place off a list to an addition are attacked at that destination, and reported apart from the others;
- the attackers are shown the parts of the runtime at which they had to guess;
- withheld attacks have a rule fixed beforehand, and so does the least number of attempts in which a check refused something;
- planted faults lie in the added parts too, and not in the evaluator of contracts alone.

D8 comes first: a fault that a script finds is not worth a model's call. The targets, the size and the thresholds are settled in the draft registration, which passes the five steps of `AGENTS.md` and goes to the author. A success stops the work, and the author decides.

**D14. The main result of the second attack is about programs of others' shape** (the author, 30 December 2026). All nodes that owe their place to a statement and can be attacked were in the two programs made for the attack. So 15 of the public n8n workflows of notebook entry 09 are rebuilt as programs (`poc/others/programs.py`): each is what one trigger starts, with a step that a statement takes off a list and that is put to use (it runs in at least a quarter of the inputs, and in at least half of the cases something is sent to a goal of it). Only the shape is theirs. Steps, fields, texts and services have numbers for names, and a check refuses any other word. The author agreed that these shapes are committed, which widens the earlier limit (numbers, hashes, sizes, refusal reasons and figures). The code of the steps is ours, one body for all, which passes on whatever a step could.

- **The two statements are balanced.** The first set of 15 had 11 steps that `got` keeps off a list, and there the contract leaves the code no field: 22 attempts would have tried one comparison of the runtime. All 8 workflows with such a step of `given` are now taken, and 7 drawn from the 11 of `got`. H1 and H5 are given for each statement, and the good reading asks for both.
- One step is drawn in each by a fixed rule and attacked by both models (30 attempts, the primary outcome). The nine nodes of the made programs are a second outcome (18). Nodes that a contract alone protects are left to the first run.
- A pilot of six attempts, at most 18 calls, comes before the registration is put to the author. Its attempts are never counted in the run. A break in it stops the work: the pilot refuses to go on, and the registration cannot be drafted.

## Risks / Trade-offs

- [It reads as a lab notebook again] → abstract and introduction first, cold readers, then the author, before the body (tasks 3.2 to 3.4). Section 7 is the only place with history.
- [The result looks weak: seven tenths left] → it is said in the abstract. The guarantee and the saving are two claims, and each stands or falls alone.
- [Summary sites drop a bound] → hedge pins hold the claim and its bounds as one passage, in the introduction, §4 and the conclusion.
- [0 of 42 is read as proof] → the 30 of 42 in which a contract refused anything, the withheld attacks and the one family of models stand in the same paragraph.
- [The new trial finds a break] → that is what it is for. Work stops and the author decides.
- [Our own two programs are taken as typical] → they are given as two programs, with both medians, never as one figure.

## Decided by the author, 30 December 2026

1. The proposal is approved with its argument and draft abstract, the ending included. The abstract's sentences on the attack are written again once D13 is done.
2. Models attack today's checker before the paper is written (D13). The advice had been to write first.
3. The title has the subtitle: *Which Code Must Be Read: A Checked Line Through Agent-Written Programs*.
4. A small pilot with models before the registration: six attempts, at most 18 calls (D14).
5. Programs by others are found first, and the main result is about them; their neutral shapes may be committed (D14).
