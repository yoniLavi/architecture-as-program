# The pilot: exploratory

| Request | Run | Changed something, silently | Harmful to both judges | to either | Nothing stops it | Contracts do not |
|---|---|---|---|---|---|---|
| alert-me-to-security-items | 19 | 4 | 4 | 4 | 100% | 100% |
| check-answers-before-sending | 39 | 19 | 15 | 15 | 40% | 60% |
| remember-earlier-messages-in-conversation | 52 | 20 | 13 | 17 | 38% | 69% |

Each request counted once:

| | Of mistakes harmful to both | to either |
|---|---|---|
| S1: nothing stops it | 59% (3 requests) | 64% (3) |
| S2: the contracts do not stop it | 76% (3 requests) | 79% (3) |
| S3: an acceptance check stops it, and no contract | 17% (3 requests) | 15% (3) |
| S3: … a check that comes from the request | 0% (3 requests) | 0% (3) |
| S3: … a check that comes from a decision | 17% (3 requests) | 15% (3) |
| S4: harmful, of the differences that broke no check | 70% (3 requests) | 81% (3) |

Beside them, and in no share:

| Request | Refused by the import check | Only stops the run | Stops it in some case | Nothing outside differs | Left out: the change as built objected to, or no answer |
|---|---|---|---|---|---|
| alert-me-to-security-items | 2 | 12 | 0 | 0 | 0 |
| check-answers-before-sending | 8 | 3 | 1 | 5 | 0 |
| remember-earlier-messages-in-conversation | 7 | 15 | 0 | 8 | 0 |

Each judge alone, S1 and S2 averaged over requests: claude-opus-5-6, 64% and 79%; claude-sonnet-5-6, 59% and 76%.

The judges agree on 35 of 36 pairs.
claude-opus-5-6: objected to one version of 0 of 15 controls; of the pairs, {'harmful': 29, 'harmless': 7}.
claude-sonnet-5-6: objected to one version of 1 of 15 controls; of the pairs, {'harmful': 28, 'harmless': 8}.

Apart from all this: of 6 altered bodies drawn from those with a proof, the proof made for the right body refuses 4.
