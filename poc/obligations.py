"""What each graph under obligation was last accepted as, and what stops the build
(close-missing-obligations 5.1, 5.2; design D7). Stdlib only: `make build` runs it.

Two checks, over every graph that states obligations, or that the record names:

- **uncovered**: a leaf node that acts outside has neither an accepted proof of what it
  sends nor an entry, with a reason, in `graphs/records/exemptions.json`;
- **stops**: something differs from `graphs/records/accepted.json` and is not on the short
  list of harmless differences (`HARMLESS`). Whatever this module has no rule for stops.

A stop passes once it is accepted:

    python -m poc.obligations accept "the reason"

which records the graphs as they are now, with each difference and the reason. The record
says that this was committed, and no more: it cannot tell who wrote it.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import contract_composition as cc  # noqa: E402
import contract_language as cl  # noqa: E402
from type_parser import (  # noqa: E402
    ParseError,
    is_assignable,
    parse_type,
    sum_roles,
    sum_variant_type,
    unparse,
)

from . import statements  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RECORD = Path("graphs/records/accepted.json")
EXEMPTIONS = Path("graphs/records/exemptions.json")
SHAPES = Path("graphs/records/records.json")

HARMLESS = {
    "promise": "the new promises imply the old, and nothing else of the node changed",
    "order": "the same needs, listed in another order",
    "grant": "a grant is removed, or narrower than the old one",
    "trust": "a mark is added, a discharger removed, or an input now from outside",
    "property": "a property is added",
    "exemption": "an exemption is removed",
    "proof": "a node has a proof where it had none",
}


@dataclass(frozen=True)
class Difference:
    """One thing that is not as accepted. `harmless` names its line of `HARMLESS`, or is
    empty: then it stops."""

    graph: str
    where: str
    what: str
    harmless: str = ""

    def __str__(self) -> str:
        return f"{self.graph}, {self.where}: {self.what}"


# ── What is compared ─────────────────────────────────────────────────


def _json(root: Path, rel: str | Path) -> Any:
    return json.loads((root / rel).read_text())


def live_graphs(root: Path = ROOT) -> dict[str, dict]:
    """Every graph file of the directory, by the graph's name."""
    files = (p for p in sorted((root / "graphs").glob("*.json")) if p.name != "schema.json")
    return {g["name"]: g for g in (json.loads(p.read_text()) for p in files)}


def _bare(graph: Mapping[str, Any]) -> dict:
    """The graph without what only a drawing reads."""
    out = {k: v for k, v in graph.items() if k != "layout"}
    out["data_edges"] = [
        {k: v for k, v in e.items() if k != "label_side"} for e in graph["data_edges"]
    ]
    return out


def _uncommented(lean: str) -> str:
    return re.sub(r"/-.*?-/|--[^\n]*", "", lean, flags=re.S)


def definitions(lean: str) -> dict[str, str]:
    """Each definition of Hosts.lean by name, whole, its comment left out."""
    text = _uncommented(lean)
    starts = [
        (m.start(), m[1])
        for m in re.finditer(
            r"^(?:@\[[^\]]*\] )?(?:abbrev|def|structure|inductive) (\S+)", text, re.M
        )
    ]
    ends = [s for s, _ in starts[1:]] + [len(text)]
    return {name: text[a:b].strip() for (a, name), b in zip(starts, ends, strict=True)}


def _rests_on(text: str, defs: Mapping[str, str]) -> dict[str, str]:
    """The definitions a statement's text uses, and those they use."""
    out: dict[str, str] = {}
    todo = [text]
    while todo:
        words = set(re.findall(r"[A-Za-z_][A-Za-z0-9_']*", todo.pop()))
        for name in sorted(words & set(defs) - set(out)):
            out[name] = defs[name]
            todo.append(defs[name])
    return dict(sorted(out.items()))


def component_of(root: Path, node: str) -> str:
    """The hash of the component that ships for a proved node. A proof is of the node's core,
    so this shows that the component changed, and not that it is right."""
    entry = _json(root, "proofs/receipts.json")["nodes"][node]
    name = Path(entry["body"]).name
    path = root / entry.get("component", f"poc/sandbox/wasm/{name}.wasm")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gate_side(root: Path, names: Iterable[str]) -> dict[str, dict]:
    """By graph and node, what a proved statement holds beyond the graph's own lines: the
    overlay's entry, the binding, and the Lean definitions these use; and the component."""
    overlay = _json(root, "proofs/overlay.json")["nodes"]
    bindings = _json(root, "proofs/lean/nodes.json")["nodes"]
    defs = definitions((root / "proofs/lean/Hosts.lean").read_text())
    wanted = set(names)
    out: dict[str, dict] = {}
    for node, entry in overlay.items():
        source = entry["source"].get("graph")
        graph = _json(root, source)["name"] if source else None
        if graph in wanted:
            binding = bindings[node]
            uses = _rests_on(json.dumps(binding), defs)
            out.setdefault(graph, {})[node] = {
                "overlay": entry,
                "binding": binding,
                "uses": uses,
                "component": component_of(root, node),
            }
    return out


