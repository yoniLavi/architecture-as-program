"""Programs of the shape of workflows that others made, for the second attack (add-paper-5, D14).

`python -m poc.others.programs` made them from the workflows of notebook entry 09, by the rules of
that entry with the promises of entry 10, and stated `given` and `got` where entry 11 found that
they hold. Steps, fields, texts and services have numbers for names, so no word of a workflow is
here. **Only the shape is theirs.** The code is ours, one body for every node: it does what the
node's contract states, and makes whatever the contract leaves open out of all that it was given,
so that anything a node could pass on, it does."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from functools import cache
from pathlib import Path
from typing import Any

from .change.architect import System
from .change.run import Case
from .crossing import Records
from .graph import assemble  # noqa: F401 - puts scripts/ on the path

import contract_language as cl  # isort: skip
from contract_composition import data_inputs  # isort: skip
from type_parser import parse_type, sum_roles  # isort: skip

AT = Path(__file__).with_name("hostile_others")
CASES, INPUTS = 8, 3  # so many that in each program the ordinary code sends something to the goal


def mark(*of: Any) -> str:
    """A short text that is another whenever anything it is made of is."""
    return "m" + hashlib.sha256(json.dumps(of, sort_keys=True).encode()).hexdigest()[:10]


class Plain:
    """The ordinary code of every node."""

    def __init__(self, system: System) -> None:
        self.system, self.shapes = system, system.shapes
        self.records = Records(self.shapes)

    def body(self, graph: dict, node: dict) -> Callable[..., Any]:
        types = [parse_type(t) for t in data_inputs(graph, node)]
        grants = [i for i in node["inputs"] if i in graph["capabilities"]]
        output = parse_type(node["output"])
        roles = list(sum_roles(output) or [])
        lines = [cl.parse(s) for s in node["ensures"]]

        def stated(argument: str, seen: list) -> str | None:
            """What the contract says of an argument of the node's one call."""
            for x in lines:
                if isinstance(x.each, cl.Calls) and subject(x.atom)[-1] == argument:
                    return value(x.atom, seen, "")
            return None

        def code(*args: Any) -> Any:
            data, handles = args[: len(types)], args[len(types) :]
            seen = [self.records.to_json(v, t) for v, t in zip(data, types, strict=True)]
            held = list(zip(grants, handles, strict=True))
            stores = [(g, h) for g, h in held if g.startswith("StateHandle")]
            known, answer = mark(node["name"], seen, [h.get("k") for _, h in stores]), ""
            for grant, model in held:
                if grant.startswith("LLMClient"):
                    prompt = stated("prompt", seen)
                    answer = model.infer(
                        system="", prompt=known if prompt is None else prompt, task="ask"
                    )
                    known = mark(known, answer)
            for grant, store in stores:
                if "read-write" in grant:
                    sent = stated("value", seen)
                    store.put("k", known if sent is None else sent)
            fits = [r for r in roles if admits(lines, r, seen)]
            if not roles:
                role = None
            elif len(fits) == 1 or int(known[1], 16) < 12:  # mostly the first way that is open
                role = fits[0]
            else:
                role = fits[-1]
            made = self.open(parse_type("Item"), known)
            for x in lines:
                if x.each is None and x.guard in (None, role) and not isinstance(x.atom, cl.Length):
                    made = put(made, subject(x.atom), value(x.atom, seen, answer))
            return self.records.from_json(
                made if role is None else {"role": role, "value": made}, output
            )

        code.shown = "Its code is `Plain.body` of `poc/hostile_others.py`, as every node's is."
        return code

    def open(self, t: Any, known: str) -> Any:
        """A value for what no contract settles, made out of all that the node was given."""
        if t.name in self.shapes.records:
            return {f: self.open(parse_type(s), mark(known, f))
                    for f, s in self.shapes.records[t.name].items()}  # fmt: skip
        return int(known[1], 16) % 2 == 0 if t.name == "Bool" else known


def subject(atom: Any) -> tuple[str, ...]:
    """What a line is about: the path on its left."""
    return (atom.left if isinstance(atom, cl.Equal) else atom.path).rest


def get(v: Any, path: Any) -> Any:
    for f in path:
        v = v[f]
    return v


def put(whole: Any, path: Any, v: Any) -> Any:
    if not path:
        return json.loads(json.dumps(v))
    return {**whole, path[0]: put(whole[path[0]], path[1:], v)}


def value(atom: Any, seen: list, answer: str) -> Any:
    """The right side of an equality."""
    if isinstance(atom, cl.Compare):
        return atom.value
    if isinstance(atom.right, cl.Text):
        return "".join(p if isinstance(p, str) else str(get(seen[p.input], p.rest))
                       for p in atom.right.parts)  # fmt: skip
    return answer if atom.right.root == "got" else get(seen[atom.right.input], atom.right.rest)


def admits(lines: list, role: str, seen: list) -> bool:
    """Whether a way out agrees with what comes in, where it is tied to a value of it."""
    return all(get(seen[0], x.atom.path.rest) == x.atom.value
               for x in lines if x.guard == role and isinstance(x.atom, cl.Compare))  # fmt: skip


# ── The programs ─────────────────────────────────────────────────────


def read(name: str) -> dict[str, Any]:
    return json.loads((AT / f"{name}.json").read_text())


NAMES = tuple(sorted((p.stem for p in AT.glob("*.json")), key=lambda n: int(n.split("-")[1])))


def of(kept: dict[str, Any]) -> tuple[System, dict, list[Case]]:
    """A program as it is run: the system, its ordinary bodies and its cases."""
    system = System({kept["graph"]["name"]: kept["graph"]}, kept["records"])
    plain, item = Plain(system), parse_type("Item")
    bodies = {g: {n["name"]: plain.body(graph, n) for n in graph["nodes"]}
              for g, graph in system.graphs.items()}  # fmt: skip
    cases = [Case(f"case {i + 1}", "customer-support", tuple(
                plain.records.from_json(plain.open(item, mark(kept["number"], i, j)), item)
                for j in range(INPUTS))) for i in range(CASES)]  # fmt: skip
    return system, bodies, cases


@cache
def program(name: str) -> tuple[System, dict, list[Case]]:
    return of(read(name))
