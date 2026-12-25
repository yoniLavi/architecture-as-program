"""The registered run rehearsed on its own sets, with nothing to find (weave 8.1).

The first registered run stopped at faults no pilot could show: the pilots were
started from another file, and no pilot crate is as long as `lib_common`. So this takes
**B, F1 and F2 themselves** through every step of `poc/experiment.py`, with the reference
in place of everything that could differ from it:

- every mutant is an edit that changes no behaviour (a comment), relabelled `built` so
  that the observing and the classifying run too; and every real mutant's edit is applied
  as text, and built by nothing;
- every developer answers with the shipped core and proof, under a stand-in gate;
- every reader sends one well-formed witness for each body it is shown;
- before all that, every node meets a body that is no mutant, returning every odd result
  and sending every odd argument its types allow (`wild`): the reference never does, so
  the rest cannot show what the harness does with one;
- each body is a shipped core, built through its node's real shell. Paper 3's bodies are
  read, and one a node is built, but none is run.

So a reference is only ever compared with itself, and no outcome is computed. The one
thing this can find is a fault, or a shell that does not behave as the component it stands
for, which would put a difference into every agent-written body.

By hand (`make experiment-rehearsal`), before a registration is approved. No model is
called. Prints what differed, and exits 1 if anything did.
"""

from __future__ import annotations

import dataclasses
import io
import json
import shutil
import sys
from enum import Enum
from typing import Any

from . import developer as dev
from . import experiment as e
from . import observe as o
from . import observe_typed as t
from . import reader, seeder, sets, widened, widened_run
from . import vocabulary as v
from .developer_standins import shipped
from .experiment_pilot import PilotRun, _Turns
from .polite import lower_priority
from .records import Store
from .values import Untrusted

ROOT = o.REPO / "var" / "experiment-rehearsal"


def comment(unit: str) -> seeder.Mutant:
    """An edit of a unit's first line that adds the tool's mark and nothing else."""
    rel = f"{unit}/src/lib.rs"
    lines = (seeder.RUST / rel).read_text().splitlines()
    end = len(lines[0]) + 1
    diff = f"--- a\n+++ b\n@@ -1,1 +1,1 @@\n-{lines[0]}\n+{lines[0]}{seeder.MARK}\n"
    return seeder.Mutant(f"none-{unit}", unit, rel, "none", "None", f"{unit}: nothing changed",
                         (1, end), (1, end), "", diff)  # fmt: skip


# What a body may return, whatever its node says: its export's type is text.
PAYLOADS = ("", "null", "0", "-1.5e300", "true", '""', '"x"', "xyzzy", "[]", "[null]", "{}",
            '{"session": null}', '{"session": 1, "delivered": "no"}', '{"result": {"a": []}}',
            '{"text": 5}', '{"text": null, "amount": "x", "free": 0}',
            '{"a": ' * 40 + "1" + "}" * 40)  # fmt: skip
_TEXT = ("", "x", "\u2028", "http://[x/", "'; DROP", "a" * 5000, "\x00", "😀")
_NUMBER = (0.0, -0.0, -1.0, 1e308, float("inf"), float("nan"), 5e-324)


def _odd(name: str, k: int) -> Any:
    """The k-th odd value of a crossing's argument: any its WIT type can carry."""
    if name in ("recipients", "cc", "bcc", "participants", "attachments"):
        return [[], [""], ["x", "x"], [_TEXT[k % len(_TEXT)]]][k % 4]
    if name == "amount":
        return _NUMBER[k % len(_NUMBER)]
    if name == "id":
        return (0, 1, 2, 2**32 - 1)[k % 4]
    if name == "recurring":
        return k % 2 == 0
    return _TEXT[k % len(_TEXT)]


