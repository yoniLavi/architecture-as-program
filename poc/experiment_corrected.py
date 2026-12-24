"""B's seeded half again, after the run, with a fault of the harness mended (weave 8.1).

    python -m poc.experiment_corrected

**Post hoc, with every result in view** (the author's choice, 24 December 2026: report the
registered figures and these, and trust these). `poc/observe.py` took a payload that is
not JSON for a node's output, where the graph's own adapter raises and the run fails. So
bodies that only fail were counted as silent. The review after the fifth registration
found it. Only the library sets pass through that code: F's nodes have typed outputs.

It runs the registered steps as they are now, on the builds the registered run made (each
checked against its recorded hash), and writes `poc/experiment-corrected/`:

- `B.observed`, `B.classified`: the registered definitions, the fault mended;
- `B.sent-only`: the same, with a value counted as passed through only where it is sent to
  a service, and not where it is what the service answered. The review found that most
  of the family was of the second kind. It says how far the contrast rests on that.

About as long as the observation step. Not a registered run: `experiment.ready` has no
part in it, and its records say what they are.
"""

from __future__ import annotations

import sys
from unittest import mock

from . import belief, experiment, observe, vocabulary
from .polite import lower_priority
from .records import Store

ROOT = observe.REPO / "poc" / "experiment-corrected"
REGISTERED = "3e05c88c21e0272208fdd2806ad921ba924ec355"
ANSWERED = "what the service answered"


class PostHoc(experiment.Run):
    """What `sets.allow` asks for, once the registered run is over. It guards nothing."""

    def before_trial(self) -> None:
        pass


def sent_only(part: str, content: bool, family=vocabulary.family) -> str:
    found = family(part, content)
    return ANSWERED if found == vocabulary.STRUCTURED and part.startswith("returned") else found


def main(log=sys.stderr) -> int:
    lower_priority(background=False)
    registered = Store(experiment.o.REPO / experiment.RUNS)
    seeds = registered.get("seeded/B.seeds")
    if seeds is None:
        raise SystemExit("the registered run's seeds are not here")
    run = PostHoc(observe.REPO, REGISTERED, {})
    store = Store(ROOT, {"registration_commit": REGISTERED, "kind": "corrected after the run"})
    observed = store.get("B.observed")
    if observed is None:
        store.put("B.observed", observe.observe_set("B", seeds, run, log))
        observed = store.get("B.observed")
    for name, family in (("B.classified", vocabulary.family), ("B.sent-only", sent_only)):
        if store.get(name) is None:
            with mock.patch.object(vocabulary, "family", family):
                made = vocabulary.classify_set("B", seeds, observed, run, log)
            store.put(name, {**made, "beliefs": belief.beliefs(made["mutants"])})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
