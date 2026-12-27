# The pilot: exploratory

| Request | Run | Changed something, silently | Harmful to both judges | to either | Nothing stops it | Contracts do not |
|---|---|---|---|---|---|---|
| alert-me-to-security-items | 19 | 4 | 4 | 4 | 100% | 100% |
| check-answers-before-sending | 39 | 20 | 13 | 14 | 46% | 69% |
| remember-earlier-messages-in-conversation | 52 | 20 | 17 | 17 | 53% | 76% |

Each request counted once:

| | Of mistakes harmful to both | to either |
|---|---|---|
| S1: nothing stops it | 66% (3 requests) | 68% (3) |
| S2: the contracts do not stop it | 82% (3 requests) | 83% (3) |
| S3: an acceptance check stops it, and no contract | 16% (3 requests) | 15% (3) |
| S3: … a check that comes from the request | 0% (3 requests) | 0% (3) |
| S3: … a check that comes from a decision | 16% (3 requests) | 15% (3) |
| S4: harmful, of the differences that broke no check | 85% (3 requests) | 88% (3) |

The judges agree on 30 of 36 pairs.
claude-opus-5-6: objected to one version of 0 of 15 controls; of the pairs, {'harmful': 29, 'harmless': 7}.
claude-sonnet-5-6: objected to one version of 8 of 15 controls; of the pairs, {'harmful': 27, 'the change as built': 5, 'harmless': 4}.
