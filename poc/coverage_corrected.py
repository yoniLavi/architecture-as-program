"""Travel and Slack again, after the run, with a fault of the harness mended
(second-coverage-run 7.2).

    python -m poc.coverage_corrected

**Post hoc, with every result in view** (the author's choice, 25 December 2026, as for entry
02: report the registered figures and these, and trust these). An email whose attachment is
no JSON is turned down by our own handle, before the service is asked, and `poc/observe.py`
recorded it as having reached the service. So two mutants that only ever fail were counted
as silent. The review of notebook entry 03 found it.

It runs the registered steps as they are now, on the builds the registered run made (each
held to its recorded hash), and writes `poc/coverage-corrected/`. Entry 02's sets are not
made again: none of them asks a scripted service. Not a registered run: `coverage_run.ready`
has no part in it, and its records say what they are.
"""

from __future__ import annotations

import json
import sys

from . import coverage_report, coverage_run, widened_run
from . import experiment as e
from . import observe as o
from .polite import lower_priority
from .records import Store

ROOT = o.REPO / "poc" / "coverage-corrected"
REGISTERED = "b281bd5117faed10ed9d57b2069edac8b360b6a6"


class PostHoc(coverage_run.Run):
    """What `sets.held` asks for, once the registered run is over. It guards nothing."""

    def before_trial(self) -> None:
        pass


def main(log=sys.stderr) -> int:
    lower_priority()
    registered = json.loads((o.REPO / coverage_run.REGISTRATION).read_text())
    run = PostHoc(o.REPO, REGISTERED, registered)
    first = Store(o.REPO / coverage_run.RUNS)
    seeds = first.get("TS.seeds")
    if seeds is None:
        raise SystemExit("the registered run's seeds are not here")
    store = Store(ROOT, {"registration_commit": REGISTERED, "kind": "corrected after the run"})
    if store.get("TS.observed") is None:
        store.put("TS.observed", o.observe_set("TS", seeds, run, log))
    observed = store.get("TS.observed")
    built = widened_run.Built("TS", seeds, observed, run, log)
    if store.get("TS.count") is None:
        store.put("TS.count", widened_run.count_set(built, log))
    if store.get("TS.classified") is None:
        made = widened_run.classify(built.mutants(), built.subjects, log, others=built.others())
        store.put("TS.classified", {**built.origin(), **made})
    if store.get("report") is None:
        seen = {n: e._need(run, f"{n}.classified") for n in coverage_run.SEEN}
        print("fitting the beliefs, some minutes", file=log, flush=True)
        store.put("report", coverage_report.build(
            "TS", store.get("TS.count") or {}, store.get("TS.classified") or {}, seen))  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
