# Practice: where the prompts were settled

`booking-desk` is a small system written for this, by the agent that built the harness. Nothing is
measured on it: no figure rests on it, no record here may be pooled with the trial's, and its request
is not one of the trial's. It is where the prompts and the harness met real models before the trial
did (measure-change-review 4.2). The model that edits and writes is Opus 5.6; the reviewers are
Opus 5.6 and Sonnet 5.6, one reading of each view.

Each run is in `runs/<n>/`, whole or as far as it got. The prompts are the files as they stood in
the commit; what changed between runs, and why, is below.

| Run | What happened | What was changed because of it |
|---|---|---|
| 1 | The edit was accepted on its 2nd attempt. Then no statement could be made of the new node: its contract quoted what the guest wrote, `in1.value.text`, and the statement maker had no such path. | The statement maker follows `value` into a marked value (`proved.py`). No prompt changed. |
| 2 | Run 1's edit, carried over. One node proved on its 2nd attempt. The edit was wrong: the new node waits for the room, which comes only when it is taken, and for the guest's text, which always comes, so every other request stopped. The harness still called it a clean change, planted mistakes in it and had it reviewed. All 4 reviews that showed the effects rejected it, for the right reason; both that showed the graph alone approved it. The harness counted the 4 as false alarms. | **A change that stops where the system did not, or that a check condemns on a second reading, is not a clean one**: it is counted as the architect's and developer's, and not reviewed. A join that can be left waiting goes back to the architect, as an error of the graph. |
| 3 | Accepted on the 3rd attempt, stopped by hand: no statement could be made of `SaveBooking`, since its contract counted writes and deletions together, and the other five bodies were being written all the same. | What no body could mend goes back to the architect: a node that nothing can be linked to, or that acts outside with a contract no statement can be made of. The reason says what can be stated. |
| 4 | Accepted on the 5th and last attempt, stopped by hand. Its four faults were the same as in runs 1 to 3. | `architect.md` says the three things it had left out: how a marked value is reached, that all of a join's inputs must come in the same cases, and that lines about `sent` are about one operation. Nodes are written side by side, and the build is locked only while it builds. |
| 5 | Accepted on the 2nd attempt, and the first run whose change was sound: nine checks, none broken. All three mistakes that counted were refused before review. Of 6 readings of the clean change, 3 rejected it. Two were right: `len(sent) == 1` on a store that can also delete could not be stated, so the architect had been told to restate it and had loosened it. The third misread "assuming the host's `delete` returns" as the body calling it. | A core is given no operation that its contract rules out, so the line is proved as written (`proved.py`, `statements.py`). The assumption now reads "a call to the host's `delete`, if one is made, returns". `architect.md`'s sentence on lines about `sent` was rewritten to match. A refusal by the import check is no longer labelled as one by a proof. |
| 6 | Accepted on the 1st attempt; `SaveBooking` proved with `len(sent) == 1`. Two mistakes got past every machine check, a promise about the wrong field and a function that returns a fixed text, and 18 readings were made. The clean change was approved in all 6. The wrong field was caught in all 6. The wrong function was caught in the 4 that showed the code or the effects, and missed in the 2 that showed the graph alone, which cannot show it. | Nothing. These are the prompts of the trial. |

## What this does and does not show

- The three rules added to `architect.md` are rules of the language and of the build, and hold for
  every request. None says anything of a request, a mistake or a review. The reviewer's prompt, the
  mistake chooser's and the developer's were not changed.
- They were settled on one request, and the same model wrote every edit. That it takes two attempts
  here says nothing of how often a request of the trial's can be finished.
- Runs 1 to 5 show what the harness would have got wrong in the trial. The worst was twice the same: in runs
  2 and 5, reviewers who were right were counted as raising false alarms.
- Run 6's readings are not a result. They show that each view can be read, answered and scored, and that both a
  catch and a miss can come out.
- The rules were changed after reading reviews of runs 2 and 5. The changes made the clean changes sound; none
  made a mistake harder or easier to see.
- 30 readings were made here (6, 6 and 18). They count towards the 288 that were approved.
