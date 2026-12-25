"""Every figure the second coverage run registers, from its records (second-coverage-run 5.1).

Written before the registration, and run on the pilots, so that no figure is defined after
its data are seen. `build` takes each set's count and classes, as `widened_run` gives them,
and calls no model and no component.

- **R1** is `belief.contrast`, under each version. Whether an answer is the prior's is said
  claim by claim: the two posteriors lie more than `belief.AGREE` apart on it, or a family
  has no defect. Beside it, `with_banking`: the same model over TS's functions and B's
  together, B classified by this run under the same version. It is post hoc on B's side,
  whose results were seen.
  `without_readers` leaves out what a reader asked a service.
- **R2, R3** are shares of defects and means over functions, under each version, and V1's
  less V0's. **A form** (`sent`, `element`, `guarded`) is given two ways: `breaks`, the
  defects some atom of it covers, whatever else does; and `gained`, those of them that V0
  does not cover. Forms overlap, so neither column adds up to the whole. R3 is the same under
  both versions by construction: a loud case has no output, and no atom that V1 adds is
  asked without one.
- **R4** is `widened_run`'s hold-out. **R5** counts `stated-missed`, per set, beside how many
  nodes state a contract at all: with none it can only be 0.
- **R6** is R2, R3 and R5 of each seen set, never added to TS.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Any

from . import belief
from . import observe as o
from . import vocabulary as v
from . import widened_run as w

SIDES = {"R2": "silent", "R3": "loud"}
FAMILIES = (v.STRUCTURED, v.FREE, v.DERIVED, v.ANSWERED, v.RETURNED, v.CONTROL)
READERS = ("lib_ts_read", "lib_ws_read", "lib_read")
WANTED = 8  # functions with a silent defect, in each family of the contrast


def _share(counts: belief.Counts) -> dict:
    n, k = (sum(c[i] for c in counts) for i in (0, 1))
    return {
        "covered": k,
        "of": n,
        "share": round(k / n, 3) if n else None,
        "functions": len(counts),
        "mean_over_functions": round(sum(y / m for m, y in counts) / len(counts), 3)
        if counts
        else None,
    }


def _across(rows: Mapping[str, Sequence[dict]], side: str, family: str | None = None) -> dict:
    """One coverage under each version, and what V1 adds to it."""
    by = {x: _share(belief.by_function(rows[x], side, family)) for x in v.VERSIONS}
    a, b = by[v.V0], by[v.V1]
    if a["of"] != b["of"]:
        raise o.HarnessFault(f"{side} {family}: the versions class different defects")
    less = {
        k: None if a[k] is None else round(b[k] - a[k], 3)
        for k in ("covered", "share", "mean_over_functions")
    }
    return {**by, "V1 less V0": less}


def _forms(rows: Mapping[str, Sequence[dict]], side: str) -> dict:
    mine = {x: {r["id"]: r for r in rows[x] if r["class"] in v.PRECEDENCE and r["side"] == side}
            for x in v.VERSIONS}  # fmt: skip
    out = {}
    for form in v.WIDER:
        broken = [i for i, r in mine[v.V1].items() if form in r["kinds"]]
        gained = [i for i in broken if mine[v.V0][i]["class"] == v.NOT]
        out[form] = {"breaks": len(broken), "gained": len(gained)}
    return out


def coverages(rows: Mapping[str, Sequence[dict]], side: str) -> dict:
    return {
        "all": _across(rows, side),
        "by_family": {f: _across(rows, side, f) for f in FAMILIES},
        "by_form": _forms(rows, side),
    }


def contrast(rows: Sequence[dict], also: Sequence[dict] = ()) -> dict:
    """The registered contrast. `also` adds another set's functions as further groups."""
    counts = [
        [*belief.by_function(rows, "silent", f), *belief.by_function(also, "silent", f)]
        for f in (v.STRUCTURED, v.FREE)
    ]
    made = belief.contrast(counts[0], counts[1])
    del made["the_priors_agree"]  # over all three claims at once; said of each below
    empty = made["seen"] is None
    return {**made, "the_answer_is_the_prior_s": {
        k: empty or gap > belief.AGREE for k, gap in made["gap"].items()}}  # fmt: skip


def _size(count: Mapping[str, Any]) -> dict:
    n = {f: count["families"].get(f, {"functions": 0})["functions"]
         for f in (v.STRUCTURED, v.FREE)}  # fmt: skip
    return {"functions": n, "wanted": WANTED, "fewer_than_wanted": min(n.values()) < WANTED}


def _rows(classed: Mapping[str, Any], tool: bool) -> dict[str, list[dict]]:
    return {x: [r for r in classed["versions"][x]["mutants"] if not tool or w._by_tool(r)]
            for x in v.VERSIONS}  # fmt: skip


def _gate(classed: Mapping[str, Any], rows: Sequence[dict]) -> dict:
    """R5, beside how many nodes state an `ensures`: with none there is nothing to miss."""
    nodes = classed["versions"][v.V1]["nodes"].values()
    return {
        "stated_missed": sum(r["class"] == v.MISSED for r in rows),
        "nodes_stating_a_contract": sum(n["states"] > 0 for n in nodes),
        "nodes": len(nodes),
    }


def _without_readers(rows: Sequence[dict]) -> list[dict]:
    """The same defects as the writers and extractors alone show them. A reader's question to
    a service is an argument it sent, and `sent` speaks of writes only."""
    out = []
    for r in rows:
        left = {c: x for c, x in r.get("callers", {}).items() if c not in READERS}
        if r["class"] in v.PRECEDENCE and left:
            out.append({**r, **v.attribute(left)})
    return out


def build(name: str, count: Mapping, classed: Mapping, seen: Mapping[str, Mapping]) -> dict:
    """`name`'s figures, for both operators and for the tool's mutants alone, and those of the
    sets seen before."""
    banking = {x: seen["B"]["versions"][x]["mutants"] if "B" in seen else [] for x in v.VERSIONS}
    out: dict[str, Any] = {"set": name}
    for scope, tool in (("both operators", False), ("the tool's alone", True)):
        rows = _rows(classed, tool)
        out[scope] = {
            "size": _size(count["tool_alone"] if tool else count),
            "R1": {x: {**contrast(rows[x]),
                       "without_readers": contrast(_without_readers(rows[x])),
                       **({"with_banking": contrast(rows[x], banking[x])} if banking[x] else {})}
                   for x in v.VERSIONS},
            **{k: coverages(rows, side) for k, side in SIDES.items()},
            "R4": {x: classed["holdout_tool_alone" if tool else "holdout"][x]
                   for x in v.VERSIONS},
            "R5": _gate(classed, rows[v.V1]),
        }  # fmt: skip
    out["R6"] = {
        n: {
            **{side: coverages(_rows(made, False), side) for side in SIDES.values()},
            "R5": _gate(made, _rows(made, False)[v.V1]),
        }
        for n, made in seen.items()
    }
    out["what_a_run_of_this_size_teaches"] = json.loads(
        (o.RECORDS_DIR / "belief-worth.json").read_text()
    )
    return out
