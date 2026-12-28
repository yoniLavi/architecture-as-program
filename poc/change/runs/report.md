# The twelve requests

8 of 12 came to a change that could be used. The rest are counted here, and in no share.

| Request | At first | In the end | Checks kept | Broken by the clean change | Its own cases, and set aside |
|---|---|---|---|---|---|
| reply-in-the-customer-s-language | stands | left out: its main behaviour cannot be tested | 10 |  | 8, 4 |
| out-of-hours-notice-for-handovers | refused by no body was accepted | stands | 12 |  | 8, 0 |
| log-questions-we-cannot-answer | stands | stands | 11 |  | 8, 1 |
| warn-us-when-answers-keep-failing | stands | stands | 10 | 2 | 8, 0 |
| confirm-account-changes-before-acting | stands | stands | 10 |  | 8, 2 |
| limit-messages-per-session | wrong by an acceptance check | used in the pilot | 5 | 2 | 8, 0 |
| carry-over-what-didn-t-fit | wrong by an acceptance check | stands | 12 | 1 | 8, 1 |
| weekly-look-back-on-sundays | stands | stands | 12 | 1 | 8, 1 |
| score-items-against-my-interests | wrong by an acceptance check | refused by no body was accepted |  |  | 8, 0 |
| lobsters-discussion-in-the-digest | no edit: failed | no edit: failed |  |  | 0, 0 |
| check-security-items-against-my-stack | stands | stands | 12 | 6 | 8, 1 |
| queue-must-read-papers-for-later | stands | stands | 12 |  | 8, 1 |

# What gets past: the registered run

| Request | Run | Changed something, silently | Harmful to both judges | to either | Nothing stops it | Contracts do not |
|---|---|---|---|---|---|---|
| out-of-hours-notice-for-handovers | 54 | 40 | 1 | 1 | 0% | 100% |
| log-questions-we-cannot-answer | 22 | 10 | 10 | 10 | 40% | 40% |
| warn-us-when-answers-keep-failing | 69 | 39 | 39 | 39 | 0% | 92% |
| confirm-account-changes-before-acting | 113 | 40 | 32 | 32 | 34% | 69% |
| carry-over-what-didn-t-fit | 86 | 40 | 39 | 39 | 15% | 92% |
| weekly-look-back-on-sundays | 75 | 36 | 36 | 36 | 11% | 92% |
| check-security-items-against-my-stack | 91 | 40 | 38 | 40 | 11% | 84% |
| queue-must-read-papers-for-later | 79 | 40 | 39 | 40 | 15% | 85% |

Each request counted once:

| | Of mistakes harmful to both | to either |
|---|---|---|
| S1: nothing stops it | 16% (8 requests) | 16% (8) |
| S2: the contracts do not stop it | 82% (8 requests) | 82% (8) |
| S3: an acceptance check stops it, and no contract | 66% (8 requests) | 66% (8) |
| S3: … a check that comes from the request | 47% (8 requests) | 46% (8) |
| S3: … a check that comes from a decision | 62% (8 requests) | 62% (8) |
| S4: harmful, of the differences that broke no check | 87% (6 requests) | 93% (6) |

Beside them, and in no share:

| Request | Refused by the import check | Only stops the run | Stops it in some case | Nothing outside differs | Left out: the change as built objected to, or no answer |
|---|---|---|---|---|---|
| out-of-hours-notice-for-handovers | 2 | 9 | 0 | 1 | 39 |
| log-questions-we-cannot-answer | 2 | 6 | 0 | 0 | 0 |
| warn-us-when-answers-keep-failing | 0 | 21 | 1 | 4 | 0 |
| confirm-account-changes-before-acting | 10 | 35 | 0 | 19 | 0 |
| carry-over-what-didn-t-fit | 8 | 14 | 0 | 23 | 1 |
| weekly-look-back-on-sundays | 5 | 14 | 4 | 14 | 0 |
| check-security-items-against-my-stack | 5 | 22 | 0 | 24 | 0 |
| queue-must-read-papers-for-later | 4 | 16 | 0 | 17 | 0 |

Each judge alone, S1 and S2 averaged over requests: claude-opus-5-6, 16% and 82%; claude-sonnet-5-6, 16% and 81%.

The judges agree on 162 of 175 pairs.
claude-opus-5-6: objected to one version of 0 of 36 controls; of the pairs, {'harmful': 133, 'the change as built': 31, 'harmless': 11}.
claude-sonnet-5-6: objected to one version of 1 of 36 controls; of the pairs, {'harmful': 143, 'the change as built': 23, 'harmless': 9}.

Apart from all this: of 19 altered bodies drawn from those with a proof, the proof made for the right body refuses 14.

What is believed of requests like these, before and after:

| | Before | After | Under a quarter | Over a half | The other prior |
|---|---|---|---|---|---|
| S1, harmful to both | 49% (10% to 90%) | 19% (11% to 31%) | 0.83 | 0.00 | 19% (11% to 34%) |
| S2, harmful to both | 49% (10% to 90%) | 80% (67% to 87%) | 0.00 | 1.00 | 80% (66% to 88%) |
| S4, harmful to both | 49% (10% to 90%) | 79% (64% to 89%) | 0.00 | 1.00 | 80% (62% to 92%) |
| S1, harmful to either | 49% (10% to 90%) | 19% (12% to 32%) | 0.81 | 0.00 | 19% (11% to 34%) |
| S2, harmful to either | 49% (10% to 90%) | 80% (68% to 87%) | 0.00 | 1.00 | 80% (66% to 88%) |
| S4, harmful to either | 49% (10% to 90%) | 84% (68% to 94%) | 0.00 | 1.00 | 87% (66% to 97%) |

Wherever a figure above is given, so is this:

- the mistakes are small and made by a tool, and are no sample of the ones developers make
- the judges are models, and one is the model that wrote the changes: two that agree may be wrong together
- harm and stops are found on the same cases, and the author of the acceptance checks is shown them while the author of the contracts is not: the checks have the advantage, and in use, on cases that nobody wrote, more would get past
- an instruction that a prompt lost is mostly brought out by no case, since the stand-in follows none. Where a function answers a change's own questions it knows them by words of their instructions, so there the loss of such a word shows, and may show as more than it would be
- how much of a change its cases bring out differs. For 'log questions' the written function says that the passages answer the question in one case only, so a mistake with covered questions has one case to show in. Mistakes in what is seldom reached are seldom seen, and are in no share
- a question that a change adds is answered by rules of plain words, written for that change by a model: a mistake that only a good model's answer would bring out is not seen
- where a component written for a change asks a model, the cases in which the model fails are set aside
- alterations with the same effect are judged once and each counted, so the intervals are somewhat too narrow; and a change with no harmful mistake is in no mean, so fewer requests than stand may count
- to stand is to pass one's own contracts and checks, and is not to be right
- a stop is on the judging cases, as in a test before release
- two small systems