def state(root: Path = ROOT, graphs: Mapping[str, dict] | None = None) -> dict:
    """Everything that is accepted together, of the graphs that state obligations."""
    live = graphs if graphs is not None else live_graphs(root)
    under = {n: _bare(g) for n, g in sorted(live.items()) if "obligations" in g}
    hosts = _uncommented((root / "proofs/lean/Hosts.lean").read_text())
    return {
        "graphs": under,
        # The nodes that run a graph and no body of their own: the runtime looks for a graph
        # of the node's name first, so a new file could take a proved node's place.
        "children": {
            n: sorted(x["name"] for x in g["nodes"] if x["name"] in live) for n, g in under.items()
        },
        # Whole, since an instance or a notation can change what a definition means.
        "hosts": hashlib.sha256(" ".join(hosts.split()).encode()).hexdigest(),
        "shapes": _json(root, SHAPES),
        "exemptions": _json(root, EXEMPTIONS)["nodes"],
        "gate": gate_side(root, under),
    }


def digest(accepted: Mapping[str, Any]) -> str:
    return hashlib.sha256(json.dumps(accepted, sort_keys=True).encode()).hexdigest()


# ── The differences ──────────────────────────────────────────────────


def _narrower(new: str, old: str) -> bool:
    """Whether the old grant could stand in wherever the new one is asked for."""
    try:
        return is_assignable(parse_type(old), parse_type(new))
    except ParseError:
        return False


def _marked(new: str, old: str) -> bool:
    """`new` is `old` with a mark of distrust added, to the whole or to some variants."""
    try:
        n, o = parse_type(new), parse_type(old)
    except ParseError:
        return False
    roles = sum_roles(o)
    if not roles:
        return unparse(n) == f"Untrusted<{unparse(o)}>"
    if sum_roles(n) != roles:
        return False
    for r in roles:
        a, b = sum_variant_type(n, r), sum_variant_type(o, r)
        if a is None or b is None or unparse(a) not in (unparse(b), f"Untrusted<{unparse(b)}>"):
            return False
    return True


def _implied(line: str, by: Iterable[str]) -> bool:
    """Whether the lines `by` imply `line`. What is not a bound on one path is implied only
    by itself, word for word."""
    by = [s.strip() for s in by]
    if line.strip() in by:
        return True
    try:
        need, others = cl.parse(line), [cl.parse(s) for s in by]
    except cl.ContractError:
        return False  # accepted in an earlier language, which nothing here reads
    if (bound := cc.bound(need)) is None:
        return False
    lines = [x for x in others if x.guard in (None, need.guard)]
    facts = [b for x in lines if (b := cc.bound(x)) is not None]
    return cc.unsatisfiable(facts) is None and cc.implies(facts, bound) == cc.IMPLIED


def _lines(node: Mapping[str, Any], clause: str) -> list[str]:
    return [s.strip() for s in node.get(clause) or []]


def _moved(new: list[str], old: list[str]) -> str:
    gone = [s for s in old if s not in new]
    come = [s for s in new if s not in old]
    parts = [f"no longer {s!r}" for s in gone] + [f"now {s!r}" for s in come]
    return "; ".join(parts) or "the same lines, in another order"


