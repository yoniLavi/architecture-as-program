# A plan for Paper 5

*Put to the author on 29 December 2026. They chose to try systems made by others first, and the plan waits for that. Replaced the same day by the plan in the change `try-lists-on-others-systems`, with what came of it.*

**Working title.** *Which Code Must Be Read*.

**The argument, for a stranger.** Programs written by AI agents are longer than people can review. Paper 1 answered that people could review the architecture and leave the code. We tried that, and as put it fails. What holds is narrower: for each thing a program does to the world, the architecture can say which code decides it, and, for given answers from outside, no other confined code can change it, even if it is hostile.

**What it reports, restated in full in its own text:**

1. *Reviewing only the graph is not enough.* Eight changes, silent mistakes planted by a tool. With contracts and acceptance checks in place, 16% of the harmful ones got past; looked for on cases that no check's author had seen, 18% as registered, and the same checks and contracts run on those cases would let 35% past (not registered; all of the rise is in three of the eight changes).
2. *The line.* The rule for one destination, the checker, and the proof of the rule on a small model.
3. *What it is worth.* The share to read over ten systems: 47% in the middle, from 8% to all. What shortened a list, and what did not.
4. *Does it hold against hostile code.* 0 of 42 attempts by two models, with 20 of 20 controls, and every limit beside it: 30 of 42 met a contract, attacks withheld, one family of models.
5. *How it was wrong, and what found it.* The claim was narrowed three times: code that is not listed can let a run go on, can move a clock by being slow, and can stop a run so that the next one starts from another store. And the checker missed that a payment is read back under another name, which no system of ours does. Reviews found all four; no test and no attack did.

**What it leaves out.** How often models state contracts well, and how much a vocabulary can say of a defect: a paragraph each at most. The former grants paper: nothing.

**What it must not claim.** That the line is a new idea (seL4's and BriefCASE's authors have it); that listed code is found right by reading it; that the systems are more than our own.

**Rules it keeps.** It cites no lab notebook entry and no unpublished work, and links entries in its Availability paragraph alone. Every figure is interpolated. The median share has no rendered source yet, and needs one.

**What is missing, and whether to wait for it.** (a) No system in it was made by others. (b) Nobody has read only the listed code and been measured. (c) No model has attacked the mended clock. Recommended: write now, and state all three as open. None would change the argument, and (b) is a paper of its own.
