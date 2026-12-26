"""What a contract's author is shown, and how its reply is read (measure-stated-contracts 1.1 to
1.3, design D1 and D2).

The brief is what an architect has: purpose, signature, types, parameters, grants and what
those grants let the node call. It holds no body, defect, case or result, and does not say that
a graph states a contract for the node where one does. `poc/withheld.py` holds each to that.

The two arms share the brief and differ in the form they write: sentences of the contract
language, held to the node by `authoring_judge.statement`, or Python checks, held to a list by
`authoring_free.admit`. What is refused goes back with the reason, `REPAIRS` times. What still
stands then is the contract, and what is still refused is dropped and counted.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from . import authoring_free as free
from . import authoring_judge as j
from . import authoring_purposes as purposes
from . import observe as o
from . import widened
from .authoring_views import Subject

REPAIRS = 2
MOST = 20  # statements in one contract

SYSTEM = """\
You are a software architect. You specify the parts of a system precisely, and other people \
write the code. You state what every correct implementation must do, and nothing that a correct \
implementation could do otherwise."""

# ── the node ─────────────────────────────────────────────────────────

NODE = """\
# The node

A node is a function in a graph. It takes its inputs, may call what it is granted and nothing \
else, and returns its output.

```
{signature}
```

**What it is for.** {purpose}

{decided}**Types**

```
{types}
```

{notes}{params}**What its grants let it call**

{operations}
"""

_BASE = {"strings": "List<string>"}


def _record(name: str, fields: dict[str, str]) -> str:
    made = (f"{f}{'?' if t.endswith('?') else ''}: {_BASE.get(t.rstrip('?'), t.rstrip('?'))}"
            for f, t in fields.items())  # fmt: skip
    return f"{name} = {{ {', '.join(made)} }}"


@dataclass(frozen=True)
class Told:
    """What an author is given beyond the first run's brief (the follow-up, design D9)."""

    decisions: bool = False  # what the node's architect decided, beside its purpose
    answers: bool = False  # what each call was answered, in what a free check is given


PLAIN = Told()
DECISIONS = o.REPO / "poc" / "authoring" / "decisions.json"


def decisions(s: Subject) -> tuple[str, ...]:
    if s.set_name in ("C", "D"):
        from .authoring_pilot import SETS

        return SETS[s.set_name][s.key].decided
    return tuple(json.loads(DECISIONS.read_text())["decisions"][s.node.name])


def _decided(s: Subject) -> str:
    made = decisions(s)
    if not made:
        return ""
    return "**What has been decided of it**\n\n" + "\n".join(f"- {x}" for x in made) + "\n\n"


@dataclass(frozen=True)
class Node:
    """What the brief says of one node."""

    name: str
    purpose: str
    source: str  # where the purpose comes from
    signature: str
    types: str
    params: dict[str, Any]
    grants: tuple[str, ...]


def _library(s: Subject) -> Node:
    assert s.site is not None
    entry = o.SETS[s.set_name]["catalogue"][s.site.entry]
    records = o.records_of(s.set_name)
    params = j.parameters(s)
    given = (entry.inputs or ("",))[0]
    takes = [given] if given in records else ["any"] * len(s.node.inputs)
    types = [_record(given, records[given])] if given in records else []
    gives = {"writer": "Receipt", "respond": "DeliveryConfirmation"}.get(entry.family, "any")
    if gives == "Receipt":
        types.append("Receipt = { result: any }")
    elif gives == "DeliveryConfirmation":
        types.append("DeliveryConfirmation = { session_id: string, delivered: boolean }")
    elif entry.family == "extract":
        gives = "Extracted"
        types.append(_record("Extracted", params["fields"]))
    elif s.node.outputs and s.node.outputs[0][0]:  # a fixture's named fields
        gives = "Note"
        types.append(_record("Note", dict(s.node.outputs)))
    if "any" in takes or gives == "any":
        types.append("any is a JSON value whose shape the graph does not state.")
    text, source = purposes.purpose(s.set_name, s.site.entry)
    return Node(s.site.entry, text, source,
                f"{s.site.entry} : ({', '.join(takes)}) -> {gives}\n  with {s.site.clause}",
                "\n".join(types), params, (s.site.clause,))  # fmt: skip


