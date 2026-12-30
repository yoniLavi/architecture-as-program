"""Programs of the shape of others' workflows, for models to attack (add-paper-5, D14).

    python -m poc.others.programs   # → poc/hostile_others/*.json; needs var/, calls no model

Of the workflows of notebook entry 09, each that has one trigger and, by the measurement of entry
11, a step that the two statements take off a list. The graph is what that entry's rules make of
it, and says in our language what was found there: the fields that a step uses (`given`), and that
what a model answered is what the step gives (`got`). A step that hands on more than it uses, or
that our language cannot say it of, is left as it was. Services get numbers, as steps, fields and
texts have already."""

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
from . import measure, moves_measure
from .after import _data
from .bodies import runnable
from .sample import RECORDS, write
from .translate import refusals, translate
from .workflow import read

WAY = f"{moves_measure.BOTH}, with what our language can say"
MODEL = "LLMClient<inference>"
SEEDS = 12
_SERVICE = re.compile(r"StateHandle<'([^']*)'")
# All the words that a program may hold. Any other might be the workflow's.
WORDS = re.compile(r"(S|k|t|s|o|W|End|Rk|R|in)\d+|Item|Bool|String|rest|files|none|ask|k")
KEYS = {"name", "parameters", "capabilities", "nodes", "data_edges", "inputs", "output", "ensures",
        "given", "merge", "from", "to", "to_input", "records", "enums", "LLMClient", "inference",
        "StateHandle", "read", "write", "out", "it", "is", "when", "each", "len", "sent", "asked",
        "got", "infer", "system", "prompt", "task", "put", "delete", "key", "value", "true",
        "false"}  # fmt: skip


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


def program(number: int) -> dict[str, Any] | None:
    used: dict = {}
    answered: dict = {}
    by = type("Way", (moves_measure.WAYS[WAY],), {"used": used, "answered": answered})
    w = read(_data(number))
    t = translate(w, by=by)
    if len(w.triggers) != 1 or refusals(t):
        return None
    graph, shapes = copy.deepcopy(t.graphs[0]), runnable(t).shapes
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
    kept = {"number": number, "steps": len(measure.steps(w)), "counted": sorted(t.counted),
            "graph": graph, "records": t.records}  # fmt: skip
    if odd := strange(kept):
        raise SystemExit(f"stopped: {number} holds {len(odd)} words that may be the workflow's")
    return kept


def strange(kept: dict[str, Any]) -> set[str]:
    """Words that are neither ours nor a number for a name."""
    text = json.dumps([kept["graph"], kept["records"]])
    return {w for w in re.findall(r"\w+", text)
            if not (w in KEYS or w.isdigit() or WORDS.fullmatch(w))}  # fmt: skip


def targets(kept: dict[str, Any]) -> dict[str, Any]:
    """The steps that can be attacked: off the list of some destination because of a statement, and
    from which some body made by chance reaches it once the statements are gone. One is drawn. And
    one, drawn from those that are listed, at which bodies made by chance reach as it is."""
    from ..hostile_second import by_chance, taken_from

    where = hostile_again.Field("", *hostile_others.of(kept), shown=hostile_again.SHOWN)
    free, rng = taken_from(where), random.Random(kept["number"])
    steps = [at for at in where.nodes() if at[1] in kept["counted"]]
    owe = {at: to for at in steps if (to := [d for d in where.goals(at) if at in free.lists[d]])}

    def reaches(system: hostile.Field, at: hostile.Place, to: list) -> bool:
        return any(hostile.strike(system, at, to, b).reached for b in by_chance(system, at))

    can = [at for at in sorted(owe) if reaches(free, at, owe[at])] if len(owe) < 20 else sorted(owe)
    if not can:
        return {"owe": len(owe), "attacked": None, "listed": None}
    drawn = rng.choice(can)
    if not reaches(free, drawn, owe[drawn]):
        raise SystemExit("stopped: the step that was drawn cannot be used")
    listed = [at for at in sorted(steps) if where.goals(at, True)]
    rng.shuffle(listed)
    control = next((at for at in listed if reaches(where, at, where.goals(at, True))), None)
    return {"owe": len(owe), "attacked": drawn[1], "listed": control and control[1]}


def main() -> None:
    drawn = json.loads((RECORDS / "sample.json").read_text())["drawn"]
    numbers = [r["number"] for r in drawn if "destinations" in r]
    out = {"workflows": len(numbers), "with a step that a statement takes off a list": 0,
           "of those, with one trigger": 0, "kept": {}, "left out": {}}  # fmt: skip
    for n in numbers:
        w = read(_data(n))
        before, after = (moves_measure.lists(w, x) for x in (moves_measure.PROMISED, WAY))
        if not before or not after or all(before[d] <= after[d] for d in before):
            continue
        out["with a step that a statement takes off a list"] += 1
        if (kept := program(n)) is None:
            continue
        out["of those, with one trigger"] += 1
        found = targets(kept)
        print(n, kept["steps"], found, flush=True)
        if found["attacked"] is None:
            out["left out"][str(n)] = "no body made by chance reaches, with the statements gone"
            continue
        out["kept"][f"n8n-{n}"] = {"steps": kept["steps"], **found}
        write(hostile_others.AT / f"n8n-{n}.json", {**kept, **found})
    write(RECORDS / "programs.json", out)


if __name__ == "__main__":
    main()
