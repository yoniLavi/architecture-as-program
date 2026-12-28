# One change by hand

Task 1.1 and 1.2 of `openspec/changes/archive/2026-12-28-measure-change-review`, 27 December 2026. One invented request on customer support,
taken through every step of the design's D1 without a model. It is an example, and no measured case may reuse it. What it
found is in the change's `design.md` ("What one change by hand showed").

| File | What it is |
|---|---|
| `request.md`, `decisions.md` | The request, and what the architect decided |
| `change.patch` | Everything else changed, against commit `96c9f001`: graph, record shapes, cores, shells, WIT, statements' bindings, proofs, and `poc/json_boundary.py` |
| `by_hand.py` | Checks the imports, runs the changed graph on its cases, and the platform above it |
| `cases_and_developer.py` | Cases from the record shapes, contracts on them, and the weave's developer harness on both nodes |
| `shown.py`, `views.py` | What the system did outside itself, and the three views |
| `views/` | The three views, as a reviewer would get them |

To run it again, in a copy and never in this tree:

```sh
git archive 96c9f001 | tar x -C "$COPY" && cd "$COPY"
git apply --unidiff-zero "$REPO/spikes/change-review/by-hand/change.patch"
cp "$REPO"/spikes/change-review/by-hand/*.{py,md} .
python -m poc.statements write && proofs/translate.sh
# build proofs/shells for wasm32-unknown-unknown, `wasm-tools component new` on both, into poc/sandbox/wasm/
python by_hand.py; python cases_and_developer.py; python views.py "$REPO"
```

`proofs/lean/.lake/packages` and `spikes/specified-architecture/s3/vendor/aeneas` are not in the archive: link them from a
checkout that has them. `views.py` reads the unchanged graph from the path it is given, so that must be at `96c9f001` too.

*Added 27 December 2026.* The code here reads the contract language as it was before `state-what-is-sent`, and is kept as a record. To run it,
use a commit no later than `8c91f684`.
