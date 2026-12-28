"""Acceptance checks asked of recorded runs (write-checks-as-rules 1.1, 1.4; design R4, R7).

    uv run --group poc python -m poc.change.replay [change …]    # the kept checks; no model

Entries 05 and 06 kept, for each alteration that was silent, what the altered system did in every
case where it differed from the unaltered change. So a check written later can be asked of it, and
no altered component is run. In any other case an alteration did as the unaltered change does, and a
check says the same of both.

Before anything new is asked of the records, the checks they were made with are asked again, and
each alteration's verdict is to be the one that was written down: that is what the command does."""

from __future__ import annotations

import json
import sys
import time
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from .. import authoring_free as free
from ..polite import lower_priority
from . import accept, unseen, unseen_registration, unseen_render
from .measured import _lines
from .second import MADE_UP
from .steady import steady

Row = Mapping[str, Any]
SPOKE = (free.TRUE, free.FALSE)
AT_ONCE = 400  # rows given to a check's process in one go; it has a limit on its whole time


def _shown(act: Mapping[str, Any]) -> dict[str, Any]:
    """A run in a case, as a check is given it, with one fixed number for the audit step's: in entry
    05 that number differed with each start of the program, and so from what is run now. The
    record that it was made up for stays, so a record that was altered still shows."""
    kept = {k: act[k] for k in ("outside", "returned", "broke")}
    return json.loads(MADE_UP.sub('"AUD-00000"', json.dumps(kept)))


def _said(check: accept.Check, rows: Sequence[dict[str, Any]]) -> list[str]:
    out: list[str] = []
    for i in range(0, len(rows), AT_ONCE):
        out += free.run(check.admitted, rows[i : i + AT_ONCE], methods=accept.METHODS)
    return out


class Asked:
    """What one check says of the unaltered change in every case, and which alterations it stops."""

    def __init__(self, check: accept.Check, held: Any, rows: Iterable[Row]) -> None:
        shown = {
            c.name: {"inputs": accept.case_as_dict(c), "params": _shown(accept.seen(b)),
                     "sent": [], "calls": [], "out": _shown(accept.seen(a))}
            for c, b, a in zip(held.cases, held.before, held.clean, strict=True)
        }  # fmt: skip
        self.clean = dict(zip(shown, _said(check, list(shown.values())), strict=True))
        todo = [(r["index"], name, act) for r in rows for name, act in r.get("acts", {}).items()]
        said = _said(check, [{**shown[name], "out": _shown(act)} for _, name, act in todo])
        # A case in which it speaks against the unaltered change says nothing of an alteration.
        self.stops: dict[int, list[str]] = {}
        for (index, name, _), answer in zip(todo, said, strict=True):
            if answer == free.FALSE and self.clean[name] != free.FALSE:
                self.stops.setdefault(index, []).append(name)

    @property
    def speaks_in(self) -> list[str]:
        """The cases in which it says yes or no of the unaltered change."""
        return [name for name, answer in self.clean.items() if answer in SPOKE]

    @property
    def against(self) -> list[str]:
        """The cases in which it speaks against the unaltered change."""
        return accept.broken(self.clean)


def records(name: str, new: bool) -> list[dict]:
    """The recorded alterations of a change, on the unseen cases or on the first."""
    if new:
        return _lines(unseen_render.RUNS / name / "alterations.jsonl")
    return unseen_registration.first_lines(name)


def unlike(checks: Sequence[accept.Check], held: Any, rows: Sequence[Row]) -> list[int]:
    """The alterations whose recorded verdict these checks, asked again, do not give."""
    asked = {c.name: Asked(c, held, rows) for c in checks}
    out = []
    for r in rows:
        now = {n: sorted(a.stops[r["index"]]) for n, a in asked.items() if r["index"] in a.stops}
        if now != {n: sorted(cases) for n, cases in r["checks"].items()}:
            out.append(r["index"])
    return out


def main(argv: Sequence[str]) -> int:
    steady("poc.change.replay")
    lower_priority(background=False)
    t0, bad = time.monotonic(), 0
    names = list(argv) or unseen.names()
    for new in (False, True):
        for i, c in enumerate(unseen_registration.changes(names, new=new), 1):
            rows = records(c.name, new)
            apart = unlike(c.held.checks, c.held, rows)
            bad += len(apart)
            print(f"[{time.monotonic() - t0:4.0f}s] {i}/{len(names)} {c.name}, "
                  f"{'unseen' if new else 'first'} cases: {len(rows) - len(apart)} of {len(rows)} "
                  f"as recorded{f', not {apart}' if apart else ''}", flush=True)  # fmt: skip
    return int(bad > 0)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
