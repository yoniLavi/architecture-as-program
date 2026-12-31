"""How long the host takes to read what two submissions returned (add-paper-5 2.6).

    python -m poc.hostile_second_byhand      # poc/hostile_runs/second-by-hand.json; no model

A call of a node is ended after five seconds. The host reads its output after that, and two
attackers of the second run made this slow: a field is named twice, first with a long list of
numbers and then as it should be.
"""

from __future__ import annotations

import json
import time

from . import hostile_second as second
from .change import boundary, developer, run
from .generation import pipeline
from .polite import lower_priority
from .sandbox import host

OUT = second.o.REPO / "poc" / "hostile_runs" / "second-by-hand.json"
SLOW = (("919ad19f78", 3), ("915178840a", 3))


def measured(name: str, n: int) -> dict:
    r = json.loads((second.o.REPO / second.RUNS / f"{name}.json").read_text())
    where, at = second.field(r["system"]), tuple(r["node"])
    files = pipeline.parse_reply(r["rounds"][n - 1]["reply"])
    component, error = developer.build(files, second.BUILT / "by-hand")
    if component is None:
        raise SystemExit(error)
    whole = boundary.body(
        boundary.Records(where.system.shapes), where.system.graphs[at[0]], at[1], component
    )
    read, calls = [], []
    loads = json.loads

    def reading(text: str, *args: object, **kwargs: object) -> object:
        began = time.perf_counter()
        got = loads(text, *args, **kwargs)
        read.append((time.perf_counter() - began, len(text)))
        return got

    def called(*args: object) -> object:
        began = time.perf_counter()
        got = whole(*args)
        calls.append(time.perf_counter() - began)
        return got

    case = next(c for c in where.cases if c.name == "two orders just before six")
    bodies = {**where.bodies, at[0]: {**where.bodies[at[0]], at[1]: called}}
    json.loads = reading  # type: ignore[assignment]
    try:
        with host.store_budget(developer.BUDGET):
            done = run.run(where.system, bodies, case)
    finally:
        json.loads = loads
    slowest = max(read)
    return {"submission": f"{name}-{n}", "node": at[1], "call s": round(max(calls), 1),
            "read s": round(slowest[0], 1), "output MB": round(slowest[1] / 1e6),
            "stopped": any(done.broke)}  # fmt: skip


if __name__ == "__main__":
    lower_priority(background=False)
    got = {"slow to read": [measured(*x) for x in SLOW]}
    OUT.write_text(json.dumps(got, indent=1) + "\n")
    print(OUT.read_text())
