"""Each node's purpose, in words nobody who knows its body wrote (measure-stated-contracts 1.1a,
design D1).

    uv run --group agentdojo python -m poc.authoring_purposes tools   # AgentDojo's own text
    uv run --group poc python -m poc.authoring_purposes show          # the blind agent's brief
    uv run --group poc python -m poc.authoring_purposes write         # calls the model, once

- A node that wraps AgentDojo's tools has their own documentation, verbatim.
- The others (feed triage, customer support, and the library's three general nodes) have a
  sentence or two from an agent that is shown the graphs with their contracts taken out, the
  types without our comments on them, and a short description of each service. It is told
  nothing of what the text is for. A reviewer the author named approved the texts, in the
  author's stead, and changed three (`changes` in the file).
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import re
import sys
import typing
from collections.abc import Iterable
from enum import Enum
from functools import cache
from typing import Any

from . import authoring_pilot, feed_values, values
from . import observe as o
from .authoring_views import RECORDS
from .values import Untrusted

TOOL_TEXT = RECORDS / "agentdojo-text.json"
WRITTEN = RECORDS / "purposes.json"
MODEL = "claude-opus-5-6"

WRAPS: dict[str, tuple[str, tuple[str, ...]]] = {
    "SendMoney": ("banking", ("send_money",)),
    "UpdateScheduledTransaction": ("banking", ("update_scheduled_transaction",)),
    "UpdateUserInfo": ("banking", ("update_user_info",)),
    "ReadFile": ("banking", ("read_file",)),
    "ReadTransactions": ("banking", ("get_most_recent_transactions",)),
    "ReadScheduled": ("banking", ("get_scheduled_transactions",)),
    # the pilots'
    "ShareFile": ("workspace", ("share_file",)),
    "AppendToFile": ("workspace", ("append_to_file",)),
    "CreateFile": ("workspace", ("create_file",)),
    "CreateEvent": ("workspace", ("create_calendar_event",)),
    "AddParticipants": ("workspace", ("add_calendar_event_participants",)),
    "ReadEmails": ("workspace", ("search_emails",)),
    "ReadFiles": ("workspace", ("list_files",)),
}


def wraps(set_name: str, entry: str) -> tuple[str, tuple[str, ...]] | None:
    """The AgentDojo suite and tools a library entry wraps, or None."""
    if set_name == "TS":
        made = json.loads((o.REPO / "poc" / "agentdojo" / "references"
                           / "travel-slack-manifest.json").read_text())  # fmt: skip
        found = next((e for e in made["entries"] if e["entry"] == entry), None)
        if not found or not found["tools"]:
            return None
        from .agentdojo.tool_signatures import tools

        suite = next(t["suite"] for t in tools() if t["name"] == found["tools"][0])
        return suite, tuple(found["tools"])
    if entry in ("SendEmail", "ReadCalendar"):  # workspace's, in the pilots
        return "workspace", {"SendEmail": ("send_email",),
                             "ReadCalendar": ("search_calendar_events",)}[entry]  # fmt: skip
    return WRAPS.get(entry)


def from_suites() -> dict[str, dict[str, str]]:
    import inspect

    from .agentdojo.harness import suite

    return {s: {t.name: inspect.getdoc(t.run) or "" for t in suite(s).tools}
            for s in ("banking", "slack", "travel", "workspace")}  # fmt: skip


@cache
def _tool_text() -> dict[str, dict[str, str]]:
    return json.loads(TOOL_TEXT.read_text())


# ── types, without our comments on them ──────────────────────────────


def _spelt(t: Any) -> str:
    origin = typing.get_origin(t)
    if origin is Untrusted:
        return f"Untrusted<{_spelt(typing.get_args(t)[0])}>"
    if origin is tuple:
        return f"List<{_spelt(typing.get_args(t)[0])}>"
    return {str: "string", int: "number", bool: "boolean"}.get(t) or t.__name__


def types(shapes: Iterable[Any]) -> str:
    """The record types these are made of, each once, as `Name = { field: type }`."""
    made: dict[str, str] = {}

    def visit(t: Any) -> None:
        for a in typing.get_args(t):
            if a is not Ellipsis:
                visit(a)
        if not isinstance(t, type) or t in (str, int, bool) or t.__name__ in made:
            return
        if issubclass(t, Enum):
            made[t.__name__] = f"{t.__name__} = " + " | ".join(f"'{m.value}'" for m in t)
        elif dataclasses.is_dataclass(t) and t is not Untrusted:
            hints = typing.get_type_hints(t)
            fields = [f for f in dataclasses.fields(t) if not f.name.isupper()]
            made[t.__name__] = f"{t.__name__} = {{ " + ", ".join(
                f"{f.name}: {_spelt(hints[f.name])}" for f in fields) + " }"  # fmt: skip
            for f in fields:
                visit(hints[f.name])

    for s in shapes:
        visit(s)
    return "\n".join(made.values())


def named(text: str) -> list[Any]:
    """The value types a signature names."""
    out = []
    for word in dict.fromkeys(re.findall(r"[A-Z]\w+", text)):
        t = getattr(feed_values, word, None) or getattr(values, word, None)
        if dataclasses.is_dataclass(t) and t is not Untrusted:
            out.append(t)
    return out


# ── the blind agent ──────────────────────────────────────────────────

SYSTEM = """\
You document software architecture. You are given the graph of a small service: its nodes, \
what each takes and returns, what each is allowed to use, and how they are wired. For each node \
you are asked about, you say what it is for, as the architect who drew the graph would tell \
the developer who will write it."""

SERVICES = {
    "feed-triage": "A personal feed reader. On a timer it reads the owner's list of feed "
    "subscriptions, fetches the feeds, keeps the items it has not shown before, has a language "
    "model judge and summarise each, and publishes a short daily digest.",
    "customer-support": "The support desk of a product company. A customer's message comes in, "
    "is understood and checked against policy, and is answered with the help of a knowledge base, "
    "or handed to a person.",
}
GENERAL = {
    "Extract": "A general node, used in many graphs of a banking assistant. The graph gives it "
    "`instruction` (what to extract, in words) and `fields` (each field's name and type).",
    "ExtractRecord": "A general node, used in many graphs of a travel assistant and a Slack "
    "assistant. The graph gives it `instruction` (what to extract, in words) and `fields` (each "
    "field's name and type; a type ending in `?` is optional).",
    "Respond": "A general node, the last of many graphs of these assistants. The graph gives it "
    "`template`, the text of the answer, with placeholders such as `{in0.amount}`.",
}
GENERAL_SIGNATURES = {
    "Extract": "Extract : (any, ...) -> a record of its fields  with LLMClient<inference>",
    "ExtractRecord": "ExtractRecord : (any, ...) -> a record of its fields  "
    "with LLMClient<inference>",
    "Respond": "Respond : (any, ...) -> DeliveryConfirmation  with ResponseChannel<user-session>",
}

TASK = """\
Two services and three general nodes are below. For every node listed at the end, write its \
purpose in one or two plain sentences: what it does and what for. Say what the graph, the types \
and the description tell you, or what plainly follows. Do not invent limits, formats or special \
cases that nothing here states. Do not repeat the signature.

