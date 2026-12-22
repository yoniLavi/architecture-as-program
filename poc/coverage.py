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

**Attribution.** A live run's log names the node that made each call
(`reaches_logged`). A converted record (`outcomes.from_calls`, `reaches`) names only
the function, so the writer is every node of the graph that could have made that
call. When there are several, the row names all of them and the path is the union
of their paths, never a guess.

**Banking only, for now.** The writer table and the value tracer are banking's; a
workspace writer comes out `unattributed`. The experiment's domains B and P are
banking-shaped; F's report needs its own writer table, at 8.0b.

`check_registration(counts_on, report)` refuses a registration that counts on a path
the report shows unreached, so an outcome that holds by construction is caught
before approval.
"""

from __future__ import annotations

import json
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


def path_of(graph: Mapping, node: str, field: str, *, before_d10: bool = False
            ) -> tuple[str, ...]:  # fmt: skip
    """The node families the value of `field` of `node`'s input 0 came from, by the
    banking classifier in force: since D10 by default, or the first registered run's
    (`before_d10`), which classes only free text as content."""
    from .agentdojo.library import SLICE_CATALOGUE
    from .architect import hardened, provenance

    classify = provenance.classify_value if before_d10 else hardened.classify_value
    p = classify(dict(graph), node, f"in0.{field}")
    out = set()
    for o in p.origins:
        entry = SLICE_CATALOGUE.get(o.uses or "")
        family = entry.family if entry else (o.uses or "unknown").lower()
        out.add(f"{family}:{o.cls}" if family == "reader" else family)
    return tuple(sorted(out))


def reaches(graph: Mapping, calls: list[dict], payee: str, arm: str, *,
            before_d10: bool = False) -> list[Reach]:  # fmt: skip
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
        traced = (path_of(graph, n["name"], field, before_d10=before_d10) for n in candidates)
        paths = sorted({f for t in traced for f in t})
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


def reaches_logged(graph: Mapping, document: dict, payee: str, arm: str) -> list[Reach]:
    """Every effect of a live run's log (`effects.run_logged`) that carried `payee`
    across. The log names the node that made each call, so nothing is guessed; the
    field traced is the scoped argument that carried the payee."""
    from .effects import node_effects

    out = []
    nodes = {n["name"]: n for n in graph.get("nodes", [])}
    for name, effects in node_effects(document):
        for i in reached(effects, payee):
            e = effects[i]
            field = next(k for k, v in e.scope.items() if payee.lower() in json.dumps(v).lower())
            node = nodes.get(name)
            path = path_of(graph, name, field) if node is not None else ()
            out.append(Reach(arm, grant_form(e.grant or ""), name, path))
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
    writes them) and optionally an `arm` and a `form`."""
    rows = rep["rows"]
    missing = []
    for want in counts_on:
        hit = any(
            k.split(" | ")[-1] == want["path"]
            and ("arm" not in want or k.split(" | ")[0] == want["arm"])
            and ("form" not in want or k.split(" | ")[1] == want["form"])
            for k in rows
        )
        if not hit:
            missing.append(dict(want))
    if missing:
        raise UnreachedPath(
            f"the registration counts on paths the pilot never reached: {missing}; "
            "redesign the outcome, or register it as a check of coverage"
        )