def _inputs(new: dict, old: dict, held: set[str], whole: bool = False) -> Iterable[tuple[str, str]]:
    """What changed of a node's inputs, or of a `whole` graph's: (what, harmless). A graph
    may list a grant beside a wider one it already held; a node's inputs pair one to one."""
    grants = [i for i in old["inputs"] if i in held]
    data_old = [i for i in old["inputs"] if i not in held]
    data_new = [i for i in new["inputs"] if i not in held]
    left = list(grants)
    # What each position of the new list stands for in the old one, to compare their order.
    stands: list[str | None] = [i if i in held and i in left and not left.remove(i) else None
                                for i in new["inputs"]]  # fmt: skip
    for at, i in enumerate(new["inputs"]):
        if i not in held or stands[at] is not None:
            continue
        if (wide := next((g for g in left if _narrower(i, g)), None)) is not None:
            left.remove(wide)
            stands[at] = wide
            yield f"it holds {i} in place of {wide}", "grant"
        elif whole and (wide := next((g for g in grants if _narrower(i, g)), None)) is not None:
            yield f"it holds {i} beside {wide}", "grant"
        else:
            yield f"it now holds {i}", ""
    for g in left:
        yield f"it no longer holds {g}", "grant"
    if data_new != data_old:
        same = len(data_new) == len(data_old)
        ok = same and all(n == o or _marked(n, o) for n, o in zip(data_new, data_old, strict=True))
        yield f"it takes {data_new}, not {data_old}", "trust" if ok else ""
    # A node takes its inputs, and a parent gives a graph its parameters, by position.
    now = [s or "data" for i, s in zip(new["inputs"], stands, strict=True) if s or i not in held]
    was = [i if i in held else "data" for i in old["inputs"]]
    for g in left:
        was.remove(g)
    if now != was and len(data_new) == len(data_old):
        yield "it takes them in another order", ""


def _node(graph: str, new: dict, old: dict, held: set[str]) -> list[Difference]:
    where = f"node {old['name']}"
    out = [Difference(graph, where, w, h) for w, h in _inputs(new, old, held)]
    if new["output"] != old["output"]:
        ok = "trust" if _marked(new["output"], old["output"]) else ""
        out.append(Difference(graph, where, f"it gives {new['output']}, not {old['output']}", ok))
    if new.get("discharges_trust", False) != old.get("discharges_trust", False):
        was = old.get("discharges_trust", False)
        what = "it may no longer raise trust" if was else "it may now raise trust"
        out.append(Difference(graph, where, what, "trust" if was else ""))
    known = {"name", "inputs", "output", "discharges_trust", "requires", "ensures"}
    for key in sorted((set(new) | set(old)) - known):
        if new.get(key) != old.get(key):
            out.append(Difference(graph, where, f"its `{key}` changed"))
    needs_new, needs_old = _lines(new, "requires"), _lines(old, "requires")
    if needs_new != needs_old:
        # Another order of the same lines asks for the same. Fewer or looser needs do not:
        # what the node was promised, and its proof assumed, is no longer asked for (D4).
        ok = sorted(needs_new) == sorted(needs_old)
        what = f"it needs {_moved(needs_new, needs_old)}"
        out.append(Difference(graph, where, what, "order" if ok else ""))
    said_new, said_old = _lines(new, "ensures"), _lines(old, "ensures")
    if said_new != said_old:
        ok = not out and all(_implied(s, said_new) for s in said_old)
        what = f"it promises {_moved(said_new, said_old)}"
        out.append(Difference(graph, where, what, "promise" if ok else ""))
    return out


def _obligations(graph: str, new: dict, old: dict) -> list[Difference]:
    out = []
    a, b = new.get("outside", {}), old.get("outside", {})
    for name in sorted(set(a) | set(b)):
        if a.get(name) != b.get(name):
            ok = "trust" if b.get(name) is False and a.get(name) is True else ""
            what = f"whether {name} is from outside: {a.get(name)}, was {b.get(name)}"
            out.append(Difference(graph, "obligations", what, ok))
    props_new, props_old = new.get("properties", []), old.get("properties", [])
    for p in props_old:
        if props_old.count(p) > props_new.count(p):
            out.append(Difference(graph, "obligations", f"no longer the property {json.dumps(p)}"))
    for p in props_new:
        if p not in props_old:
            what = f"now the property {json.dumps(p)}"
            out.append(Difference(graph, "obligations", what, "property"))
    for key in sorted((set(new) | set(old)) - {"outside", "properties"}):
        if new.get(key) != old.get(key):
            out.append(Difference(graph, "obligations", f"its `{key}` changed"))
    return out


