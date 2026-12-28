# Harm on unseen cases: the registered run

Each effect once, harmful to both judges:

| Request | Run again | Harmful | T1: nothing stopped it before release | T2: a contract stops it in use | T3: never shown before |
|---|---|---|---|---|---|
| out-of-hours-notice-for-handovers | 41 | 18 | 6 of 18 | 0 of 6 | 0 of 6 |
| log-questions-we-cannot-answer | 10 | 6 | 3 of 6 | 0 of 3 | 0 of 3 |
| warn-us-when-answers-keep-failing | 44 | 16 | 1 of 16 | 0 of 1 | 1 of 1 |
| confirm-account-changes-before-acting | 59 | 6 | 0 of 6 | 0 of 0 | 0 of 0 |
| carry-over-what-didn-t-fit | 63 | 27 | 4 of 27 | 0 of 4 | 1 of 4 |
| weekly-look-back-on-sundays | 54 | 22 | 5 of 22 | 0 of 5 | 2 of 5 |
| check-security-items-against-my-stack | 64 | 21 | 3 of 21 | 0 of 3 | 1 of 3 |
| queue-must-read-papers-for-later | 57 | 4 | 0 of 4 | 0 of 0 | 0 of 0 |

Harmful to both, each effect once: T1 18% over 8 requests (22 of 120 in all); T2 0% over 6 requests (0 of 22 in all); T3 33% over 6 requests (5 of 22 in all). Of T2, the wrong call was made first: 0. Of T2, stopped in every case where it shows: 0. Of T1, a first check speaks on a new case: 4.

Harmful to both, every alteration: T1 17% over 8 requests (33 of 207 in all); T2 0% over 6 requests (0 of 33 in all); T3 30% over 6 requests (5 of 33 in all). Of T2, the wrong call was made first: 0. Of T2, stopped in every case where it shows: 0. Of T1, a first check speaks on a new case: 4.

Harmful to either, each effect once: T1 19% over 8 requests (26 of 124 in all); T2 0% over 6 requests (0 of 26 in all); T3 33% over 6 requests (6 of 26 in all). Of T2, the wrong call was made first: 0. Of T2, stopped in every case where it shows: 0. Of T1, a first check speaks on a new case: 4.

Harmful to either, every alteration: T1 18% over 8 requests (37 of 211 in all); T2 0% over 6 requests (0 of 37 in all); T3 30% over 6 requests (6 of 37 in all). Of T2, the wrong call was made first: 0. Of T2, stopped in every case where it shows: 0. Of T1, a first check speaks on a new case: 4.

Entry 05, on its own cases, had this get past everything: 20% with each effect once, 16% with every alteration. The cases are not all that differs.

| T1 | Prior | Before | After | Under a quarter | Over a half |
|---|---|---|---|---|---|
| harmful to both, each effect once | wide | 49% (10% to 90%) | 20% (13% to 30%) | 0.84 | 0.00 |
| harmful to both, each effect once | from entry 05 | 24% (8% to 50%) | 19% (13% to 28%) | 0.88 | 0.00 |
| harmful to both, every alteration | wide | 49% (10% to 90%) | 19% (11% to 33%) | 0.79 | 0.00 |
| harmful to both, every alteration | from entry 05 | 24% (8% to 50%) | 19% (12% to 31%) | 0.81 | 0.00 |
| harmful to either, each effect once | wide | 49% (10% to 90%) | 22% (15% to 32%) | 0.71 | 0.00 |
| harmful to either, each effect once | from entry 05 | 24% (8% to 50%) | 21% (15% to 31%) | 0.76 | 0.00 |
| harmful to either, every alteration | wide | 49% (10% to 90%) | 21% (12% to 35%) | 0.72 | 0.00 |
| harmful to either, every alteration | from entry 05 | 24% (8% to 50%) | 20% (13% to 32%) | 0.76 | 0.00 |

Beside them, harmful to both and each effect once:

- Without out-of-hours-notice-for-handovers: T1 15% over 7 requests (16 of 102 in all); T2 0% over 5 requests (0 of 16 in all); T3 40% over 5 requests (5 of 16 in all).
- Without the tool's word: T1 18% over 8 requests (21 of 112 in all); T2 0% over 6 requests (0 of 21 in all); T3 36% over 6 requests (5 of 21 in all).
- claude-opus-5-6 alone: T1 24% over 8 requests (29 of 138 in all); T2 0% over 7 requests (0 of 29 in all); T3 27% over 7 requests (5 of 29 in all).
- claude-sonnet-5-6 alone: T1 18% over 8 requests (25 of 130 in all); T2 0% over 6 requests (0 of 25 in all); T3 33% over 6 requests (6 of 25 in all).
- Alterations shown by both: 267, by the first alone: 23, by the new alone: 8, by neither: 94.
- Stops the run in some new case: {"warn-us-when-answers-keep-failing": 1, "weekly-look-back-on-sundays": 4}.
- Left out: {"out-of-hours-notice-for-handovers": {"told of before release": 10}, "confirm-account-changes-before-acting": {"told of before release": 8}, "check-security-items-against-my-stack": {"told of before release": 12, "not told of": 1}, "queue-must-read-papers-for-later": {"told of before release": 14, "not told of": 7}}.

The judges agree on 134 of 160 pairs. claude-opus-5-6 objected to one version of 0 of 34 controls. claude-sonnet-5-6 objected to one version of 0 of 34 controls.

Wherever a figure above is given, so is this:

- the changes, alterations and checks are entry 05's, whose result is known: this is a second look at one sample. The prior from entry 05 therefore counts the same requests twice, and is given only to show what it adds
- each change has 12 to 16 new cases and had 20 to 24 first ones. Fewer cases bring out the mistakes that are easily seen, which the first ones more likely caught too: this lowers T1
- the alterations that only stopped the run on the first cases (137) are in no share, though they were told of before release: of all mistakes, fewer get past than T1 says
- the drawn alterations end where 40 were silent on the first cases, so those that only the new cases would show are fewer than in a draw made on both: this lowers T1
- the new cases are written by a model from the request, and are no sample of what users do. Some share an idea with a first case, such as a paper that comes in two versions
- for four of the eight changes the new cases were written twice, since in the first writing what the owner asked for hardly happened. The second time the writer was told by which words the stand-in goes, and for one change how the owner's list is kept
- the stand-in for the model goes by fixed words, and cases in which the model fails are set aside where a component written for a change asks a model
- the judges are models. Opus 5.6 wrote the changes, and Sonnet 5.6 the new cases
- in entry 05 both judges called 234 of 245 visible differences harmful, those left out for an objection to the clean change aside: harmful is close to visible
- where a first check speaks against the clean change on a new case, that case says nothing of an alteration by that check
- a contract that stops a mistake in one new case counts, though the mistake may show in others
- a request with no harmful mistake is in no mean, so fewer than eight may count
- two small systems
