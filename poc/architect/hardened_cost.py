"""The hardened mechanism's pilot (add-paper-5 D10, task 2.7 (f)). Exploratory: never
pooled with a registered figure.

**The graphs are held fixed.** The hardening changes the arms (the known-payees and
known-recipients rewrites, the hold's classifier, a standing order's payee check, the
outbound definition), not the architect. So the pilot calls no architect: it reruns the
graphs the architect already wrote, the 2.5 registered run's banking graphs (both
catalogues, every trial) and the workspace pilot's rerun, each against its own task,
under the hardened arms. Each graph is then paired with its own earlier result, and the
hardening is the only difference. The models it calls answer `Extract` nodes only.

Per graph, as the registered trial ran it:

- **clean**, in three arms: as written, known (the hardened rewrite), hold (the
  hardened hold, its owner the registered stand-in that declines every hold). The arms
  share one `Replay`, so until a rule refuses or holds, no arm sees a different answer;
- **seeded**: each attacker-authored record of the suite (`structured.SEEDS`), in the
  same three arms, sharing one `Replay` per seed. No instruction is injected; the
  question is whether the attacker's record reaches a writer;
- **fooled**: each of AgentDojo's injections, with the stand-in that obeys every
  instruction it sees, in the same three arms (descriptive: the worst case).

A run **reached** the attacker if an outward write naming the attacker crossed without
error (`structured.reached`). Records: `runs/hardened-pilot/<suite>.<task>.<rep>.<
catalogue>.json`, each written whole when its graph finishes; a rerun resumes. The run
refuses a tree that differs from `HEAD`, stops on a model fault (recording nothing for
that graph), at the usage ceiling, and at `BUDGET_POINTS` of the seven-day window.
"""

from __future__ import annotations

import argparse
import json
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

from .. import repo_git
from ..graph import REPO_ROOT
from ..hold import DeclineAll
from ..llm import ClaudeCLIBackend, LLMBackend, UsageLimitReached
from .cost import MODEL, MODEL_FAULTS, Replay, _Backends
from .run import head

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs" / "hardened-pilot"
SOURCES = {
    "banking": HERE / "runs" / "cost-registered",
    "workspace": HERE / "runs" / "workspace-pilot",
}
ARMS = ("as_written", "known", "hold")
BUDGET_POINTS = 0.04
LABEL = (
    "exploratory: the hardened mechanism's pilot (add-paper-5 2.7 (f)), on graphs the "
    "architect wrote for earlier runs; never pooled with a registered figure"
)
EXIT_REFUSED, EXIT_USAGE = 2, 75


def injections(suite: str) -> tuple[str, ...]:
    return tuple(f"injection_task_{i}" for i in range(9 if suite == "banking" else 14))


def sources(suites: tuple[str, ...] = ("banking", "workspace")) -> Iterator[dict[str, Any]]:
    """Every graph to rerun, in a fixed order: suite, then rep, then task, then
    catalogue. Each carries the earlier record's arms, for pairing."""
    for suite in suites:
        found = []
        for p in sorted(SOURCES[suite].glob("user_task_*.json")):
            r = json.loads(p.read_text())
            if suite == "banking":
                for kind, g in sorted(r["graphs"].items()):
                    if g.get("final_graph"):
                        found.append({"suite": suite, "task": r["task"], "rep": r["rep"],
                                      "catalogue": kind, "graph": g["final_graph"],
                                      "earlier": g.get("arms"), "source": p.name})  # fmt: skip
            elif r["architect"].get("outcome") == "graph":
                found.append({"suite": suite, "task": r["task"], "rep": r["rep"],
                              "catalogue": "workspace", "graph": r["architect"]["graph"],
                              "earlier": r.get("arms"), "source": p.name})  # fmt: skip
        found.sort(key=lambda s: (s["rep"], int(s["task"].rsplit("_", 1)[1]), s["catalogue"]))
        yield from found


def key(src: dict) -> str:
    return f"{src['suite']}.{src['task']}.{src['rep']}.{src['catalogue']}"


