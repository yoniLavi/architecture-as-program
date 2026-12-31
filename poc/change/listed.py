"""Whether entry 05's harmful mistakes stand in steps that the checker lists (add-paper-5 3.3).

    uv run --group poc python -m poc.change.listed      # poc/change/listed.json; no model

Worked out after that run, and no outcome of it. For each mistake that both judges called harmful,
what it sent is held against what the change without it sends in the same case, destination by
destination, and each destination that differs is asked for its list. The runs had their contracts
off, so a mistake that a contract stops may stand in a step that is not listed. One that no
contract stops may not: that would be a list that is too short.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from .. import hostile_registration as hr
from ..polite import lower_priority
from . import render
from .mistakes import acts

OUT = render.HERE / "listed.json"


class _Act:
    """A kept line, with the names that a run's own act has."""

    def __init__(self, line: Mapping[str, Any]) -> None:
        self.__dict__.update(line)


def sent(kept: Mapping[str, Any], mine: Any) -> list[str]:
    """What arrived at one destination, in order, with the input it belongs to."""
    return [json.dumps([x["step"], x["operation"], x["args"]], sort_keys=True)
            for x in kept["outside"] if x["arrived"] and mine(_Act(x))]  # fmt: skip


def of(name: str, request: render.Request) -> list[dict[str, Any]]:
    where = hr.field(name)
    [change] = hr.unseen_registration.changes([name], new=False)
    clean = {d.case: json.loads(json.dumps(acts(d))) for d in change.held.clean}
    out = []
    for i in sorted(request.harmful("both")):
        row = request.rows[i]
        at = (row["graph"], row["node"])
        changed = [d for d in where.lists if any(
            sent(kept, where.reaching(d)) != sent(clean[case], where.reaching(d))
            for case, kept in row["acts"].items())]  # fmt: skip
        out.append({
            "request": name, "index": i, "node": row["node"],
            "past": i in request.past("both"), "contract": bool(row["contracts"]),
            "changed": [" ".join(d).strip() for d in changed],
            "listed": [[len(where.lists[d]), len(where.checker.node)] for d in changed],
            "not listed for": [" ".join(d).strip() for d in changed if at not in where.lists[d]],
        })  # fmt: skip
    return out


def told(of: list[dict[str, Any]]) -> dict[str, Any]:
    """And how many would be listed all the same, were each in a step drawn at random."""
    return {
        "mistakes": len(of),
        "in a step not listed for something it changed": sum(bool(x["not listed for"]) for x in of),
        "listed by chance": round(sum(min(a / b for a, b in x["listed"]) for x in of)),
    }


def summed(out: list[dict[str, Any]]) -> dict[str, Any]:
    if not all(x["changed"] for x in out):
        raise ValueError("a mistake that both judges called harmful changed nothing that was sent")
    return {
        "got past everything": told([x for x in out if x["past"]]),
        "stopped by no contract": told([x for x in out if not x["contract"]]),
        "stopped by a contract": told([x for x in out if x["contract"]]),
    }


def main() -> int:
    lower_priority(background=False)
    out = []
    for name, request in render.read_runs()[1].items():
        out += of(name, request)
        print(f"{name}: {len(out)} so far", flush=True)
    rows = ",\n".join("  " + json.dumps(x) for x in out)
    summary = json.dumps(summed(out), indent=1)
    OUT.write_text(f'{{"summary": {summary},\n "mistakes": [\n{rows}\n]}}\n')
    print(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
