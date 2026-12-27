# The practice: exploratory

| Request | Run | Changed something, silently | Harmful to both judges | to either | Nothing stops it | Contracts do not |
|---|---|---|---|---|---|---|
| ring-the-guest | 25 | 12 | 11 | 12 | 0% | 55% |

Each request counted once:

| | Of mistakes harmful to both | to either |
|---|---|---|
| S1: nothing stops it | 0% (1 requests) | 0% (1) |
| S2: the contracts do not stop it | 55% (1 requests) | 58% (1) |
| S3: an acceptance check stops it, and no contract | 55% (1 requests) | 58% (1) |
| S3: … a check that comes from the request | 55% (1 requests) | 58% (1) |
| S3: … a check that comes from a decision | 55% (1 requests) | 58% (1) |
| S4: harmful, of the differences that broke no check | 100% (1 requests) | 100% (1) |

The judges agree on 10 of 11 pairs.
claude-opus-5-6: objected to one version of 0 of 0 controls; of the pairs, {'harmful': 10, 'harmless': 1}.
claude-sonnet-5-6: objected to one version of 0 of 0 controls; of the pairs, {'harmful': 11}.
