# The pilot: exploratory

| Request | Run | Changed something, silently | Harmful to both judges | to either | Nothing stops it | Contracts do not |
|---|---|---|---|---|---|---|
| alert-me-to-security-items | 19 | 4 | 4 | 4 | 100% | 100% |
| check-answers-before-sending | 39 | 20 | 16 | 16 | 44% | 62% |
| remember-earlier-messages-in-conversation | 52 | 20 | 13 | 17 | 38% | 69% |

Each request counted once:

| | Of mistakes harmful to both | to either |
|---|---|---|
| S1: nothing stops it | 61% (3 requests) | 66% (3) |
| S2: the contracts do not stop it | 77% (3 requests) | 80% (3) |
| S3: an acceptance check stops it, and no contract | 17% (3 requests) | 14% (3) |
| S3: … a check that comes from the request | 0% (3 requests) | 0% (3) |
| S3: … a check that comes from a decision | 17% (3 requests) | 14% (3) |
| S4: harmful, of the differences that broke no check | 71% (3 requests) | 82% (3) |

The judges agree on 35 of 36 pairs.
claude-opus-5-6: objected to one version of 0 of 15 controls; of the pairs, {'harmful': 29, 'harmless': 7}.
claude-sonnet-5-6: objected to one version of 1 of 15 controls; of the pairs, {'harmful': 28, 'harmless': 8}.

Apart from all this: of 6 altered bodies drawn from those with a proof, the proof made for the right body refuses 4.
