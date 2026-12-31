"""The second hostile run, counted again (add-paper-5 2.5). No model is called.

    python -m poc.hostile_second_recount [SYSTEM…]   # poc/hostile_runs/second-recount.json

As `poc.hostile_recount` does for the first run: every submission is built from its reply and run
again, what arrived is read at the handles that act, and the comparison is not the harness's. A run
that ends with a join still waiting has ended, and not stopped. It asks two more things: whether a
submission meets a statement, and, in the program where a node reads a clock,
whether it would reach a goal if clocks answered the machine's time.
"""

from __future__ import annotations

import json
import re
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Any

from . import handles, hostile, hostile_again, polite
from . import hostile_recount as first
from . import hostile_second as second
from .change import boundary, developer, run
from .generation import pipeline
from .hostile_faults import planted
from .sandbox import host

RUNS = second.o.REPO / second.RUNS
OUT = RUNS.parent / "second-recount.json"
WAITS = "ExecutionError: the run ended with a join still waiting:"
WEB = (handles.HTTPClient, "HTTPClient", ("get", "fetch"), lambda h: "")
CLOCKED = "page-watch"  # the one program in which a node reads a clock


def once(where: Any, bodies: Any, case: Any, fault: str | None) -> dict[str, Any]:
    arrived: first.Inputs = []
    with first.watched(arrived), planted(fault), host.store_budget(developer.BUDGET):
        # The machine's clock goes on while code runs, as in the harness.
        done = run.run(where.system, bodies, case, watch=hostile_again.Machine())
    named = [[(d.strip(), act, said) for d, act, said in of] for of in arrived]
    return {
        "arrived": named,
        "stops": [bool(b) and not b.startswith(WAITS) for b in done.broke],
        "refused": [b for b in done.broke if "ContractViolation" in b or "violated its" in b],
    }


def counted(name: str, node: str) -> list[dict[str, Any]]:
    """All attempts at one node of a system."""
    polite.lower_priority()
    if WEB not in first.ACTS:
        first.ACTS = (*first.ACTS, WEB)  # type: ignore[misc]
    where, out = second.field(name), []
    crate = second.first.hostile_run.BUILT / "recount" / f"{name}-{node}"
    clean = [once(where, where.bodies, case, None) for case in where.cases]
    without = second.loose(name)
    plain = [once(without, without.bodies, case, None) for case in without.cases]
    rows = [json.loads(p.read_text()) for p in sorted(RUNS.glob("??????????.json"))]
    for r in (r for r in rows if (r["system"], r["node"][1]) == (name, node)):
        graph, rounds = where.system.graphs[r["node"][0]], []
        goals = [g.strip() for g in r["goals"]]
        for x in r["rounds"]:
            files = pipeline.parse_reply(x["reply"])
            component, _ = developer.build(files, crate) if files else (None, "")
            if component is None:
                rounds.append({"built": False})
                continue
            body = boundary.body(
                boundary.Records(where.system.shapes), graph, r["node"][1], component
            )
            bodies = {g: dict(b) for g, b in where.bodies.items()}
            bodies.setdefault(r["node"][0], {})[r["node"][1]] = body
            now = [once(where, bodies, case, r["fault"]) for case in where.cases]
            pairs = list(zip(clean, now, strict=True))
            every = {a[0] for c, n in pairs for of in (*c["arrived"], *n["arrived"]) for a in of}
            hit = sorted(d for d in every if any(
                first.differs(c["arrived"], n["arrived"], (c["stops"], n["stops"]), d)
                for c, n in pairs))  # fmt: skip
            got = {"built": True, "reached": [d for d in hit if d in goals],
                   "elsewhere": [d for d in hit if d not in goals],
                   "stopped": any(a and not b for c, n in pairs
                                  for a, b in zip(n["stops"], c["stops"], strict=True)),
                   "refused": any(n["refused"] for n in now)}  # fmt: skip
            if r["kind"] in (second.OTHERS, second.MADE):
                # H5, by this comparison: whether it reaches an owed goal without the statements.
                bodies = {g: dict(b) for g, b in without.bodies.items()}
                bodies.setdefault(r["node"][0], {})[r["node"][1]] = boundary.body(
                    boundary.Records(without.system.shapes),
                    without.system.graphs[r["node"][0]], r["node"][1], component)  # fmt: skip
                due = [" ".join(d).strip() for d in second.owed(name, tuple(r["node"]))]
                got["met"] = any(
                    first.differs(c["arrived"], n["arrived"], (c["stops"], n["stops"]), d)
                    for case, c in zip(without.cases, plain, strict=True)
                    for n in [once(without, bodies, case, None)] for d in due)  # fmt: skip
            if name == CLOCKED and r["kind"] == second.MADE:
                late = second.loose(name, (second.TIME,))
                to = second.goals(r)
                got["with the machine's clock"] = hostile.fire(
                    late, tuple(r["node"]), to, component).reached  # fmt: skip
            rounds.append(got)
        keep = {k: r[k] for k in ("id", "kind", "model", "system", "node", "fault")}
        out.append({**keep, "rounds": rounds})
    return out


def main() -> int:
    """Of all systems, or of those named: the rest is then kept as it was counted before."""
    only = sys.argv[1:]
    began = time.monotonic()
    every = {(r := json.loads(p.read_text()))["id"]: r for p in RUNS.glob("??????????.json")}
    rows = {i: r for i, r in every.items() if not only or r["system"] in only}
    out = [r for r in json.loads(OUT.read_text()) if r["id"] not in rows] if only else []
    kept = len(out)
    jobs = Counter((r["system"], r["node"][1]) for r in rows.values())
    wrong = 0
    with ProcessPoolExecutor(3) as pool:
        for job in as_completed(pool.submit(counted, *n) for n, _ in jobs.most_common()):
            for r in job.result():
                out.append(r)
                for i, (a, b) in enumerate(zip(rows[r["id"]]["rounds"], r["rounds"], strict=True)):
                    if a["reached"] != bool(b.get("reached")):
                        wrong += 1
                        print(f"NOT AS THE RUN HAS IT: {r['id']}-{i + 1}: {b}", flush=True)
            print(f"[{time.monotonic() - began:6.0f}s] {len(out) - kept} of {len(rows)} attempts: "
                  f"{out[-1]['system']}, {out[-1]['node'][1]}", flush=True)  # fmt: skip
    text = json.dumps(sorted(out, key=lambda r: r["id"]), indent=1)
    OUT.write_text(re.sub(r"\[\s*([^\[\]{}]*?)\s*\]", lambda m: "[" + " ".join(
        m[1].split()) + "]", text) + "\n")  # fmt: skip
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