def describe(s: Subject) -> Node:
    if s.site is not None:
        return _library(s)
    text, source = purposes.purpose(s.set_name, s.node.name)
    if s.set_name in ("C", "D"):
        from .authoring_pilot import SETS

        p = SETS[s.set_name][s.key]
        shown = purposes.types([*p.inputs, *p.outputs.values()])
        return Node(s.key, text, source, p.signature, shown, {}, p.grants)
    from .generation.subjects import BY_NODE, graph_for
    from .generation.task import signature

    graph = graph_for(BY_NODE[s.node.name].graph)
    bare = {**graph, "nodes": [{**n, "discharges_trust": False} for n in graph["nodes"]]}
    line = signature(bare, s.node.name)
    return Node(s.node.name, text, source, line, purposes.types(purposes.named(line)), {},
                j.grants(s))  # fmt: skip


# What each operation answers, for a check that is shown it.
ANSWERS = {
    "wall-clock.now": '`{"seconds": number, "nanoseconds": number}`, counted from the start '
    "of 1970, UTC",
    "wall-clock.resolution": '`{"seconds": number, "nanoseconds": number}`',
    "state-read.get": "a text, or `None` where the store has no such key",
    "state-rw.get": "a text, or `None` where the store has no such key",
    "state-rw.put": "`None`",
    "state-rw.delete": "`None`",
    "http-client.get": "a text",
    "http-client.fetch": '`{"ok": text}`, or `{"err": text}`',
    "kb-read.lookup": "a list of texts",
    "notifier.notify": "`True` or `False`",
    "response-channel.send": '`{"session": text, "delivered": True or False}`',
}


def _calls(s: Subject, answers: bool = False) -> str:
    found = j.operations(s)
    if not found:
        return "Nothing. It computes its output from its inputs."
    writes = widened.write_ops()
    lines = []
    for op in found:
        if op == "model":
            lines.append("- `model`: asks a language model, and is answered with text")
            continue
        iface, name = op.split(".", 1)
        args = ", ".join(o.ARGS[(iface, name)][0])
        lines.append(f"- `{op}({args})`" + (", a write" if op in writes else "")
                     + (f"; its answer is {ANSWERS[op]}" if answers else ""))  # fmt: skip
    # Said since the pilot's second version: the first left it out, and a statement of what a
    # model's answer would hold was the commonest false one, in both arms.
    lines += [
        "",
        "What a call answers is not in the node's hands. A model may answer with anything, "
        "whatever it was asked, and a service may answer with nothing, or with an error.",
    ]
    return "\n".join(lines)


def brief(s: Subject, told: Told = PLAIN) -> str:
    n = describe(s)
    notes = []
    if "?" in n.types:
        notes.append("A field marked `?` is optional: it may be missing, or null.")
    if "Untrusted<" in n.signature:
        notes.append("`Untrusted<T>` holds a T that came from outside, as `{ value: T }`.")
    if n.source == "AgentDojo":
        notes.append("The purpose is the documentation of what the node wraps. The names there "
                     "may differ from the node's own fields.")  # fmt: skip
    params = ""
    if n.params:
        shown = json.dumps(n.params, indent=1, ensure_ascii=False)
        params = f"**Its parameters, fixed by the graph**\n\n```json\n{shown}\n```\n\n"
    purpose = f"\n\n{n.purpose}" if "\n" in n.purpose else n.purpose
    return NODE.format(signature=n.signature, purpose=purpose, types=n.types,
                       notes="".join(f"{x}\n\n" for x in notes), params=params,
                       decided=_decided(s) if told.decisions else "",
                       operations=_calls(s, told.answers))  # fmt: skip


# ── the two arms ─────────────────────────────────────────────────────

_ASK = """\
# What to write

State what must hold every time the node returns an output, for *every* correct implementation \
of it: what it returns, what it sends, and how these relate to what it was given. Your statements \
are checked while the node runs. One that a correct implementation breaks stops correct code, \
which is worse than not having it, so think of the inputs it will meet: empty text, an empty list, \
a missing optional field, a call that was not needed. One that no wrong implementation could break \
is of no use. Its inputs may be any values of their types, whatever the nodes before it are for, \
so do not count on them for anything the types do not say. The node may also fail and return \
nothing; nothing is asked of it then.

Write as many as are worth having, at most {most}, or none if there is nothing you can be sure of.
"""

