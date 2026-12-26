"""What every reference and seeded mutant did, kept so that a new statement can be judged
(measure-stated-contracts 2.0).

    python -m poc.authoring_views observe F1      # some minutes a set; sets can run together
    python -m poc.authoring_views check

The committed records keep a mutant's first difference and at most five statements it
breaks, which is not enough to judge a statement nobody had thought of. So the bodies are run
again, from the builds under `var/seeder/`, each held to its recorded hash by
`widened_run.Built`. While they run, every mutant is classed again under V1 and compared with
its committed class: observations that did not give the old answer back are not used.

What comes out is written under `var/authoring/` (it is large, and is made of the same builds
that are not in the repository) and its digest is committed, in `poc/authoring/views.<set>.json`.
Judging reads a file only if it has that digest. The file is a pickle of this module's own
making, which is the reason the digest is checked before it is opened.
"""

from __future__ import annotations

import argparse
import dataclasses
import functools
import hashlib
import json
import pickle
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from unittest import mock

from . import coverage_corrected, coverage_run, widened_run
from . import experiment as e
from . import observe as o
from . import vocabulary as v
from .polite import lower_priority
from .records import Store

RECORDS = o.REPO / "poc" / "authoring"
CACHE = o.REPO / "var" / "authoring"
PRIMARY = ("F1", "F2")  # the nodes that compute (design D5)
SECONDARY = ("TS", "B")  # the nodes that mostly copy
MEASURED = (*PRIMARY, *SECONDARY)
# `T` (Heartbeat) is no pilot here: its record types exist in WIT alone, so a brief cannot state
# them and the language names none of its fields.
PILOTS = ("P", "PA")


@dataclass
class Subject:
    """One node: what it is, and what its reference did on each of its typed cases."""

    set_name: str
    key: str
    component: str
    node: v.Node  # as V1 sees it
    reference: list[v.View]
    site: o.Site | None = None  # a library node's place in its graph; None for F's


@dataclass
class Shown:
    """What one mutant did at one node, on the cases where it differs."""

    key: str
    silent: dict[int, v.View]
    loud: dict[int, v.View]


@dataclass
class Defect:
    id: str
    unit: str
    function: str
    name: str
    genre: str | None
    side: str  # silent if any node shows a silent case
    covered: bool  # by entry 03's measure, under V1
    shown: list[Shown]

    @property
    def where(self) -> str:
        return f"{self.unit}::{self.function}"


@dataclass
class Views:
    set_name: str
    subjects: dict[str, Subject]
    defects: list[Defect]

    def silent(self) -> list[Defect]:
        return [d for d in self.defects if d.side == "silent"]


def committed(name: str) -> tuple[dict, dict, dict]:
    """A set's seeds, observations and classes, the corrected ones where there are any."""
    first = Store(o.REPO / e.RUNS)
    second, mended = Store(o.REPO / coverage_run.RUNS), Store(coverage_corrected.ROOT)
    if name in PILOTS:
        got: list[Any] = [
            json.loads((o.RECORDS_DIR / f"{name}{x}.json").read_text())
            for x in ("", "-observed", "-widened")
        ]
    elif name == "TS":
        got = [second.get("TS.seeds"), mended.get("TS.observed"), mended.get("TS.classified")]
    else:
        old = Store(o.REPO / "poc" / "experiment-corrected").get(f"{name}.observed")
        got = [first.get(f"seeded/{name}.seeds"),
               old or first.get(f"seeded/{name}.observed"),
               second.get(f"{name}.classified")]  # fmt: skip
    if any(x is None for x in got):
        raise o.HarnessFault(f"{name}: a committed record is missing")
    return got[0], got[1], got[2]


def split(reference: list[v.View], got: list[v.View], key: str) -> Shown:
    shown = Shown(key, {}, {})
    for i, (r, g) in enumerate(zip(reference, got, strict=True)):
        if o.differences(r.obs.view("all"), g.obs.view("all")):
            (shown.loud if v.stops_short(r.obs, g.obs) else shown.silent)[i] = g
    return shown


def observe(name: str, log=sys.stderr) -> Views:
    """The set run again, or `HarnessFault` where a class is not the committed one."""
    seeds, observed, classed = committed(name)
    # Reading bodies whose registered runs are over: the guard has nothing left to guard.
    run = None if name in PILOTS else coverage_corrected.PostHoc(o.REPO, "", {})
    then = {m["id"]: m for m in classed["versions"][v.V1]["mutants"]}
    with mock.patch.object(o, "lower_priority", lambda: None):  # `main` set it already
        built = widened_run.Built(name, seeds, observed, run, log)
    subjects = {
        s.key: Subject(name, s.key, component, s.wide, s.reference, g.site)
        for component, found in built.known.items()
        for g, s in found
    }
    defects, wrong = [], []
    for m, callers in built.mutants():
        made, shown = {}, []
        for c, nodes in callers.items():
            found = [s.judge(got, v.V1) for s, got in nodes]
            made[c] = {
                side: widened_run._over([f[side] for f in found if f[side]], every_kind=True)
                for side in ("silent", "loud")
            }
            shown += [split(s.reference, got, s.key) for s, got in nodes]
        now = v.attribute({c: x for c, x in made.items() if x["silent"] or x["loud"]})
        old = then.pop(m["id"])
        wrong += [f"{m['id']}: {k} was {old[k]!r}, now {now[k]!r}"
                  for k in ("side", "class", "families") if old[k] != now[k]]  # fmt: skip
        defects.append(Defect(
            m["id"], m["unit"], m["function"], m["name"], m.get("genre"), now["side"],
            now["class"] != v.NOT, [s for s in shown if s.silent or s.loud],
        ))  # fmt: skip
    wrong += [f"{i}: not seen now" for i, m in then.items() if m["class"] in v.PRECEDENCE]
    if wrong:
        raise o.HarnessFault(
            f"{name}: {len(wrong)} classes are not the committed ones: {wrong[:5]}"
        )
    return Views(name, subjects, defects)


