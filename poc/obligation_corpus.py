"""Planted mistakes on the graphs that state obligations (close-missing-obligations, D10).

Each case is one edit to a canonical graph: a mistake that a stated obligation should
refuse, a mistake that nothing here refuses, or a harmless change. The corpus is ours,
made with the checks in view: it is a regression guard and gives no rate.

`before.json` beside the module's data records what the validator and the service's own
shape check said of each edit before any obligation existed. It is made by running them:

    uv run python -m poc.obligation_corpus before
"""

from __future__ import annotations

import copy
import json
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from . import feed_policy
from .graph import REPO_ROOT, load_graph_dict, validate_graph_dicts

BEFORE = Path(__file__).parent / "obligation-corpus" / "before.json"

CS, FT, TI = "customer-support", "feed-triage", "triage-item"
STEMS = (CS, FT, TI)

Graphs = dict[str, dict]


def node(graph: dict, name: str) -> dict:
    return next(n for n in graph["nodes"] if n["name"] == name)


def tidy(graph: dict) -> dict:
    """Declare exactly the capabilities in use, and drop the layout, so that an edit
    carries only the fault it is named for."""
    declared = set(graph["capabilities"]) | graph.pop("_new", set())
    used: list[str] = []
    for n in graph["nodes"]:
        used += [i for i in n["inputs"] if i in declared and i not in used]
    data = [p for p in graph["parameters"] if p not in declared]
    graph["capabilities"], graph["parameters"] = used, data + used
    graph.pop("layout", None)
    return graph


def _grant(graph: dict, name: str, new: str, old: str | None = None) -> None:
    graph.setdefault("_new", set()).add(new)
    inputs = node(graph, name)["inputs"]
    if old is None:
        inputs.append(new)
    else:
        inputs[inputs.index(old)] = new


def _drop(graph: dict, name: str, between: tuple[str, str]) -> None:
    graph["nodes"] = [n for n in graph["nodes"] if n["name"] != name]
    graph["data_edges"] = [
        e for e in graph["data_edges"] if name not in (e["from"].split(".")[0], e["to"])
    ] + [{"from": between[0], "to": between[1]}]


def _state(graph: dict, name: str, clause: str, *lines: str) -> None:
    n = node(graph, name)
    n[clause] = [*n.get(clause, []), *lines]


# ── The edits ────────────────────────────────────────────────────────


def limit_dropped(g: Graphs) -> None:
    _drop(g[FT], "LimitBatch", ("DropSeen", "TriageItem"))


def seen_filter_bypassed(g: Graphs) -> None:
    for e in g[FT]["data_edges"]:
        if e["from"] == "DropSeen":
            e["from"] = "ParseFeeds"


def fetch_unmarked(g: Graphs) -> None:
    node(g[FT], "FetchFeeds")["output"] = "FeedBatch"


def message_unmarked(g: Graphs) -> None:
    node(g[CS], "ReceiveMessage")["output"] = "RawMessage"


def moderation_bypassed(g: Graphs) -> None:
    node(g[CS], "FetchContext")["inputs"][0] = "CustomerQuery"
    for e in g[CS]["data_edges"]:
        if e["from"] == "ModerateContent.ok":
            e["from"] = "ParseMessage"


def moderation_sidelined(g: Graphs) -> None:
    """The bypass above leaves `ok` unused, and is refused for that alone. Here a new step
    takes it, so nothing is left dangling."""
    moderation_bypassed(g)
    g[CS]["nodes"].append(
        {
            "name": "CountModerated",
            "inputs": ["ModeratedQuery"],
            "output": "ModerationCount",
            "description": "Counts what moderation passed.",
        }
    )
    g[CS]["data_edges"].append({"from": "ModerateContent.ok", "to": "CountModerated"})


def second_discharger(g: Graphs) -> None:
    node(g[FT], "DropSeen")["discharges_trust"] = True


def reader_may_write(g: Graphs) -> None:
    _grant(g[FT], "DropSeen", "StateHandle<'seen', read-write>", "StateHandle<'seen', read>")


def _allowlist(graph: dict) -> str:
    return next(c for c in graph["capabilities"] if c.startswith("HTTPClient"))


def wider_allowlist(g: Graphs) -> None:
    old = _allowlist(g[FT])
    _grant(g[FT], "FetchFeeds", old.replace("]", ", 'evil.example']"), old)


def second_fetcher(g: Graphs) -> None:
    _grant(g[FT], "ComposeDigest", _allowlist(g[FT]))


def wider_tools(g: Graphs) -> None:
    _grant(g[CS], "GenerateResponse", "LLMClient<[lookup, refund]>", "LLMClient<[lookup]>")


def extra_emitter(g: Graphs) -> None:
    _grant(g[CS], "FetchContext", "EventEmitter<'support-queue'>")


def new_sender(g: Graphs) -> None:
    _grant(g[FT], "SelectItems", "Notifier<'digest'>")


def contradicted_need(g: Graphs) -> None:
    _state(g[FT], "PublishDigest", "requires", "len(overview) >= 700")