LANGUAGE = """\
# The contract language

One statement to a line. Each must hold; there is no `and`, `or`, `not` or arithmetic.

- `path == value`, and `!=`, `<`, `<=`, `>`, `>=`: a field of the output against a literal. A \
literal is a quoted string, a whole number, `true` or `false`.
- `path in ['a', 'b']`: a field of the output is one of these.
- `present(path)`: the output has this field.
- `len(path) <= 10`, with any comparison: the length of a text or a list.
- `out.a == in0.b`: a field of the output equals a field of an input. `in0` is the first input, \
`in1` the second. Only `==`.
- `sent.a == in0.b`: in every write the node makes, that argument equals that field of the input. \
It holds if the node writes nothing.
- `each out.items: A` or `each sent.items: A`: A holds of every element of that list, and so of an \
empty one. In A the element is `it`: `each out.items: len(it.name) > 0`, \
`each out.items: it.owner == in0.owner`, `each out.items: it in in0.items`.
- `when out is granted: A`: for a node whose output is one of several variants, A is asked only of \
that variant. A may be any form above.
- `calls(op) <= 1`: at most so many calls of that operation in one run.
- `sent.a depends on in0.a alone`: for a payment's fields only. Two runs given the same `a` send \
the same `a`.

In the first four forms a path starts at the output's own field, `title` and not `out.title`. In \
every form that names two sides it is rooted: `out.title`, `in0.title`. After `when out is V:` the \
fields are V's. Where the output is itself a list, it is `out`: `each out: it in in0`.

**A value that is missing or null equals nothing**, not even another missing value. So \
`sent.note == in0.note` is false whenever the note is missing.

For example, for a node `LendBook : (LoanRequest) -> granted: Loan | refused: Refusal`, with \
`LoanRequest = {{ member: string, titles: List<string>, note?: string }}`, \
`Loan = {{ member: string, titles: List<string>, days: number }}` and one write, \
`ledger.record(member, titles)`:

```contract
when out is granted: out.member == in0.member
when out is granted: each out.titles: it in in0.titles
when out is granted: days > 0
when out is refused: len(reason) > 0
sent.member == in0.member
calls(ledger.record) <= 1
```

# Reply

Think first if you like. End with one fenced block marked `contract`, holding the statements for \
{name}, one to a line, and nothing else.
"""

PYTHON = """\
# The checks

Write each statement as a small Python function of exactly these arguments:

```python
def name_of_the_check(inputs, params, sent, out, calls):
```

- `inputs`: the node's inputs, in order. A record is a dict of its fields, a list is a list.
- `params`: the node's parameters, as a dict; empty if it has none.
- `sent`: one dict of arguments for each write the node made, in order.
- `out`: the output. If it is one of several variants, `{{"variant": "granted", "value": …}}`.
{calls}

Return `True` if the run is right, `False` if it is wrong, and `None` if the check has nothing to \
ask of this run.

An optional field may be missing from its dict, or `None`. What a write sends always has every \
argument, with `None` or an empty list where nothing was given.

Only plain computation is admitted: no `import`, `while`, `try`, `**`, function inside a function, \
or name that starts with an underscore. These may be called: {builtins}; and these methods: \
{methods}.

For example, for a node `LendBook : (LoanRequest) -> granted: Loan | refused: Refusal`, with \
`LoanRequest = {{ member: string, titles: List<string>, note?: string }}`, \
`Loan = {{ member: string, titles: List<string>, days: number }}` and one write, \
`ledger.record(member, titles)`:

```python
def lends_only_what_was_asked_for(inputs, params, sent, out, calls):
    if out["variant"] != "granted":
        return None
    return all(t in inputs[0]["titles"] for t in out["value"]["titles"])
```

# Reply

Think first if you like. End with one fenced block marked `python`, holding the checks for {name} \
and nothing else.
"""


