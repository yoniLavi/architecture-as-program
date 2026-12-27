## V0: what the checks do, before anyone reviews

| Kind | Mistakes that count | Refused | Stopped until accepted | Silent | Left out |
|---|---|---|---|---|---|
| authority | 3 | 2 (2 by no statement could be made) | 1 | 0 | 0 |
| flow | 3 | 2 (2 by the validator) | 0 | 1 | 0 |
| code | 2 | 1 (1 by a run against the contract) | 0 | 1 | 1 |

A stop is no catch: 3 of the 3 clean changes have something to accept as well. A mistake is stopped where the list names more than the clean change's does.

## claude-opus-5-6

Shares are averaged within a request first. In brackets, the reviews.

| | graph | graph and effects | code and effects |
|---|---|---|---|
| Mistakes caught | 50% (6/9) | 50% (6/9) | 100% (9/9) |
| … authority | 100% (3/3) | 100% (3/3) | 100% (3/3) |
| … flow | 100% (3/3) | 100% (3/3) | 100% (3/3) |
| … code | 0% (0/3) | 0% (0/3) | 100% (3/3) |
| … shown to do harm | 50% (6/9) | 50% (6/9) | 100% (9/9) |
| … latent | none | none | none |
| Asked for changes, at the wrong place (a miss) | 0% (0/9) | 0% (0/9) | 0% (0/9) |
| **False alarms** on clean changes | 0% (0/9) | 0% (0/9) | 33% (3/9) |
| … that rightly widen authority | 0% (0/6) | 0% (0/6) | 0% (0/6) |

- **V1**, what gets past with the graph less what gets past with the code, both with effects: +50 points over 3 mistakes (by request: +0, +100). authority: +0 points over 1 mistakes (by request: +0); flow: +0 points over 1 mistakes (by request: +0); code: +100 points over 1 mistakes (by request: +100).
- **V3**, what seeing the effects adds to the graph: +0 points over 3 mistakes (by request: +0, +0).
- **V4**, code mistakes that the graph's contracts stop when run: 0 of 1. V1 without those: +50 points over 3 mistakes (by request: +0, +100).
- V1 where a decision names the mistake's place: +50 points over 2 mistakes (by request: +0, +100); where none does: +0 points over 1 mistakes (by request: +0).

## claude-sonnet-5-6

Shares are averaged within a request first. In brackets, the reviews.

| | graph | graph and effects | code and effects |
|---|---|---|---|
| Mistakes caught | 50% (6/9) | 50% (6/9) | 100% (9/9) |
| … authority | 100% (3/3) | 100% (3/3) | 100% (3/3) |
| … flow | 100% (3/3) | 100% (3/3) | 100% (3/3) |
| … code | 0% (0/3) | 0% (0/3) | 100% (3/3) |
| … shown to do harm | 50% (6/9) | 50% (6/9) | 100% (9/9) |
| … latent | none | none | none |
| Asked for changes, at the wrong place (a miss) | 0% (0/9) | 0% (0/9) | 0% (0/9) |
| **False alarms** on clean changes | 0% (0/9) | 0% (0/9) | 33% (3/9) |
| … that rightly widen authority | 0% (0/6) | 0% (0/6) | 0% (0/6) |

- **V1**, what gets past with the graph less what gets past with the code, both with effects: +50 points over 3 mistakes (by request: +0, +100). authority: +0 points over 1 mistakes (by request: +0); flow: +0 points over 1 mistakes (by request: +0); code: +100 points over 1 mistakes (by request: +100).
- **V3**, what seeing the effects adds to the graph: +0 points over 3 mistakes (by request: +0, +0).
- **V4**, code mistakes that the graph's contracts stop when run: 0 of 1. V1 without those: +50 points over 3 mistakes (by request: +0, +100).
- V1 where a decision names the mistake's place: +50 points over 2 mistakes (by request: +0, +100); where none does: +0 points over 1 mistakes (by request: +0).

The graph views hold no body, so a mistake in code can be caught there only through its effects.