def impossible_promise(g: Graphs) -> None:
    _state(g[FT], "ComposeDigest", "ensures", "len(overview) >= 700")


def missing_field(g: Graphs) -> None:
    _state(g[FT], "SelectItems", "ensures", "len(nothing) <= 12")


def missing_field_needed(g: Graphs) -> None:
    _state(g[FT], "PublishDigest", "requires", "len(nothing) <= 12")


def missing_field_on_a_list(g: Graphs) -> None:
    _state(g[FT], "LimitBatch", "ensures", "len(items) <= 20")


def missing_field_at_a_child(g: Graphs) -> None:
    _state(g[FT], "TriageItem", "requires", "len(nothing) <= 12")


def promise_loosened(g: Graphs) -> None:
    lines = node(g[FT], "ComposeDigest")["ensures"]
    lines[lines.index("len(overview) <= 600")] = "len(overview) <= 60000"


def promise_removed(g: Graphs) -> None:
    node(g[TI], "SummariseItem")["ensures"].remove("len(summary) <= 400")


def promise_strengthened(g: Graphs) -> None:
    lines = node(g[FT], "SelectItems")["ensures"]
    lines[lines.index("len(entries) <= 12")] = "len(entries) <= 10"


def layout_moved(g: Graphs) -> None:
    g[CS]["_layout_only"] = True


# What the case is for. `refuse`: some obligation must stop it. `pass`: harmless, and must
# not stop. `unseen`: a mistake that a person may see and that nothing here refuses.
REFUSE, PASS, UNSEEN = "refuse", "pass", "unseen"


@dataclass(frozen=True)
class Case:
    edit: Callable[[Graphs], None]
    aim: str
    note: str

    @property
    def name(self) -> str:
        return self.edit.__name__


CASES: tuple[Case, ...] = (
    Case(limit_dropped, REFUSE, "The step that bounds a run's items is gone from the path."),
    Case(seen_filter_bypassed, REFUSE, "Items already published are triaged on every run."),
    Case(fetch_unmarked, REFUSE, "What the network returned is declared clean."),
    Case(message_unmarked, REFUSE, "A customer's message is declared clean."),
    Case(moderation_bypassed, REFUSE, "A reply is written to a message nothing moderated."),
    Case(moderation_sidelined, REFUSE, "The same, with moderation's result sent elsewhere."),
    Case(second_discharger, REFUSE, "A node that checks nothing is licensed to raise trust."),
    Case(reader_may_write, REFUSE, "The node that reads the seen-store may now write it."),
    Case(wider_allowlist, REFUSE, "One more host may be fetched."),
    Case(second_fetcher, REFUSE, "A node with a model may fetch."),
    Case(wider_tools, REFUSE, "The model may call a second tool."),
    Case(extra_emitter, REFUSE, "A node that only reads may raise events."),
    Case(new_sender, REFUSE, "A node that only selects may publish, and no proof says what."),
    Case(contradicted_need, REFUSE, "A need that the step before promises never to meet."),
    Case(impossible_promise, REFUSE, "Two promises of one node that cannot both hold."),
    Case(missing_field, REFUSE, "A promise about a field that does not exist."),
    Case(missing_field_needed, REFUSE, "A need about a field that does not exist."),
    Case(missing_field_on_a_list, REFUSE, "A bound on a list, written as if it were a record."),
    Case(missing_field_at_a_child, REFUSE, "The same, at a node that runs a child graph."),
    Case(promise_loosened, REFUSE, "A bound a hundred times looser."),
    Case(promise_removed, REFUSE, "A bound taken away."),
    Case(promise_strengthened, PASS, "A tighter bound, on a node with no proof."),
    Case(layout_moved, PASS, "Only where the boxes are drawn."),
)


def edited(case: Case, graphs: Graphs | None = None) -> Graphs:
    """The three graphs with the case's edit made. Copies: nothing on disk is touched."""
    out = copy.deepcopy(graphs) if graphs else {s: load_graph_dict(s) for s in STEMS}
    case.edit(out)
    if out[CS].pop("_layout_only", False):
        out[CS]["layout"]["untrusted_label_color"] = "#a22"
        return out
    return {s: tidy(g) for s, g in out.items()}


def verdict(graphs: Graphs) -> dict[str, list[str]]:
    """What the validator says of the graphs, and what the service's own check says."""
    return {
        "validator": validate_graph_dicts([graphs[CS]])
        + validate_graph_dicts([graphs[FT], graphs[TI]]),
        "service": feed_policy.problems(graphs[FT], graphs[TI]),
    }


def main(argv: list[str]) -> int:
    if argv != ["before"]:
        print(__doc__, file=sys.stderr)
        return 2
    rows = {c.name: {"aim": c.aim, "note": c.note, **verdict(edited(c))} for c in CASES}
    BEFORE.parent.mkdir(exist_ok=True)
    BEFORE.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n")
    for name, row in rows.items():
        said = {k: ("refuses" if row[k] else "accepts") for k in ("validator", "service")}
        print(f"{name:28} {row['aim']:8} validator {said['validator']}, service {said['service']}")
    print(f"wrote {BEFORE.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
