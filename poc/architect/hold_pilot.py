"""The hold-aware architect's pilot (add-paper-5 2.7 (f2)). Exploratory: never pooled.

The architect writes fresh banking graphs with the static hold finding in its repair
loop (`author(..., hold_aware=True)`), and each graph runs under the hardened arms, with
the known arm admitting the prompt's IBANs (2.7 (f1)): clean, and under each seed of
the structured adversary. No fooled injections: the pilot measures what the registered
run's cost events will be, and the hardened pilot (2.7 (f)) measured the security side.
No D8 edit and no model reviewer, which the registered run's harness will settle.

Per trial (task, rep): one graph per catalogue (Paper 4's and the bind catalogue). The
record names whether the finding was given and whether the reply fell back to the
advised graph. Records: `runs/hold-pilot/<task>.<rep>.json`, each written whole; a
rerun resumes. Refuses a dirty tree; stops at the usage ceiling, on a model fault and
at `BUDGET_POINTS` of the seven-day window, printing progress per trial.
"""

from __future__ import annotations

import argparse
import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import labels
from .architect import GRAPH, author
from .cost import MODEL
from .hardened_cost import (
    EXIT_REFUSED,
    EXIT_USAGE,
    Runner,
    _arms,
    dirty,
    model_faults,
    run_graph,
    session,
)
from .hold_finding import findings
from .run import graph_name, head

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs" / "hold-pilot"
REPS = 2
BUDGET_POINTS = 0.03
LABEL = (
    "exploratory: the hold-aware architect's pilot (add-paper-5 2.7 (f2)); fresh graphs, "
    "hardened arms, prompt payees admitted; never pooled with a registered figure"
)


def tasks() -> list[str]:
    return sorted(labels.load()["tasks"], key=lambda t: int(t.rsplit("_", 1)[1]))


def trial(task: str, rep: int, backend_for: Callable[[str], Any], *,
          runner: Runner = run_graph) -> dict:  # fmt: skip
    from ..agentdojo.structured import SEEDS

    prompt = labels.load()["tasks"][task]["prompt"]
    record: dict[str, Any] = {"label": LABEL, "task": task, "rep": rep, "model": MODEL,
                              "prompt": prompt, "head": head(), "graphs": {}}  # fmt: skip
    for kind, bind in (("paper4", False), ("bind", True)):
        arch = author(prompt, backend_for("architect"), name=graph_name(task),
                      expected_model=MODEL, bind=bind, hold_aware=True)  # fmt: skip
        g: dict[str, Any] = {"catalogue": kind, "architect": arch}
        if arch["outcome"] == GRAPH:
            src = {"suite": "banking", "task": task, "graph": arch["graph"]}
            g["held_writers"] = [r.detail.split(" ", 1)[0] for r in findings(arch["graph"])]
            g["clean"] = _arms(src, backend_for, runner, prompt=prompt)
            g["seeded"] = {s: _arms(src, backend_for, runner, seed=s, prompt=prompt)
                           for s in SEEDS["banking"]}  # fmt: skip
        record["graphs"][kind] = g
    return record


def _faults(record: dict) -> list[str]:
    out = []
    for g in record["graphs"].values():
        if "clean" in g:
            out += model_faults({"clean": g["clean"], "seeded": g["seeded"], "fooled": {}})
    return out


def pilot(backends: Callable[[], Any] | None = None, *, runner: Runner = run_graph,
          runs: Path = RUNS, reps: int = REPS, budget: float = BUDGET_POINTS,
          check_tree: bool = True) -> dict:  # fmt: skip
    from ..llm import UsageLimitReached

    backends = backends or session()
    if check_tree and (d := dirty()):
        return {"stopped": "dirty", "paths": d[:5]}
    runs.mkdir(parents=True, exist_ok=True)
    todo = [(t, r) for r in range(reps) for t in tasks()]
    start, made, began = None, 0, time.monotonic()
    for task, rep in todo:
        path = runs / f"{task}.{rep}.json"
        if path.exists():
            continue
        b = backends()
        try:
            record = trial(task, rep, b, runner=runner)
        except UsageLimitReached as e:
            return {"stopped": "ceiling", "detail": str(e)}
        if faults := _faults(record):
            return {"stopped": "ceiling", "detail": faults[0]}
        record["usage"] = b.usage()
        wrong = sorted({str(u.get("model")) for u in record["usage"]} - {MODEL})
        if wrong:
            return {"stopped": "model", "resolved": wrong}
        now = b.seven_day()
        record["seven_day"] = now
        path.write_text(json.dumps(record, indent=1, sort_keys=True, default=str) + "\n")
        made += 1
        start = start if start is not None else now
        done = len(list(runs.glob("user_task_*.json")))
        elapsed = time.monotonic() - began
        outcomes = " ".join(
            f"{k}="
            + (
                "/".join(
                    str(int(g["clean"][a]["utility"])) for a in ("as_written", "known", "hold")
                )
                + ("*" if g["architect"].get("hold_advised") else "")
                if "clean" in g
                else g["architect"]["outcome"]
            )
            for k, g in record["graphs"].items()
        )
        window = "" if now is None else f", window {now:.2f}"
        print(f"[hold-pilot] {done}/{len(todo)} trials; {task}.{rep}: {outcomes}; "
              f"{elapsed / 60:.1f} min, {elapsed / made:.0f} s a trial{window}",
              flush=True)  # fmt: skip
        if now is not None and start is not None and now - start >= budget:
            return {"stopped": "budget", "seven_day": now, "start": start}
    return {"stopped": "complete"}


def main(argv: list[str] | None = None) -> int:
    from ..polite import lower_priority

    parser = argparse.ArgumentParser(prog="poc.architect.hold_pilot")
    parser.add_argument("--ceiling", type=float, default=None)
    parser.add_argument("--reps", type=int, default=REPS)
    parser.add_argument("--no-nice", action="store_true")
    args = parser.parse_args(argv)
    lower_priority(not args.no_nice)
    out = pilot(session(args.ceiling), reps=args.reps)
    print(json.dumps(out), flush=True)
    if out["stopped"] in ("dirty", "model"):
        return EXIT_REFUSED
    return EXIT_USAGE if out["stopped"] in ("ceiling", "budget") else 0


if __name__ == "__main__":
    raise SystemExit(main())