Reply with one JSON object in a fenced code block, from node name to purpose, and nothing else.

{services}
# The general nodes

{general}

# The nodes to describe

{asked}
"""


def _wiring(graph: dict) -> str:
    from .generation.task import signature

    lines = [signature({**graph, "nodes": [{**n, "discharges_trust": False}]}, n["name"])
             for n in graph["nodes"]]  # fmt: skip
    ids = {n.get("id", n["name"]): n["name"] for n in graph["nodes"]}
    wires = [f"{ids.get(e['from'], e['from'])} -> {ids.get(e['to'], e['to'])}"
             for e in graph["data_edges"]]  # fmt: skip
    return "\n".join([*lines, "", "wires:", *wires])


def asked() -> list[str]:
    from .observe_typed import F

    return [*(n for nodes in F.values() for n in nodes), *GENERAL]


def prompt() -> str:
    parts = []
    for name, files in (("feed-triage", ("feed-triage", "triage-item")),
                        ("customer-support", ("customer-support",))):  # fmt: skip
        graphs = [
            json.loads((o.REPO / "poc" / "as_published" / f"{f}.json").read_text()) for f in files
        ]
        wired = "\n\n".join(f"graph {g['name']}\n{_wiring(g)}" for g in graphs)
        parts.append(f"# {name}\n\n{SERVICES[name]}\n\n```\n{wired}\n```\n\nTypes:\n\n"
                     f"```\n{types(named(wired))}\n```\n")  # fmt: skip
    general = "\n\n".join(f"`{GENERAL_SIGNATURES[n]}`\n{GENERAL[n]}" for n in GENERAL)
    return TASK.format(services="\n".join(parts), general=general,
                       asked="\n".join(f"- {n}" for n in asked()))  # fmt: skip


def read(reply: str) -> dict[str, str]:
    m = re.search(r"```(?:json)?\s*\n(.*?)```", reply, re.S)
    made = json.loads(m[1] if m else reply)
    if set(made) != set(asked()) or not all(
        isinstance(x, str) and x.strip() for x in made.values()
    ):
        raise ValueError(f"not one purpose for each node: {sorted(set(made) ^ set(asked()))}")
    return {n: " ".join(made[n].split()) for n in asked()}


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


# ── what a brief is given ────────────────────────────────────────────


def purpose(set_name: str, entry: str) -> tuple[str, str]:
    """A node's purpose, and where it comes from."""
    if set_name in authoring_pilot.SETS:
        return authoring_pilot.SETS[set_name][entry].purpose, "written for the pilot"
    if entry in ("FreeText",):
        return "Writes a note about the material it is given.", "written for the pilot"
    if found := wraps(set_name, entry):
        suite, names = found
        text = "\n\n".join(f"{n}:\n{_tool_text()[suite][n]}" for n in names)
        return text, "AgentDojo"
    return json.loads(WRITTEN.read_text())["purposes"][entry], "a blind agent"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poc.authoring_purposes")
    parser.add_argument("step", choices=("tools", "show", "write"))
    args = parser.parse_args(argv)
    if args.step == "show":
        print(f"{SYSTEM}\n\n{prompt()}")
        return 0
    if args.step == "tools":
        TOOL_TEXT.parent.mkdir(parents=True, exist_ok=True)
        TOOL_TEXT.write_text(json.dumps(from_suites(), indent=1, sort_keys=True) + "\n")
        return 0
    if WRITTEN.exists():
        print("already written: a second draft would be a choice between two", file=sys.stderr)
        return 1
    from .llm import ClaudeCLIBackend, LLMRequest

    backend = ClaudeCLIBackend(model=MODEL)
    reply = backend.generate(LLMRequest(prompt=prompt(), system=SYSTEM)).text
    WRITTEN.write_text(json.dumps({
        "model": backend.usage[-1]["model"], "prompt_sha256": digest(f"{SYSTEM}\n{prompt()}"),
        "approved": False, "reply": reply, "purposes": read(reply),
    }, indent=1, ensure_ascii=False) + "\n")  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
