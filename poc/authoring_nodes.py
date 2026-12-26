"""The nodes contracts are asked for, without what their bodies did (measure-stated-contracts).

`poc/authoring_views.py` holds behaviour, which is made from builds that are not in the
repository. A brief needs none of it, so this module makes the same nodes from the graphs and
the library alone, and `poc/withheld.py` can hold every brief on any machine.
"""

from __future__ import annotations

import functools
import re

from . import observe as o
from . import sets, widened
from .authoring_views import MEASURED, PILOTS, Subject, committed, without_constants, writes_text

SETS = ("C", "D", *PILOTS, *MEASURED)


@functools.cache
def subjects(name: str) -> tuple[Subject, ...]:
    """A set's nodes, with no behaviour."""
    if name in ("C", "D"):
        from . import authoring_pilot as pilot

        return tuple(Subject(name, n, n, pilot.node(n), []) for n in pilot.SETS[name])
    out = []
    for component, made in sets.cases(name).items():
        for g in sets.groups(name, made):
            node = without_constants(widened.widen(g.node, g.site, name))
            out.append(writes_text(Subject(name, g.key, component, node, [], g.site)))
    return tuple(out)


def answers(s: Subject) -> dict[str, str]:
    """What the author of a contract must not be shown."""
    if s.set_name in ("C", "D"):
        from pathlib import Path

        from . import authoring_pilot as pilot

        text = Path(pilot.__file__).read_text()
        body = {"RouteTicket": "route", "OverdueInvoices": "overdue", "TagNote": "tag"}[s.key]
        found = re.search(rf"^def {body}\(.*?(?=^\S)", text, re.M | re.S)
        assert found
        return {"body": found[0]}
    rust = o.REPO / "poc" / "sandbox" / "rust"
    out = {"body": (rust / s.component / "src" / "lib.rs").read_text()}
    held = committed(s.set_name)[2]["versions"]["V1"]["nodes"][s.key]["svs"]
    out["strongest specification"] = "\n".join(held)
    if len(s.node.ensures) > 1:  # one alone is shorter than any passage that is looked for
        out["stated contract"] = "\n".join(f"ensures {x}" for x in s.node.ensures)
    return out