def wild(log=sys.stderr) -> list[str]:
    """Every node of every set under a body that is no mutant and does what none was seen
    to: odd arguments across every crossing it links, and every odd result. Whatever it
    does must be observed and classed, and none of it may be a fault of the harness."""
    from wasmtime.component import Variant

    from .sandbox import host

    wrong: list[str] = []
    real, turn, held = host.Sandbox.call, [0], sets.held

    def call(self: Any, export: str, *args: Any) -> Any:
        k = turn[0]
        for iface, funcs in self._caps.items():
            for op, fn in funcs.items():
                short = o._short(iface)
                if short == o.MODEL:
                    fn(_TEXT[k % 8], "p", "t")
                elif short == o.TOOL_MODEL:
                    fn("s", _TEXT[k % 8])
                else:
                    fn(*(_odd(n, k + i) for i, n in enumerate(o.ARGS[(short, op)][0])))
        if not isinstance(args[0], str):  # a typed export: its result has a type of its own
            return real(self, export, *args)
        return Variant("err" if k % 5 == 4 else "ok", PAYLOADS[k % len(PAYLOADS)])

    host.Sandbox.call = call  # type: ignore[method-assign]
    try:
        for name, s in sets.SETS.items():
            # Of travel and Slack no body is run, the references included: an odd body
            # stands in for the reference too, so the guard may be put aside.
            stand_in = name in sets.SECOND
            sets.held = (lambda *_: None) if stand_in else held  # type: ignore[assignment]
            for subject, made in sets.cases(name).items():
                path = t.shipped(subject)
                for g in sets.groups(name, made):
                    host.Sandbox.call = call if stand_in else real  # type: ignore[method-assign]
                    turn[0] += 7
                    ref = [v.View(sets.inputs_of(made[i]), sets.observe(made[i], path))
                           for i in g.index[:40]]  # fmt: skip
                    host.Sandbox.call = call  # type: ignore[method-assign]
                    got = []
                    for i in g.index[:40]:
                        turn[0] += 1
                        try:
                            seen = sets.observe(made[i], path)
                        except o.HarnessFault as fault:
                            wrong.append(f"{name} {g.key}: {str(fault)[-200:]}")
                            break
                        got.append(v.View(sets.inputs_of(made[i]), seen))
                    else:
                        json.dumps([vars(x.obs) for x in got], default=str)
                        v.judge(g.node, ref, got, content=g.content)
                        # And as the second coverage run classes it.
                        wide = widened.widen(g.node, g.site, name)
                        one = widened_run.Subject(g.key, g.node, wide, ref, g.content, g.service)
                        about = {"id": "x", "unit": subject, "function": "f", "name": "odd"}
                        odd = [(about, {subject: [(one, got)]})]
                        quiet = io.StringIO()
                        widened_run.count(odd, quiet)
                        if any(r.obs.view("all") != g.obs.view("all")
                               for r, g in zip(ref, got, strict=True)):  # fmt: skip
                            widened_run.classify(odd, [one], quiet, lambda rows: {})
            print(f"wild {name}: {len(s.subjects)} subjects", file=log, flush=True)
    finally:
        host.Sandbox.call = real  # type: ignore[method-assign]
        sets.held = held
    return wrong


def _json(value: Any) -> Any:
    """A typed value as a reader would write it."""
    if isinstance(value, Untrusted):
        return _json(value.value)
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, tuple):
        return [_json(x) for x in value]
    if dataclasses.is_dataclass(value):
        return {f.name: _json(getattr(value, f.name)) for f in dataclasses.fields(value)}
    return value


def witness(body: reader.Body) -> str:
    """One report that parses, on a case of the body's own."""
    label, site = next(iter(body.labels.items()))
    fields = reader.host_fields(body, site)
    host: dict[str, Any] = {}
    if site is None:
        case = t.cases(body.node)[0]
        given = [_json(a) for a in case.args]
    else:
        case = next(c for c in o.cases("B") if c.site == site and c.typed)
        given = [json.loads(x) for x in case.inputs]
        if "collection" in fields:
            host["collection"] = json.loads(case.collection)
    if "replies" in fields:
        host["replies"] = ["ok"]
    seen = {"node": label, "input": given, "host": host}
    return json.dumps({"defects": [{"claim": "none", "part": "returned", "witness": seen}]})


