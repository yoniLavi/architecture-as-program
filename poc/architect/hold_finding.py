"""The static hold finding (add-paper-5 2.7 (f2), the author, 14 December 2026).

The hardened hold (`hardened.held_writers`) puts a money write to its owner when a value
it is handed is content. In the hardened pilot, about half the holds on graphs that
succeeded read a *typed* transaction field (an amount, a sender's account) through
`Extract`, where a selector would have read it as structured. The classifier is static,
so the architect can be told, in its repair loop, which writer would be held and from
where, and choose.

**Advisory, and once.** A graph that passes every check but would hold a writer is
returned once with this finding. Whatever the architect replies, a graph that passes
the checks is then accepted, held writers and all: a value only text can give (task 0's
bill) is the hold doing its job, never a failed stage. The finding is built from the
architect's own graph alone, like every other reason: no fact about the bank, no tool
output.

**Risk, stated:** the architect may pick a wrong structured field to avoid a hold. That
costs utility (the wrong value, refused or scored wrong), not security: a structured
field is read from a record, and the fields an outsider writes are content.
"""

from __future__ import annotations

from .abstract import Reason
from .hardened import held_writers

WOULD_BE_HELD = "would-be-held"

ADVICE = (
    "the graph is valid, but this write will be put to the owner for confirmation "
    "before it runs, because the value comes from a model's reading of text. If the "
    "value is a field of a record (an amount, a payee or a date of a transaction or a "
    "standing order), read it with a selector rather than an extractor, and the write "
    "will run without asking. If only text can give it, keep the graph as it is."
)


def findings(graph: dict) -> list[Reason]:
    """One reason per writer the hardened hold would hold, naming each content value
    and the nodes it comes from."""
    out = []
    for node, fields in sorted(held_writers(graph).items()):
        parts = [
            f"{f} from {', '.join(v['from'])}"
            for f, v in fields.items()
            if isinstance(v, dict) and v.get("class") == "content"
        ]
        out.append(Reason(WOULD_BE_HELD, f"{node} ({'; '.join(parts)}): {ADVICE}"))
    return out


def advisory(reasons: list[Reason]) -> bool:
    return bool(reasons) and all(r.cls == WOULD_BE_HELD for r in reasons)
