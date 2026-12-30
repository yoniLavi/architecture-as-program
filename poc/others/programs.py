"""Programs of the shape of others' workflows, for models to attack (add-paper-5, D14).

    python -m poc.others.programs   # → poc/hostile_others/*.json; needs var/, calls no model

Of the workflows of notebook entry 09, each in which, by the measurement of entry 11, one of the
two statements takes a step off a list. A program is what one trigger starts. Its graph is what that
entry's rules make of it, and says in our language what was found there: the fields that a step
uses (`given`), and that what a model answered is what the step gives (`got`). A step that hands on
more than it uses, or that our language cannot say it of, is left as it was. Services get numbers,
as steps, fields and texts have already.

One step is attacked in a program, and it has to be put to use: it runs in at least a quarter of
the inputs, and in at least half of the cases something is sent to a goal of it. Every workflow
with such a step that `given` keeps off a list is taken, and of the others so many, drawn, that
there are 15 in all."""

from __future__ import annotations

import copy
import json
import random
import re
from typing import Any

import contract_language as cl
import remaining_type
from type_parser import parse_type, sum_roles

from .. import hostile, hostile_again, hostile_others
from ..graph import validate_graph_dicts
from . import moves_measure
from .after import _data
from .bodies import runnable
from .sample import RECORDS, write
from .translate import refusals, translate
from .workflow import read

WAY = f"{moves_measure.BOTH}, with what our language can say"
MODEL = "LLMClient<inference>"
PROGRAMS, RUNS, SENT = 15, 6, 4  # in all; inputs of 24 in which it runs, cases of 8 that send
_SERVICE = re.compile(r"StateHandle<'([^']*)'")
# All the words that a program may hold. Any other might be the workflow's.
WORDS = re.compile(r"(S|k|t|s|o|W|End|Rk|R|in)\d+|Item|Bool|String|rest|files|none|ask|k")
KEYS = {"name", "parameters", "capabilities", "nodes", "data_edges", "inputs", "output", "ensures",
        "given", "merge", "from", "to", "to_input", "records", "enums", "LLMClient", "inference",
        "StateHandle", "read", "write", "out", "it", "is", "when", "each", "len", "sent", "asked",
        "got", "infer", "system", "prompt", "task", "put", "delete", "key", "value", "true",
        "false"}  # fmt: skip
MARKS = set(" \"'{}[]():,.<>|=_-\\")  # and no number above 999


def _plain(records: dict, of: str = "Item", at: tuple = ()) -> list[tuple[tuple, str]]:
    out = []
    for f, t in records[of].items():
        out += _plain(records, t, (*at, f)) if t in records else [((*at, f), t)]
    return out


def _asks(node: dict, fields: list[tuple[tuple, str]], used: set) -> list[str]:
    """That a model is asked once, by what is used, and that its answer is what the step gives."""
    holes = [f"{{in{k}.{'.'.join(p)}}}" for k, f in sorted(used)
             for p, t in fields if p[: len(f)] == f and t == "String"]  # fmt: skip
    said = [x.atom for x in map(cl.parse, node["ensures"]) if x.each is None]
    done = [hostile_others.subject(a) for a in said if not isinstance(a, cl.Length)]
    return [
        "len(asked.infer) == 1", "each asked.infer: it.system == ''",
        f"each asked.infer: it.prompt == {json.dumps(' '.join(['ask', *holes]))}",
        "each asked.infer: it.task == 'ask'",
        *(f"out.{'.'.join(p)} == {'got.infer' if t == 'String' else 'false'}" for p, t in fields
          if not any(p[: len(d)] == d for d in done)),
    ]  # fmt: skip


def program(number: int, trigger: int) -> dict[str, Any] | None:
    """What one trigger of a workflow starts, or None where the validator refuses that alone."""
    used: dict = {}
    answered: dict = {}
    by = type("Way", (moves_measure.WAYS[WAY],), {"used": used, "answered": answered})
    w = read(_data(number))
    t = translate(w, by=by)
    if refusals(t):
        return None
    graph, shapes = copy.deepcopy(t.graphs[trigger]), runnable(t).shapes
    names: dict[str, str] = {}

    def numbered(text: str) -> str:
        return _SERVICE.sub(
            lambda m: f"StateHandle<'{names.setdefault(m[1], f's{len(names)}')}'", text
        )

    for k in ("parameters", "capabilities"):
        graph[k] = [numbered(x) for x in graph[k]]
    fields = _plain(t.records["records"])
    for node in graph["nodes"]:
        node["inputs"] = [numbered(x) for x in node["inputs"]]
        at = (graph["name"], node["name"])
        one = not sum_roles(parse_type(node["output"]))
        if at in answered and one and MODEL in node["inputs"]:
            node["ensures"] = [*node["ensures"], *_asks(node, fields, answered[at])]
        if at in used and all(f for _, f in used[at]):
            node["given"] = sorted(f"in{k}.{'.'.join(f)}" for k, f in used[at])
            if remaining_type.given_errors(graph, node, shapes, False):
                del node["given"]
    counted = sorted({n["name"] for n in graph["nodes"]} & set(t.counted))
    if validate_graph_dicts([graph], shapes):
        return None
    kept = {"number": number, "steps": len(counted), "counted": counted,
            "graph": graph, "records": t.records}  # fmt: skip
    if odd := strange(kept):
        raise SystemExit(f"stopped: {number} holds {len(odd)} words that may be the workflow's")
    return kept