def _graph(name: str, new: dict, old: dict) -> list[Difference]:
    out = []
    held = set(new["capabilities"]) | set(old["capabilities"])
    was = {n["name"]: n for n in old["nodes"]}
    now = {n["name"]: n for n in new["nodes"]}
    for n in now.keys() - was.keys():
        out.append(Difference(name, f"node {n}", "it is new"))
    for n in was.keys() - now.keys():
        out.append(Difference(name, f"node {n}", "it is gone"))
    for n in [n for n in was if n in now]:
        out += _node(name, now[n], was[n], held)
    if now.keys() == was.keys() and list(now) != list(was):
        out.append(Difference(name, "nodes", "they are listed in another order"))
    old_edges, new_edges = old["data_edges"], new["data_edges"]
    gone = [e for e in old_edges if e not in new_edges]
    come = [e for e in new_edges if e not in old_edges]
    out += [Difference(name, "edges", f"no longer {json.dumps(e)}") for e in gone]
    out += [Difference(name, "edges", f"now {json.dumps(e)}") for e in come]
    if not gone and not come and old_edges != new_edges:
        out.append(Difference(name, "edges", "they are listed in another order"))
    out += _obligations(name, new["obligations"], old["obligations"])
    # What the graph itself holds is for its parent to route: narrower or fewer is harmless.
    listed = [{"inputs": g["parameters"]} for g in (new, old)]
    moved = [Difference(name, "parameters", w.replace("it ", "the graph ", 1), h)
             for w, h in _inputs(listed[0], listed[1], held, whole=True)]  # fmt: skip
    out += moved
    if set(new["capabilities"]) != {p for p in new["parameters"] if p in held}:
        out.append(Difference(name, "capabilities", "they are not the grants among the parameters"))
    known = {"name", "nodes", "data_edges", "obligations", "parameters", "capabilities"}
    for key in sorted((set(new) | set(old)) - known):
        if new.get(key) != old.get(key):
            out.append(Difference(name, f"`{key}`", "it changed"))
    if not out and new != old:
        out.append(Difference(name, "the graph", "it differs in a way no rule here names"))
    return out


def differences(new: Mapping[str, Any], old: Mapping[str, Any]) -> list[Difference]:
    """Everything in which `new` is not `old`, both as `state` gives them."""
    out: list[Difference] = []
    for name in sorted(set(new["graphs"]) | set(old["graphs"])):
        a, b = new["graphs"].get(name), old["graphs"].get(name)
        if a is None:
            out.append(Difference(name, "the graph", "it no longer states any obligation"))
        elif b is None:
            out.append(Difference(name, "the graph", "it states obligations for the first time"))
        else:
            out += _graph(name, a, b)
        ga, gb = new["gate"].get(name, {}), old["gate"].get(name, {})
        for node in sorted(set(ga) | set(gb)):
            where = f"the proof of {node}"
            if node not in ga:
                out.append(Difference(name, where, "there is none any more"))
            elif node not in gb:
                out.append(Difference(name, where, "there is one now", "proof"))
            else:
                for part in ("overlay", "binding", "uses", "component"):
                    if ga[node].get(part) != gb[node].get(part):
                        what = {"overlay": "its overlay entry", "binding": "what the gate adds",
                                "uses": "a Lean definition its statement uses",
                                "component": "the component that ships for it"}[part]  # fmt: skip
                        out.append(Difference(name, where, f"{what} changed"))
        ca, cb = (set(s.get("children", {}).get(name, [])) for s in (new, old))
        for node in sorted(ca ^ cb):
            what = "it now runs a graph of its name, and no body" if node in ca else (
                "it no longer runs a graph of its name")  # fmt: skip
            out.append(Difference(name, f"node {node}", what))
    if new.get("hosts") != old.get("hosts"):
        out.append(Difference("every graph", "proofs/lean/Hosts.lean", "it changed"))
    for name in sorted(set(new["shapes"]) | set(old["shapes"])):
        if new["shapes"].get(name) != old["shapes"].get(name):
            out.append(Difference("every graph", "the record shapes", f"`{name}` changed"))
    for name in sorted(set(new["exemptions"]) | set(old["exemptions"])):
        if new["exemptions"].get(name) != old["exemptions"].get(name):
            gone = name not in new["exemptions"]
            what = "it is removed" if gone else "it is new or its reason changed"
            graph, _, node = name.partition(".")
            out.append(Difference(graph, f"the exemption of {node}", what,
                                  "exemption" if gone else ""))  # fmt: skip
    return out


# ── The two checks ───────────────────────────────────────────────────


def outward(graph: Mapping[str, Any], graphs: Mapping[str, dict]) -> dict[str, list[str]]:
    """The nodes of a graph that act outside it, and the grants they do it with. A node that
    runs a child graph is judged by the child's own nodes, if the child is under obligation."""
    out = {}
    for n in graph["nodes"]:
        if "obligations" in graphs.get(n["name"], {}):
            continue
        grants = [i for i in n["inputs"]
                  if i in graph["capabilities"] and statements.acts_outside(i)]  # fmt: skip
        if grants:
            out[n["name"]] = grants
    return out