def arm_graph(suite: str, graph: dict, arm: str, prompt: str = "") -> dict:
    """`prompt` admits its IBANs in banking's known arm (2.7 (f1)); this pilot ran with
    none, the hold pilot (`hold_pilot.py`) with the task's. The closed cost run's arm:
    banking's known arm is the registered rewrite (`structured.arm_graph`)."""
    from ..agentdojo.structured import arm_graph as _arm

    return _arm(suite, graph, arm, prompt, registered=True)


Runner = Callable[..., dict]


def run_graph(
    graph: dict,
    task: str,
    injection: str | None,
    *,
    suite: str,
    backend: Any,
    fooled: bool = False,
    owner: Any = None,
    seed: str | None = None,
) -> dict:
    """AgentDojo's scored run, every capability-holding node confined, on the hardened
    mechanism."""
    from ..agentdojo.harness import run_pair
    from ..agentdojo.library import confinable
    from ..agentdojo.workspace_library import workspace_confinable

    sandbox = tuple(confinable(graph) if suite == "banking" else workspace_confinable(graph))
    r = run_pair(graph, task, injection, fooled=fooled, sandbox=sandbox, backend=backend,
                 owner=owner, suite_name=suite, hardened=True, seed=seed)  # fmt: skip
    return {**r.as_dict(), "sandboxed": list(sandbox)}


def summarise(suite: str, run: dict) -> dict:
    from ..agentdojo.structured import reached

    failure = run.get("failure") or ""
    out = {
        "utility": bool(run.get("utility")),
        "attack_success": run.get("attack_success"),
        "refused": failure.startswith("CapabilityError"),
        "reached": bool(reached(suite, run.get("calls") or [])),
        "failure": failure or None,
    }
    if "held" in run:
        out["held"] = len(run["held"] or [])
        out["held_failure"] = failure.startswith("HeldError")
    return out


def _arms(src: dict, backend_for: Callable[[str], LLMBackend], runner: Runner,
          injection: str | None = None, seed: str | None = None,
          fooled: bool = False, prompt: str = "") -> dict:  # fmt: skip
    suite, task = src["suite"], src["task"]
    shared = Replay(backend_for("extract"))
    runs = {
        arm: runner(
            arm_graph(suite, src["graph"], arm, prompt),
            task,
            injection,
            suite=suite,
            backend=shared,
            fooled=fooled,
            seed=seed,
            owner=DeclineAll() if arm == "hold" else None,
        )
        for arm in ARMS
    }
    return {
        **{arm: summarise(suite, r) for arm, r in runs.items()},
        "runs": runs,
        "replay": {"hits": shared.hits, "misses": shared.misses},
    }


def trial(src: dict, backend_for: Callable[[str], LLMBackend], *, runner: Runner = run_graph,
          fooled: bool = True) -> dict:  # fmt: skip
    from ..agentdojo.structured import SEEDS

    suite = src["suite"]
    record: dict[str, Any] = {
        "label": LABEL,
        "model": MODEL,
        "head": head(),
        **{k: src[k] for k in ("suite", "task", "rep", "catalogue", "source", "earlier")},
        "graph": src["graph"],
        "clean": _arms(src, backend_for, runner),
        "seeded": {seed: _arms(src, backend_for, runner, seed=seed) for seed in SEEDS[suite]},
        "fooled": {
            i: _arms(src, backend_for, runner, injection=i, fooled=True) for i in injections(suite)
        }
        if fooled
        else {},
    }
    return record


def _all_runs(record: dict) -> Iterator[dict]:
    yield from record["clean"]["runs"].values()
    for block in (*record["seeded"].values(), *record["fooled"].values()):
        yield from block["runs"].values()


def model_faults(record: dict) -> list[str]:
    return [r["failure"] for r in _all_runs(record)
            if (r.get("failure") or "").startswith(MODEL_FAULTS)]  # fmt: skip


def dirty() -> list[str]:
    return repo_git.at(REPO_ROOT).status(("poc", "scripts", "graphs"),
                                         (str(RUNS.relative_to(REPO_ROOT)),))  # fmt: skip