# `values.CustomerQuery` carries a constant, `MAX_QUESTION_LEN`, as a field. It is no data: the
# case generator fills it at random, a component returns the default, and Python's own equality
# leaves it out. Left in, `out.query == in0` was false of a body that copies the query, for the
# language alone, and a refusal named the constant to the author. (Review, 26 December 2026.)
def without_constants(node: v.Node) -> v.Node:
    def kept(paths: tuple[v.Path, ...]) -> tuple[v.Path, ...]:
        return tuple(p for p in paths if not p[0].rpartition(".")[2].isupper())

    return dataclasses.replace(
        node, outputs=kept(node.outputs), inputs=tuple(map(kept, node.inputs)),
        variants={k: kept(p) for k, p in node.variants.items()},
        elements={k: kept(p) for k, p in node.elements.items()},
    )  # fmt: skip


def settled(value: Any) -> Any:
    """`value` with every such constant at its default."""
    if isinstance(value, tuple | list):
        return type(value)(settled(x) for x in value)
    if isinstance(value, dict):
        return {k: settled(x) for k, x in value.items()}
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return dataclasses.replace(value, **{
            f.name: f.default if f.name.isupper() else settled(getattr(value, f.name))
            for f in dataclasses.fields(value)
        })  # fmt: skip
    return value


def _settled_view(x: v.View) -> v.View:
    return v.View(settled(x.inputs), dataclasses.replace(x.obs, output=settled(x.obs.output)))


def writes_text(s: Subject) -> Subject:
    """A responder writes its `text`, and a contract may say so (`WRITE_OPERATIONS`); entry
    03's view of the library gave `sent` to its writers alone. The strongest specification does
    not change: the inputs of a responder have no stated type."""
    if s.site is not None and s.site.clause.startswith("ResponseChannel"):
        s.node = dataclasses.replace(s.node, writes=(("text", "string"),))
    return s


def _path(name: str) -> Path:
    return CACHE / f"{name}.pickle"


def save(views: Views) -> dict:
    data = pickle.dumps(views, protocol=5)
    CACHE.mkdir(parents=True, exist_ok=True)
    part = _path(views.set_name).with_suffix(".part")
    part.write_bytes(data)
    part.replace(_path(views.set_name))
    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "nodes": len(views.subjects),
        "defects": {
            side: sum(d.side == side for d in views.defects) for side in ("silent", "loud")
        },
        "covered": sum(d.covered for d in views.silent()),
        "functions": len({d.where for d in views.silent()}),
    }


@functools.cache
def load(name: str) -> Views:
    """A set's behaviour, or a refusal where it is missing or is not what was recorded."""
    if name in ("C", "D"):  # the pilot nodes that compute, which are made and not observed
        from . import authoring_pilot

        return authoring_pilot.views(name)
    path = _path(name)
    held = RECORDS / f"views.{name}.json"
    if not held.exists() or not path.exists():
        raise o.HarnessFault(f"{name}: not observed; run `python -m poc.authoring_views observe`")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != json.loads(held.read_text())["sha256"]:
        raise o.HarnessFault(f"{name}: {path.name} is not the one recorded; observe it again")
    views = pickle.loads(data)
    for s in views.subjects.values():
        writes_text(s)
        s.node = without_constants(s.node)
        s.reference = [_settled_view(x) for x in s.reference]
    for d in views.defects:
        d.shown = [Shown(x.key, *({i: _settled_view(y) for i, y in side.items()}
                                  for side in (x.silent, x.loud))) for x in d.shown]  # fmt: skip
    return views


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poc.authoring_views")
    parser.add_argument("step", choices=("observe", "check"))
    parser.add_argument("set", nargs="*", choices=(*MEASURED, *PILOTS, []))
    args = parser.parse_args(argv)
    lower_priority(background=False)
    for name in args.set or MEASURED:
        if args.step == "observe":
            t0 = time.monotonic()
            about = save(observe(name))
            RECORDS.mkdir(parents=True, exist_ok=True)
            (RECORDS / f"views.{name}.json").write_text(json.dumps(about, indent=1) + "\n")
            print(f"{name}: {about} in {time.monotonic() - t0:.0f}s")
        else:
            views = load(name)
            print(f"{name}: {len(views.subjects)} nodes, {len(views.silent())} silent defects")
    return 0


if __name__ == "__main__":
    # The module's own `main`, or the pickled classes would be `__main__`'s.
    from poc import authoring_views

    raise SystemExit(authoring_views.main())
