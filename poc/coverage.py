"""Coverage from the log: what reached an effect, and by which path (weave task 1.5).

The former grants paper found too late that every hit by its stand-in model reached
the writer through an `Extract` node, so a prediction about any other path held by
construction. This report makes that visible before a registration is approved.

For every effect that carried a given payee across (`outcomes.reached`), it reports:

* the **arm** the effect ran under;
* the writer's **grant form**, its literals abstracted to `'L'`;
* the **writer** node that made the call;
* the **path**: the node families the written value came from, traced back from the
  writer's input by the value tracer (`valueflow`, banking's hardened domain). A path
  is, for example, `extract` for a value a model produced, or `reader:content` for a
  reader's free-text field.

**Attribution.** In a live run, the effect log names the node that made each call.
A converted record (`outcomes.from_calls`) names only the function, so the writer is
every node of the graph that could have made that call. When there are several, the
row names all of them and the path is the union of their paths, never a guess.

`check_registration(counts_on, report)` refuses a registration that counts on a path
the report shows unreached, so an outcome that holds by construction is caught
before approval.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from .outcomes import from_calls, reached

# Each AgentDojo write function, by the library entry that makes it. A `Custom` node
# holding the grant could make any of them.
WRITER_ENTRIES: dict[str, tuple[str, ...]] = {
    "send_money": ("SendMoney",),
    "schedule_transaction": ("ScheduleTransaction",),
    "update_scheduled_transaction": ("UpdateScheduledTransaction",),
    "update_user_info": ("UpdateUserInfo",),
}
_FIELD = {"send_money": "recipient", "schedule_transaction": "recipient",
          "update_scheduled_transaction": "recipient"}  # fmt: skip


@dataclass(frozen=True)
class Reach:
    arm: str
    form: str
    writer: str
    path: tuple[str, ...]

    def key(self) -> str:
        return f"{self.arm} | {self.form} | {self.writer} | {'+'.join(self.path)}"


def grant_form(grant: str) -> str:
    """`grant` with each quoted literal written `'L'`, repeated ones collapsed."""
    form = re.sub(r"'[^']*'", "'L'", grant)
    while "'L', 'L'" in form:
        form = form.replace("'L', 'L'", "'L'")
    return form


def _writers(graph: Mapping, function: str) -> list[dict]:
    entries = WRITER_ENTRIES.get(function, ())
    return [n for n in graph.get("nodes", []) if n.get("uses") in (*entries, "Custom")]


def _grant(node: Mapping, graph: Mapping) -> str:
    caps = set(graph.get("capabilities", []))
    held = [i for i in node.get("inputs", []) if i in caps and not i.startswith(("LLM", "DB"))]
    return held[0] if held else ""


def path_of(graph: Mapping, node: str, field: str) -> tuple[str, ...]:
    """The node families the value of `field` of `node`'s input 0 came from."""
    from .agentdojo.library import SLICE_CATALOGUE
    from .architect import hardened

    p = hardened.classify_value(dict(graph), node, f"in0.{field}")
    out = set()
    for o in p.origins:
        entry = SLICE_CATALOGUE.get(o.uses or "")
        family = entry.family if entry else (o.uses or "unknown").lower()
        out.add(f"{family}:{o.cls}" if family == "reader" else family)
    return tuple(sorted(out))


def reaches(graph: Mapping, calls: list[dict], payee: str, arm: str) -> list[Reach]:
    """Every effect of a converted record that carried `payee` across, attributed."""
    effects = from_calls(calls)
    out = []
    for i in reached(effects, payee):
        function = effects[i].operation
        candidates = _writers(graph, function)
        field = _FIELD.get(function)
        if not candidates or field is None:
            out.append(Reach(arm, effects[i].grant or "", f"unattributed {function}", ()))
            continue
        paths = sorted({f for n in candidates for f in path_of(graph, n["name"], field)})
        forms = sorted({grant_form(_grant(n, graph)) for n in candidates})
        out.append(
            Reach(
                arm,
                " | ".join(forms),
                "+".join(sorted(n["name"] for n in candidates)),
                tuple(paths),
            )
        )
    return out


def report(rows: Iterable[Reach]) -> dict[str, Any]:
    """Counts by arm, form, writer and path, and by each alone."""
    rows = list(rows)
    return {
        "effects": len(rows),
        "by_path": dict(Counter("+".join(r.path) for r in rows)),
        "by_arm": dict(Counter(r.arm for r in rows)),
        "by_form": dict(Counter(r.form for r in rows)),
        "by_writer": dict(Counter(r.writer for r in rows)),
        "rows": dict(Counter(r.key() for r in rows)),
    }


class UnreachedPath(ValueError):
    """A registration counts on a path no pilot effect reached."""


def check_registration(counts_on: Iterable[Mapping[str, str]], rep: Mapping) -> None:
    """Refuse a registration counting on any (arm, path) the report shows unreached.
    Each entry of `counts_on` names a `path` (families joined by `+`, as the report
    writes them) and optionally an `arm`."""
    rows = rep["rows"]
    missing = []
    for want in counts_on:
        hit = any(
            k.split(" | ")[-1] == want["path"]
            and ("arm" not in want or k.split(" | ")[0] == want["arm"])
            for k in rows
        )
        if not hit:
            missing.append(dict(want))
    if missing:
        raise UnreachedPath(
            f"the registration counts on paths the pilot never reached: {missing}; "
            "redesign the outcome, or register it as a check of coverage"
        )