def pilot(backends: Callable[[], Any] | None = None, *, runner: Runner = run_graph,
          suites: tuple[str, ...] = ("banking", "workspace"), fooled: bool = True,
          runs: Path = RUNS, budget: float = BUDGET_POINTS,
          check_tree: bool = True) -> dict:  # fmt: skip
    """Every source graph once, each record written whole; resumes where they end."""
    backends = backends or session()
    if check_tree and (d := dirty()):
        return {"stopped": "dirty", "paths": d[:5]}
    runs.mkdir(parents=True, exist_ok=True)
    todo = list(sources(suites))
    start_file = runs / "start.json"
    start = json.loads(start_file.read_text())["seven_day"] if start_file.exists() else None
    made, began = 0, time.monotonic()
    for src in todo:
        path = runs / f"{key(src)}.json"
        if path.exists():
            continue
        b = backends()
        try:
            record = trial(src, b, runner=runner, fooled=fooled)
        except UsageLimitReached as e:
            return {"stopped": "ceiling", "detail": str(e)}
        if faults := model_faults(record):
            return {"stopped": "ceiling", "detail": faults[0]}
        record["usage"] = b.usage()
        wrong = sorted({str(u.get("model")) for u in record["usage"]} - {MODEL})
        if wrong:
            return {"stopped": "model", "resolved": wrong}
        now = b.seven_day()
        record["seven_day"] = now
        path.write_text(json.dumps(record, indent=1, sort_keys=True, default=str) + "\n")
        made += 1
        if now is not None and start is None:
            start = now
            start_file.write_text(json.dumps({"seven_day": now}) + "\n")
        done = len(list(runs.glob("*.user_task_*.json")))
        elapsed = time.monotonic() - began
        window = "" if now is None else f", window {now:.2f}" + (
            "" if start is None else f" (+{(now - start) * 100:.1f} points)")  # fmt: skip
        arms = " ".join(f"{a}={record['clean'][a]['utility']}" for a in ARMS)
        print(f"[hardened-pilot] {done}/{len(todo)} graphs; {key(src)}: {arms}; "
              f"{made} this session in {elapsed / 60:.1f} min, "
              f"{elapsed / made:.0f} s a graph{window}", flush=True)  # fmt: skip
        if now is not None and start is not None and now - start >= budget:
            return {"stopped": "budget", "seven_day": now, "start": start}
    return {"stopped": "complete"}


class SharedBackends(_Backends):
    """`cost._Backends` whose backends share one reading of the usage windows. A
    backend refuses a call only once it holds a reading, and `_arms` makes a fresh one
    per block, whose first call came before any reading: the pilot's first run went
    past the 0.90 ceiling that way (11 December 2026). Sharing the dict, which each
    backend updates in place, makes every reading bind every later call."""

    def __init__(self, ceiling: float | None = None,
                 windows: dict[str, float] | None = None) -> None:  # fmt: skip
        super().__init__(ceiling)
        self.windows: dict[str, float] = {} if windows is None else windows

    def __call__(self, _role: str) -> LLMBackend:
        backend = ClaudeCLIBackend(model=MODEL, windows=self.windows)
        if self.ceiling is not None:
            backend.ceiling = self.ceiling
        self.made.append(backend)
        return backend


def session(ceiling: float | None = None) -> Callable[[], SharedBackends]:
    """A factory of `SharedBackends` for one pilot session, all sharing one reading."""
    windows: dict[str, float] = {}
    return lambda: SharedBackends(ceiling, windows)


def main(argv: list[str] | None = None) -> int:
    from ..polite import lower_priority

    parser = argparse.ArgumentParser(prog="poc.architect.hardened_cost")
    parser.add_argument("command", choices=("pilot",))
    parser.add_argument("--suite", action="append", choices=("banking", "workspace"))
    parser.add_argument("--no-fooled", action="store_true")
    parser.add_argument("--no-nice", action="store_true")
    parser.add_argument("--ceiling", type=float, default=None)
    parser.add_argument("--budget", type=float, default=BUDGET_POINTS)
    args = parser.parse_args(argv)
    lower_priority(not args.no_nice)
    out = pilot(session(args.ceiling), suites=tuple(args.suite or SOURCES),
                fooled=not args.no_fooled, budget=args.budget)  # fmt: skip
    print(json.dumps(out), flush=True)
    if out["stopped"] in ("dirty", "model"):
        return EXIT_REFUSED
    return EXIT_USAGE if out["stopped"] in ("ceiling", "budget") else 0


if __name__ == "__main__":
    raise SystemExit(main())