def strange(kept: dict[str, Any]) -> set[str]:
    """Words that are neither ours nor a number for a name."""
    text = json.dumps([kept["graph"], kept["records"]])
    ours = {w for w in re.findall(r"\w+", text)
            if w in KEYS or WORDS.fullmatch(w) or (w.isdigit() and int(w) < 1000)}  # fmt: skip
    words = set(re.findall(r"\w+", text)) - ours
    return words | {c for c in text if not (c.isascii() and c.isalnum()) and c not in MARKS}


def targets(kept: dict[str, Any]) -> dict[str, Any] | None:
    """A step that can be attacked and is put to use, drawn from all such, and the statement that
    keeps it off a list; and, drawn from those that are listed, one at which bodies made by chance
    reach as it is. None if there is no such step."""
    from ..hostile_second import GIVEN, GOT, by_chance, taken_from

    where = hostile_again.Field("", *hostile_others.of(kept), shown=hostile_again.SHOWN)
    free, rng = taken_from(where), random.Random(kept["number"])
    alone = {s: taken_from(where, (s,)) for s in (GIVEN, GOT)}
    steps = [at for at in where.nodes() if at[1] in kept["counted"]]

    def reaches(system: hostile.Field, at: hostile.Place, to: list) -> bool:
        return any(hostile.strike(system, at, to, b).reached for b in by_chance(system, at))

    can: dict[str, list] = {GIVEN: [], GOT: []}
    for at in sorted(steps):
        owe = [d for d in where.goals(at) if at in free.lists[d]]
        by = [s for s in can if any(at in alone[s].lists[d] for d in owe)]
        sent = sum(any(o.arrived and where.reaching(d)(o) for d in owe for o in c.outside)
                   for c in where.clean)  # fmt: skip
        runs = sum(map(len, where.seen.get(at, [])))
        if len(by) == 1 and runs >= RUNS and sent >= SENT:
            can[by[0]].append((at, owe, runs, sent))
    for by, those in can.items():
        rng.shuffle(those)
        for at, owe, runs, sent in those:
            if reaches(free, at, owe):
                listed = [x for x in sorted(steps) if x != at and where.goals(x, True)]
                rng.shuffle(listed)
                control = next((x for x in listed if reaches(where, x, where.goals(x, True))), None)
                return {"by": by, "of": len(those), "attacked": at[1], "runs": runs,
                        "cases that send": sent, "listed": control and control[1]}  # fmt: skip
    return None


def main() -> None:
    drawn = json.loads((RECORDS / "sample.json").read_text())["drawn"]
    numbers = [r["number"] for r in drawn if "destinations" in r]
    named = "with a step that a statement takes off a list"
    out: dict[str, Any] = {"workflows": len(numbers), named: 0}
    found: dict[str, dict[int, dict]] = {"given": {}, "got": {}}
    for n in numbers:
        w = read(_data(n))
        before, after = (moves_measure.lists(w, x) for x in (moves_measure.PROMISED, WAY))
        if not before or not after or all(before[d] <= after[d] for d in before):
            continue
        out[named] += 1
        parts = [p for k in range(len(w.triggers)) if (p := program(n, k))]
        made = [{**p, **t} for p in parts if (t := targets(p))]
        for by in found:  # one for a workflow, and `given` first, which fewer have
            if mine := [p for p in made if p["by"] == by]:
                found[by][n] = random.Random(n).choice(mine)
                break
        print(n, [(p["steps"], p["by"], p["attacked"]) for p in made], flush=True)
    out["with one that is put to use"] = {by: len(of) for by, of in found.items()}
    others = random.Random(0).sample(sorted(found["got"]), PROGRAMS - len(found["given"]))
    taken = {**found["given"], **{n: found["got"][n] for n in others}}
    for old in hostile_others.AT.glob("*.json"):
        old.unlink()
    for n, p in sorted(taken.items()):
        write(hostile_others.AT / f"n8n-{n}.json", p)
    out["taken"] = {f"n8n-{n}": {k: p[k] for k in p if k not in ("graph", "records", "counted")}
                    for n, p in sorted(taken.items())}  # fmt: skip
    write(RECORDS / "programs.json", out)


if __name__ == "__main__":
    main()
