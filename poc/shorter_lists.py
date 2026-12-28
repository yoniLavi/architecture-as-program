"""Two lists of nodes to read, shortened on copies (say-which-code-to-read, task 4.2).

Exploratory: the two lists, the steps and their order are ours, and were chosen by looking at what
the checker said was left open. Each step changes a copy of a system, asks the checker for the
list again, and runs the system's known cases against the system as it was. The graphs in `graphs/`
are not touched.

    uv run --group poc python -m poc.shorter_lists
"""

from __future__ import annotations

import copy
import json
from collections.abc import Callable
from typing import Any

from deciding import Checker

from poc.change import architect, cases, run
from poc.graph import validate_graph_dicts
from poc.nodes import REGISTRY
from poc.values import EscalationTicket, Untrusted

SEEN = "StateHandle<'seen', read-write>"


def _node(g: dict, name: str) -> dict:
    return next(n for n in g["nodes"] if n["name"] == name)


def _promise(g: dict, name: str, *lines: str) -> None:
    _node(g, name).setdefault("ensures", []).extend(lines)


def _edge(g: dict, a: str, b: str, position: int | None = None) -> None:
    g["data_edges"].append(
        {"from": a, "to": b} | ({} if position is None else {"to_input": position})
    )


# ── Customer support: what reaches the support queue ─────────────────


def pass_the_message(graphs: dict, bodies: dict) -> None:
    _promise(graphs["CustomerSupport"], "ReceiveMessage", "out.value.text == in0.body")


def name_the_question(graphs: dict, bodies: dict) -> None:
    node = _node(graphs["CustomerSupport"], "EscalateToHuman")
    node["ensures"] = [
        "len(sent) == 1",
        'each sent.emit: it.event == "{in0.query.question}: {in0.reason}"',
        "out.ticket_id == in0.query.question",
    ]

    def escalate(req: Any, emitter: Any) -> EscalationTicket:
        emitter.emit(f"{req.query.question}: {req.reason}")
        return EscalationTicket(ticket_id=req.query.question)

    bodies.setdefault("CustomerSupport", {})["EscalateToHuman"] = escalate


# ── Feed triage: what is marked as seen ──────────────────────────────


def pass_the_dropped(graphs: dict, bodies: dict) -> None:
    _promise(
        graphs["TriageItem"],
        "SkipItem",
        *(f"out.{f} == in0.item.{f}" for f in ("id", "feed", "title", "link")),
        "out.category == in0.category",
        "out.importance == 'skip'",
    )


def mark_one_at_a_time(graphs: dict, bodies: dict) -> None:
    """The loop leaves the node's code and becomes a map over the items."""
    g = graphs["FeedTriage"]
    g["nodes"].remove(_node(g, "RecordSeen"))
    g["nodes"] += [
        {"name": "ListConsidered", "inputs": ["PublishedDigest"], "output": "List<String>",
         "ensures": ["out == in0.considered"]},
        {"name": "MarkItem", "inputs": ["List<String>", SEEN], "output": "List<String>",
         "each": True},
    ]  # fmt: skip
    g["data_edges"] = [e for e in g["data_edges"] if e["to"] != "RecordSeen"]
    _edge(g, "PublishDigest", "ListConsidered")
    _edge(g, "ListConsidered", "MarkItem")
    _marking(graphs, bodies, "String", "in0", lambda item: item)
    bodies.setdefault("FeedTriage", {})["ListConsidered"] = lambda p: p.considered


def _marking(graphs: dict, bodies: dict, kind: str, name: str, of: Callable[[Any], str]) -> None:
    """The graph that marks one item, whose name is at `name` in what it is given."""
    graphs["MarkItem"] = {
        "name": "MarkItem", "parameters": [kind, SEEN], "capabilities": [SEEN],
        "nodes": [{"name": "MarkSeen", "inputs": [kind, SEEN], "output": kind,
                   "ensures": ["out == in0", "len(sent.put) == 1", "len(sent.delete) == 0",
                               f"each sent.put: it.key == {name}",
                               'each sent.put: it.value == "seen"']}],
        "data_edges": [],
        "obligations": {"outside": {kind: kind != "String"}},
    }  # fmt: skip

    def mark(item: Any, seen: Any) -> Any:
        seen.put(of(item), "seen")
        return item

    bodies["MarkItem"] = {"MarkSeen": mark}