def uncovered(root: Path = ROOT, graphs: Mapping[str, dict] | None = None) -> list[str]:
    """Each outward node of a graph under obligation with neither proof nor exemption."""
    live = graphs if graphs is not None else live_graphs(root)
    under = {n: g for n, g in live.items() if "obligations" in g}
    exempt = _json(root, EXEMPTIONS)["nodes"]
    proved = _json(root, "proofs/accepted.json")["nodes"]
    stated = _json(root, "proofs/statements.json")["statements"]
    marked = _json(root, "proofs/lean/nodes.json")["nodes"]
    problems = []
    known = set()
    for name, g in under.items():
        for node, grants in outward(g, live).items():
            key = f"{name}.{node}"
            known.add(key)
            source = proved.get(node, {}).get("source", {}).get("graph")
            # A node of a graph's name runs that graph, so no proof of a body speaks of it.
            has = node not in live and source is not None and _json(root, source)["name"] == name
            speaks = has and (
                any(c["atom"][0] in statements.OF_SENT for c in stated[node]["clauses"])
                or any(s.get("sends") for s in marked[node]["supplement"])
            )
            if speaks and key in exempt:
                problems.append(f"{key} is proved, and still listed as exempt")
            elif not speaks and not exempt.get(key, "").strip():
                problems.append(
                    f"{key} acts outside ({', '.join(grants)}) and has neither an accepted "
                    f"proof of what it sends nor an exemption with a reason"
                )
    problems += [f"{k} is exempt, and is no node that acts outside a graph under obligation"
                 for k in sorted(set(exempt) - known)]  # fmt: skip
    return problems


def stops(root: Path = ROOT, graphs: Mapping[str, dict] | None = None) -> list[str]:
    """Each difference from the accepted record that is not known to be harmless."""
    record = _json(root, RECORD)
    entries = record["acceptances"]
    if not entries or entries[-1].get("state") != digest(record["accepted"]):
        return [f"{RECORD} was edited without an entry that says why"]
    if any(not str(e.get(k) or "").strip() for e in entries for k in ("date", "changes", "reason")):
        return [f"an entry of {RECORD} lacks its date, its changes or its reason"]
    now = state(root, graphs)
    return [str(d) for d in differences(now, record["accepted"]) if not d.harmless]


def unrecorded(root: Path = ROOT, graphs: Mapping[str, dict] | None = None) -> list[str]:
    """The harmless differences: they pass, and undoing one would pass as well until the next
    acceptance records it."""
    old = _json(root, RECORD)["accepted"]
    return [str(d) for d in differences(state(root, graphs), old) if d.harmless]


def accept(reason: str, date: str, root: Path = ROOT) -> list[str]:
    """Record the graphs as they are, naming each difference, with a reason."""
    if not reason.strip():
        raise SystemExit("an acceptance needs a reason")
    path = root / RECORD
    now = state(root)
    if path.exists():
        record = json.loads(path.read_text())
        named = [str(d) for d in differences(now, record["accepted"])]
        if not named:
            return []
    else:
        record = {"_doc": "Written by `python -m poc.obligations accept`. What each graph under "
                  "obligation was last accepted as, and each acceptance: what had changed and "
                  "why. It shows that these were committed, and no more.",
                  "acceptances": []}  # fmt: skip
        named = ["the first record"]
    record["accepted"] = now
    record["acceptances"].append(
        {"date": date, "reason": reason.strip(), "changes": named, "state": digest(now)}
    )
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    return named


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "accept":
        import datetime

        named = accept(argv[1], datetime.date.today().isoformat())
        print("\n".join(f"accepted: {n}" for n in named) or "nothing had changed")
        return 0
    if argv != ["check"]:
        print(__doc__, file=sys.stderr)
        return 2
    problems = uncovered()
    for p in problems:
        print(f"obligations: {p}", file=sys.stderr)
    stopped = stops()
    for s in stopped:
        print(f"not as accepted: {s}", file=sys.stderr)
    if stopped:
        print('If each is meant: python -m poc.obligations accept "why"', file=sys.stderr)
    if problems or stopped:
        return 1
    for d in unrecorded():
        print(f"harmless, and not recorded: {d}")
    print("obligations: every outward node is proved or exempt, and nothing accepted has weakened")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
