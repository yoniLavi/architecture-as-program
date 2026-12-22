"""The whole run, end to end, with stand-ins (weave 8.1): the harness stress pass.

The same functions the registered run calls, over the pilots and never over B or F:

1. `seeded` takes T, the typed pilot, from its mutants to its classes;
2. `develop` runs stand-in developers over DropSeen with a stand-in gate: one trial
   accepted at once, one after a malformed and a refused reply, one never;
3. the readers read planted edits of P and T. One reader reports the planted defects; the
   other sends `ZOO`, every malformed reply the harness must survive;
4. `judge` builds nothing new and adjudicates it all; `slacken` rebuilds the accepted
   cores through their real shell and pairs them; `report` reads the records alone.

Then every step is run again, and must do nothing. The accepted cores are the shipped one,
so no body of F is compared with anything but itself. Writes
`poc/seeds/experiment-pilot.json`. No model is called; needs a Rust toolchain. Any
exception here is a harness fault, to be fixed before a registration is approved.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from . import developer as dev
from . import experiment as e
from . import observe as o
from . import reader as r
from . import reader_pilot as rp
from . import seeder
from . import vocabulary as v
from .developer_standins import shipped
from .observe_typed import shipped as component
from .polite import lower_priority
from .records import Store

RECORD = o.RECORDS_DIR / "experiment-pilot.json"
ROOT = o.REPO / "var" / "experiment-pilot"
NODE = "DropSeen"

_DEFECT = {"claim": "c", "part": "returned", "witness": {"node": "N1", "input": [], "host": {}}}


def _with(**changes: object) -> str:
    return json.dumps({"defects": [{**_DEFECT, **changes}]})


def _witness(**changes: object) -> str:
    return _with(witness={**_DEFECT["witness"], **changes})  # type: ignore[dict-item]


# Replies a model could send. None may raise, and none may make a report.
ZOO: tuple[str, ...] = (
    "",
    "no json here",
    "{",
    "}{",
    "[]",
    "null",
    '{"defects": null}',
    '{"defects": {}}',
    '{"defects": [null, 1, "x", [], {}]}',
    '{"defects": ' + "[" * 100_000 + "]" * 100_000 + "}",
    '{"defects": [{"claim": ' + '{"a":' * 5_000 + "1" + "}" * 5_000 + "}]}",
    '{"defects": [{"claim": 1e999, "part": "returned", "witness": {}}]}',
    '{"defects": [{"claim": NaN}]}',
    "\ud800 " + _with(),
    _with(claim="\ud800"),
    _with(part=["returned"]),
    _with(part="returned." + "x" * 100_000),
    _with(part="returned.__class__"),
    _with(part="crossings"),
    _with(witness=None),
    _witness(node=["N1"]),
    _witness(node={}),
    _witness(node=None),
    _witness(input=None),
    _witness(input=[{"recipients": ["\ud800"], "subject": "s", "body": "b"}]),
    _witness(input=[{"recipients": [None], "subject": "s", "body": "b"}]),
    _witness(input=["\ud800"]),
    _witness(input=[float("inf")]),
    _witness(input=[1, 2, 3]),
    _witness(host=[]),
    _witness(host={"answers": {}}),
    _witness(host={"replies": "x"}),
    _witness(host={"replies": [None]}),
    _witness(host={"clock": 2**70}),
    _witness(host={"clock": True}),
    _witness(host={"pages": {"u": 1}}),
    _witness(host={"nothing": 1}),
)


class PilotRun(e.Run):
    """A run of the pilots. Its guards on the tree are off: they are tested in a scratch
    repository, and the pilot has no registration to hold a tree to."""

    def before_trial(self) -> None:
        pass


class _Turns:
    def __init__(self, model: str, *replies: str):
        self.replies = list(replies)
        self.usage = [{"model": model, "duration_ms": 0}]

    def generate(self, request):
        return rp.LLMResponse(text=self.replies.pop(0))


def _run() -> PilotRun:
    plan = {
        "sets": ["T"],
        "readers": ["s1", "s2"],
        "p0_nodes": [],
        "development": {"nodes": [NODE], "models": ["s"], "repetitions": 3, "attempts": 3},
        "mutants": {"T": seeder.listing_digest(seeder.list_unit("typed_fixture"))},
    }
    run = PilotRun(o.REPO, "pilot", plan)
    run.root = ROOT
    run.store = Store(ROOT / e.RUNS, {"registration_commit": "pilot"})
    return run


def _develop(run: PilotRun, log) -> int:
    good = shipped(dev.TARGETS[NODE])
    reply = f"```rust\n{good.core.strip()}\n```\n\n```lean\n{good.proof.strip()}\n```\n"
    no = dev.Verdict(False, "proof", "unsolved goals", 0.0)
    yes = dev.Verdict(True, "accepted", "", 0.0)
    replies = iter([[reply], ["I cannot.", reply, reply], [reply] * 3])
    verdicts = iter([yes, no, yes, no, no, no])
    return e.develop(
        run, lambda m: _Turns(m, *next(replies)), log=log, gate=lambda *a, **k: next(verdicts)
    )


def _read(run: PilotRun, made: list[r.Body], log) -> int:
    found = {n: json.dumps({"defects": [d for d, _, _ in s]}) for n, s in rp.SCRIPT.items()}
    planted = iter([found[b.id] for b in made if b.id in found])
    zoo = iter(ZOO)

    def backend(model: str):
        return _Turns(model, next(planted) if model == "s1" else next(zoo))

    # The zoo is longer than the planted bodies: the rest are more copies of one of them.
    code, _ = r.run([b for b in made if b.id in found], {"s1": lambda: backend("s1")}, run.store,
                    log=log)  # fmt: skip
    if code:
        return code
    return r.run(made, {"s2": lambda: backend("s2")}, run.store, log=log)[0]


def pilot(log=sys.stderr) -> dict:
    lower_priority()
    if ROOT.exists():
        shutil.rmtree(ROOT)
    run = _run()
    built = o.build_planted(ROOT / "planted", rp.EDITS)
    planted = [rp._body(n) for n in rp.SCRIPT]
    extra = [
        r.Body(f"zoo-{k}", b.node, b.task, b.source, b.uses)
        for k in range(len(ZOO) - len(planted))
        for b in [planted[k % len(planted)]]
    ]
    path_of = {n: path for n, (_, path) in built.items()}
    path_of |= {b.id: path_of[planted[k % len(planted)].id] for k, b in enumerate(extra)}
    ref_of = {b.id: component(rp.EDITS[b.id][0]) for b in planted}
    ref_of |= {b.id: ref_of[planted[k % len(planted)].id] for k, b in enumerate(extra)}
    unbuilt = {extra[0].id}

    def judge() -> int:
        # Bodies only the zoo read have no first reader; both are asked of the planted.
        codes = []
        for made, readers in ((planted, ["s1", "s2"]), (extra, ["s2"])):
            run.registered["readers"] = readers
            codes.append(e.judge(
                run, read_bodies=lambda made=made: made, reference=lambda b: ref_of[b.id], log=log,
                build=lambda _, b: (None, "does not build") if b.id in unbuilt
                else (path_of[b.id], ""),
            ))  # fmt: skip
        run.registered["readers"] = ["s1", "s2"]
        return max(codes)

    steps = {
        "seeded": lambda: e.seeded(run, log=log),
        "develop": lambda: _develop(run, log),
        "read": lambda: _read(run, [*planted, *extra], log),
        "judge": judge,
        "slack": lambda: e.slacken(run, log=log),
    }
    codes = {name: step() for name, step in steps.items()}
    held = {p: p.stat().st_mtime_ns for p in (ROOT / e.RUNS).rglob("*.json")}
    # Again: every step must find its work done, call nothing, and write nothing.
    again = {name: step() for name, step in steps.items()}
    unmoved = held == {p: p.stat().st_mtime_ns for p in (ROOT / e.RUNS).rglob("*.json")}
    zoo = [run.store.get(f"read/{b.id}.s2") or {} for b in [*planted, *extra]]
    made = e.report(
        run,
        read_bodies=lambda: [*planted, *extra],
        readers=lambda b: ["s1", "s2"] if b.id in rp.SCRIPT else ["s2"],
    )
    return {
        "codes": codes,
        "again": again,
        "a_rerun_writes_nothing": unmoved,
        "zoo": {
            "replies": len(ZOO),
            "recorded": sum(bool(z) for z in zoo),
            "reports": sum(z.get("reports", 0) for z in zoo),
            "reasons": sorted({x["reason"] for z in zoo for x in z.get("refused", ())}),
        },
        "report": made,
    }


def main() -> int:
    record = pilot()
    RECORD.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: record[k] for k in ("codes", "again", "zoo")}, indent=1))
    return max(*record["codes"].values(), *record["again"].values())


__all__ = ["RECORD", "ZOO", "Path", "pilot", "v"]

if __name__ == "__main__":
    raise SystemExit(main())