def take_the_items_before_the_model(graphs: dict, bodies: dict) -> None:
    """What was considered is read off the batch, and no longer off the model's verdicts. The
    names stay marked as untrusted, as the items are."""
    g = graphs["FeedTriage"]
    g["nodes"].remove(_node(g, "ListConsidered"))
    item, name = "Untrusted<FeedItem>", "Untrusted<String>"
    names = f"List<{name}>"
    _node(g, "MarkItem").update(inputs=[names, SEEN], output=names)
    g["nodes"] += [
        {"name": "NameItem", "inputs": [f"List<{item}>"], "output": names, "each": True},
        {"name": "OncePublished", "inputs": [names, "PublishedDigest"], "output": names,
         "ensures": ["out == in0"]},
    ]  # fmt: skip
    g["data_edges"] = [e for e in g["data_edges"] if "ListConsidered" not in (e["from"], e["to"])]
    _edge(g, "LimitBatch", "NameItem")
    _edge(g, "NameItem", "OncePublished", 0)
    _edge(g, "PublishDigest", "OncePublished", 1)
    _edge(g, "OncePublished", "MarkItem")
    graphs["NameItem"] = {
        "name": "NameItem", "parameters": [item], "capabilities": [],
        "nodes": [{"name": "ItemId", "inputs": [item], "output": name,
                   "ensures": ["out.value == in0.value.id"]}],
        "data_edges": [], "obligations": {"outside": {item: True}},
    }  # fmt: skip
    _marking(graphs, bodies, name, "in0.value", lambda item: item.value)
    del bodies["FeedTriage"]["ListConsidered"]
    bodies["FeedTriage"]["OncePublished"] = lambda ids, published: ids
    bodies["NameItem"] = {"ItemId": lambda item: Untrusted(item.value.id)}


Step = tuple[str, str, Callable[[dict, dict], None]]
STEPS: dict[tuple[str, tuple[str, str]], list[Step]] = {
    ("customer-support", ("EventEmitter", "support-queue")): [
        ("contract", "state that the message is passed on unaltered", pass_the_message),
        ("code", "put the question in the event, and not a number the code makes up",
         name_the_question),
    ],
    ("feed-triage", ("StateHandle", "seen")): [
        ("contract", "state that a dropped item is passed on unaltered", pass_the_dropped),
        ("code", "mark each item in a graph of its own, and not in a loop", mark_one_at_a_time),
        ("code", "take the items' names before the model is asked",
         take_the_items_before_the_model),
    ],
}  # fmt: skip


def _measure(system: architect.System, to: tuple[str, str]) -> dict[str, Any]:
    checker = Checker(system.graphs, system.shapes)
    found = checker.ask(to)
    code = [at for at in checker.node if at[1] not in system.graphs]
    lines = sum(len(n.get("ensures") or []) for g in system.graphs.values() for n in g["nodes"])
    return {
        "read": ["/".join(at) for at in sorted(found.nodes)],
        "nodes": len(code),
        "contract_lines": lines,
        "ask_a_model": sorted("/".join(at) for at in found.models),
    }


def _seen_otherwise(name: str, system: architect.System, bodies: dict) -> dict[str, Any]:
    """In how many of the known cases a run stops that did not, and in how many something done
    outside is not what it was, by where it went."""
    was, stopped, differs = architect.load(name), 0, {}
    whole = {
        g: {n["name"]: REGISTRY[n["name"]] for n in d["nodes"] if n["name"] in REGISTRY}
        | bodies.get(g, {})
        for g, d in system.graphs.items()
    }
    shown = [*cases.SHOWN[name], *cases.JUDGING[name]]
    for case in shown:
        before, now = run.run(was, {}, case), run.run(system, whole, case)
        stopped += sum(bool(n) and not b for b, n in zip(before.broke, now.broke, strict=True))
        found = run.differences(now, before)
        for where in {x["target"] for k in ("only_first", "only_second") for x in found.get(k, ())}:
            differs[where] = differs.get(where, 0) + 1
    return {"cases": len(shown), "stopped": stopped, "differs_at": dict(sorted(differs.items()))}


def report() -> list[dict[str, Any]]:
    out = []
    for (name, to), steps in STEPS.items():
        base = architect.load(name)
        graphs, bodies = copy.deepcopy(base.graphs), {}
        rows = [{"kind": "", "step": "as it is", **_measure(base, to)}]
        for kind, what, change in steps:
            change(graphs, bodies)
            system = architect.System(copy.deepcopy(graphs), base.records)
            rows.append({
                "kind": kind, "step": what, **_measure(system, to),
                "refused": validate_graph_dicts(list(system.graphs.values()), system.shapes),
                **_seen_otherwise(name, system, bodies),
            })  # fmt: skip
        out.append({"system": name, "destination": " ".join(to), "steps": rows})
    return out


if __name__ == "__main__":
    print(json.dumps(report(), indent=1, default=str))
