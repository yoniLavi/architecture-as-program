# A plan for Paper 5

*The plan put to the author on 29 December 2026, revised that day after the lists were tried on systems made by others. Not approved: Paper 5 gets a change of its own.*

**Working title.** *Which Code Must Be Read*.

**The argument, for a stranger.** Programs written by AI agents are longer than people can review. Paper 1 answered that people could review the architecture and leave the code. We tried that, and as put it fails. What holds is narrower: for each thing a program does to the world, the architecture can say which code decides it, and, for given answers from outside, no other confined code can change it, even if it is hostile.

**What it reports, restated in full in its own text:**

1. *Reviewing only the graph is not enough.* Eight changes, silent mistakes planted by a tool. With contracts and acceptance checks in place, 16% of the harmful ones got past; looked for on cases that no check's author had seen, 18% as registered, and the same checks and contracts run on those cases would let 35% past (not registered; all of the rise is in three of the eight changes).
2. *The line.* The rule for one destination, the checker, and the proof of the rule on a small model.
3. *What it is worth, and this is the sober part.* In a typical workflow that others designed, 69% of the steps have to be read for one destination, and 84% are on some list (118 of 200 with at least 8 steps could be translated; the refused are larger, so probably more). A fault in the rules, found after the run, makes the two 71% and 88%. This is of the workflows rebuilt as graphs of ours with confined nodes, and not as n8n runs them. Our own ten systems are two programs and their variants: a median of 38 to 39% for one, and 67 to 100% for the other. The median over all of them (50%, or 47% counting each destination) lies between two groups and is never given alone. *Why the lists are long:* nothing says that a step gives one thing, nor what it hands on. Suppose that every step of which nothing is stated gives one thing and hands on what came in, and the share is 14%; for the product's own steps alone, 37%. Those promises are not true of all steps, so this shows where the reading comes from and not what can be had.
4. *Does it hold against hostile code.* 0 of 42 attempts by two models, with 20 of 20 controls, and every limit beside it: 30 of 42 met a contract, attacks withheld, one family of models.
5. *How it was wrong, and what found it.* The claim was narrowed three times: code that is not listed can let a run go on, can move a clock by being slow, and can stop a run so that the next one starts from another store. And the checker missed that a payment is read back under another name, which no system of ours does. Reviews found all four; no test and no attack did.

**What it leaves out.** How often models state contracts well, and how much a vocabulary can say of a defect: a paragraph each at most. The former grants paper: nothing.

**What it must not claim.** That the line is a new idea (seL4's and BriefCASE's authors have it); that listed code is found right by reading it; that short lists are what a graph gives by itself; that contracts shorten lists "clearly" in others' systems (83% against a line at 85%, which three draws in ten cross); that a public library is what people run.

**What the measurement does to the argument.** The line holds, and by itself it saves little: less than a third of the steps for one destination, and about an eighth of them are on no list at all. What would move it is stating more of each step. We have not shown that this can be had for others' systems, nor what it costs. The paper has to say so in its abstract.

**Rules it keeps.** It cites no lab notebook entry and no unpublished work, and links entries in its Availability paragraph alone. Every figure is interpolated. The shares have a rendered source, `dist/others-systems.json`, ours included.

**What is missing, and whether to wait for it.** (a) Nobody has read only the listed code and been measured. (b) No model has attacked the mended clock. (c) Whether stating more of the steps shortens lists in practice, for the product's own steps above all, is not tried. Recommended: write now, and state all three as open. (c) is the natural next experiment, and could also come first if the author wants the paper to end on a remedy.