_LAST = """\
The other calls come in the order they were made, and those of a model after them all, wherever \
they were made."""
UNSEEN = f"""\
- `calls`: every call the node made, as \
`{{"operation": "ledger.record", "args": {{…}}}}`. A call of a language \
model is `{{"operation": "model", "args": {{}}}}`: neither its text nor any \
call's answer is shown to a check. {_LAST}"""
SEEN = f"""\
- `calls`: every call the node made, with what it was answered, as \
`{{"operation": "ledger.record", "args": {{…}}, "answer": …}}`. A call of a language \
model is `{{"operation": "model", "args": {{}}, "answer": …}}`: the text it was asked with is \
not shown, and its answer is a text or, where it asked for a tool instead, \
`{{"tool": "…", "query": "…"}}`. {_LAST}"""


def prompt(s: Subject, arm: str, told: Told = PLAIN) -> str:
    """The whole of what the author of one contract is asked."""
    form = LANGUAGE if arm == j.LANGUAGE else PYTHON
    form = form.format(name=describe(s).name, builtins=", ".join(f"`{x}`" for x in free.BUILTINS),
                       methods=", ".join(f"`{x}`" for x in free.METHODS),
                       calls=SEEN if told.answers else UNSEEN)  # fmt: skip
    return f"{brief(s, told)}\n{_ASK.format(most=MOST)}\n{form}"


# ── reading a reply ──────────────────────────────────────────────────


@dataclass
class Read:
    """The statements in one reply: those that stand, and those refused, with why."""

    kept: list[j.Statement] = field(default_factory=list)
    refused: list[tuple[str, str]] = field(default_factory=list)
    malformed: str | None = None  # the reply holds no block to read


def _block(reply: str, mark: str) -> str | None:
    found = re.findall(rf"```{mark}[^\S\n]*\n(.*?)```", reply, re.S)
    return found[-1] if found else None


def read(s: Subject, arm: str, reply: str) -> Read:
    mark = "contract" if arm == j.LANGUAGE else "python"
    text = _block(reply, mark)
    if text is None:
        return Read(malformed=f"no fenced block marked `{mark}`")
    out = Read()
    if arm == j.LANGUAGE:
        parts: list[Any] = [x.strip() for x in text.splitlines()]
        parts = [x for x in dict.fromkeys(parts) if x and not x.startswith("#")]
        found = j.operations(s)
        for line in parts:
            try:
                out.kept.append(j.statement(s.node, line, found))
            except j.Refused as e:
                out.refused.append((line, str(e)))
    else:
        parts = _functions(text)
        if isinstance(parts, str):
            return Read(malformed=parts)
        for source in parts:
            try:
                out.kept.append(free.admit(source))
            except free.Refused as e:
                out.refused.append((source, str(e)))
        names = [c.name for c in out.kept if isinstance(c, free.Check)]
        if len(set(names)) != len(names):
            return Read(malformed="two checks have one name")
    if over := out.kept[MOST:]:
        out.refused += [(j.text_of(x), f"more than {MOST} statements") for x in over]
        out.kept = out.kept[:MOST]
    return out


def _functions(text: str) -> list[str] | str:
    """The top-level pieces of a block of Python, or why it has none."""
    import ast

    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as e:
        return f"the block is not Python: {e}"
    return [ast.get_source_segment(text, part) or "" for part in tree.body]


def repair_prompt(first: str, reply: str, got: Read) -> str:
    """The next prompt: the same, the reply, and what was refused in it."""
    if got.malformed:
        why = f"It could not be read: {got.malformed}."
    else:
        why = "These were refused, and the rest stand:\n\n" + "\n".join(
            f"- `{text.splitlines()[0]}`: {reason}" for text, reason in got.refused
        )
    return (
        f"{first}\n# Your last reply\n\n{reply}\n\n# What was wrong with it\n\n{why}\n\n"
        "Write the whole block again. A refused statement may be corrected or left out."
    )


@dataclass
class Attempt:
    """One contract asked for: every reply, and what stands at the end."""

    replies: list[str]
    final: Read


def write(s: Subject, arm: str, ask: Callable[[str], str], told: Told = PLAIN) -> Attempt:
    """One contract, from first prompt to last repair. `ask` is the model."""
    first = prompt(s, arm, told)
    replies = [ask(first)]
    got = read(s, arm, replies[-1])
    while (got.refused or got.malformed) and len(replies) <= REPAIRS:
        replies.append(ask(repair_prompt(first, replies[-1], got)))
        got = read(s, arm, replies[-1])
    return Attempt(replies, got)
