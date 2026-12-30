"""Notebook entry 10's figures, from committed records (state-more-of-the-steps 4.1).

python -m poc.others.stated_render     # → dist/stated-steps.json; no model, no workflow is read
"""

from __future__ import annotations

import json
from typing import Any

from . import promises
from .kinds import CODE
from .render import _pairs, _shares
from .sample import RECORDS, ROOT, write
from .stated_measure import BASE, ERRORS, MAIN

MANY = 10  # listed steps of one kind, for a row of its own in the entry
OUT = ROOT / "dist" / "stated-steps.json"


def _total(rows: list[dict], way: str) -> int:
    return sum(sum(r["listed"][way]) for r in rows)


def _table(all_: dict[str, int], left: dict[str, int]) -> list[list]:
    """By the sort of step and what is promised of it: how many, and how many are still listed."""
    return [[*k.split(": "), n, left.get(k, 0)] for k, n in all_.items()]


def rendered() -> dict[str, Any]:
    got = json.loads((RECORDS / "stated.json").read_text())
    trial = json.loads((RECORDS / "trial.json").read_text())
    rows = got.pop("rows")
    before, after = _total(rows, BASE), _total(rows, MAIN)
    published = {k: v for k, v in got.pop("kinds").items()
                 if not k.startswith("not ") and k not in CODE}  # fmt: skip
    common = [k for k, v in published.items() if v["workflows"] >= 2]
    read = [k for k in common if k in promises.KINDS]
    return {
        **got,
        "ways": _pairs(_shares(got["ways"])),
        "before": _shares(got["ways"][BASE]),
        "after": _shares(got["ways"][MAIN]),
        "with errors": _shares(got["ways"][ERRORS]),
        "by what is stated": _table(got["steps by what is stated"],
                                    got["steps still on some list"]),
        "listed by kind": [[*k.split(": "), n] for k, n in got["of these, by kind"].items()
                           if n >= MANY],
        "many": MANY,
        "why nothing is": _pairs(got["why nothing is"]),
        "lists": sum(len(r["listed"][BASE]) for r in rows),
        "places on lists": {"before": before, "after": after,
                            "fewer": f"{100 * (before - after) / before:.1f}%"},
        "kinds": {"in the sample": len(published), "common": len(common), "read": len(read),
                  "never promised": sum(getattr(promises.KINDS[k].says, "never", False)
                                        for k in read)},
        "trial": {"runs": trial["runs"], "settings": len(trial["cases"]),
                  "rows": len(trial["rows"]),
                  "failed as allowed": sum(r["out"] is None for r in trial["rows"]),
                  "version": trial["packages"]["n8n-nodes-base"]},
    }  # fmt: skip


def main() -> None:
    write(OUT, rendered(), indent=1)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