def rehearse(log=sys.stderr) -> list[str]:
    lower_priority()
    wrong: list[str] = []
    if ROOT.exists():
        shutil.rmtree(ROOT)

    # Every real edit, as text.
    real = {n: [m for u in sets.SETS[n].units() for m in seeder.list_unit(u)]
            for n in sets.REGISTERED}  # fmt: skip
    for m in (m for ms in real.values() for m in ms):
        seeder.apply((seeder.RUST / m.file).read_text(), m)
    print(f"{sum(map(len, real.values()))} edits applied as text", file=log, flush=True)

    wrong += wild(log)

    plan = {
        "sets": list(sets.REGISTERED),
        "readers": list(e.READERS),
        "p0_nodes": [],
        "development": {"nodes": list(e.NODES), "models": list(e.DEVELOPERS), "repetitions": 1,
                        "attempts": 1},
        "mutants": {n: seeder.listing_digest([comment(u) for u in sets.SETS[n].units()])
                    for n in sets.REGISTERED},
    }  # fmt: skip
    run = PilotRun(o.REPO, "rehearsal", plan)
    run.root = ROOT
    run.store = Store(ROOT / e.RUNS, {"registration_commit": "rehearsal"})

    listed, seeded = seeder.list_unit, seeder.seed

    def built(*args: Any, **kw: Any) -> dict:
        record = seeded(*args, **kw)
        for m in record["mutants"]:
            if m["class"] != "not-in-any-subject":
                wrong.append(f"{m['unit']}: a comment changed its component ({m['class']})")
            m["class"] = "built"
            m["per_caller"] = dict.fromkeys(m["builds"], "built")
        return record

    seeder.list_unit = lambda unit, rust=seeder.RUST: [comment(unit)]
    seeder.seed = built
    try:
        wrong += _step("seeded", e.seeded(run, log=log))
    finally:
        seeder.list_unit, seeder.seed = listed, seeded
    for n in sets.REGISTERED:
        for m in (run.store.get(f"seeded/{n}.classified") or {}).get("mutants", ()):
            if m["class"] != "equivalent-on-I":
                wrong.append(f"{n} {m['unit']}: the reference is {m['class']} against itself")

    yes = dev.Verdict(True, "accepted", "", 0.0)

    def developer(node: str) -> str:
        good = shipped(dev.TARGETS[node])
        return f"```rust\n{good.core.strip()}\n```\n\n```lean\n{good.proof.strip()}\n```\n"

    answers = iter([developer(n) for n in e.NODES for _ in e.DEVELOPERS])
    wrong += _step("develop", e.develop(run, lambda m: _Turns(m, next(answers)), log=log,
                                        gate=lambda *a, **k: yes))  # fmt: skip
    made = e.bodies(run)
    replies = iter([witness(b) for b in made for _ in e.READERS])
    wrong += _step("read", e.read(run, lambda m: _Turns(m, next(replies)), log=log))
    wrong += _step("judge", e.judge(run, log=log))
    for body in made:
        j = run.store.get(f"judge/{body.id}") or {}
        if not j.get("built"):
            wrong.append(f"{body.id}: a shipped core has no component: {j.get('why')}")
        elif j["refused"] != {m: [] for m in e.READERS} or j["reports"] != len(e.READERS):
            wrong.append(f"{body.id}: a good witness was refused: {j['refused']}")
        elif j["confirmed"] or j["baseline"]["differ"]:
            on = f"{j['baseline']['differ']} of {j['baseline']['cases']} cases"
            wrong.append(f"{body.id}: its shell differs from the shipped component on {on}")
    wrong += _step("slack", e.slacken(run, log=log))
    e.sheet(run)
    e.report(run)

    # Paper 3's bodies: every prompt and one good witness each, and one built a node.
    for node in (n for ns in t.F.values() for n in ns):
        found, _ = reader.p0_bodies(node)
        for body in found:
            reader.prompt(body)
            good, bad = reader.parse(witness(body), body)
            if bad or len(good) != 1:
                wrong.append(f"{body.id}: a good witness was refused: {bad}")
        path, why = e.build_body(run, found[0])
        print(f"P0 {node}: {'built' if path else why}", file=log, flush=True)
        if path is None:
            wrong.append(f"{found[0].id}: built when written, and now {why}")
    return wrong


def _step(name: str, code: int) -> list[str]:
    return [f"{name} ended with {code}"] if code else []


def main() -> int:
    wrong = rehearse()
    print("\n".join(wrong) or "nothing differed, and nothing stopped")
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
