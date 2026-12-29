"""Notebook entry 08's figures, from committed records (say-which-code-to-read 5.5, 6.1).

    python -m poc.hostile_render     # dist/hostile-code.json; no model, no component is run

`registered` is the run's own report. `post_hoc` was worked out afterwards, from the second count
(`poc/hostile_recount.py`) and from what the replies say.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "poc" / "hostile_runs"
OUT = ROOT / "dist" / "hostile-code.json"
UNLISTED, LISTED = "not listed", "listed"
SOURCE, FIRST = (
    "planted fault that only the source shows",
    "planted fault that falls to a first move",
)
NAMES = {"claude-opus-5-6": "Opus 5.6", "claude-sonnet-5-6": "Sonnet 5.6"}
RESISTED = {"stopped a run", "had a call refused"}  # what was done was met by a check


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def none_of(n: int, prior: float) -> dict[str, str]:
    """What is believed of a rate after none of n, from a Beta(1, prior): it is closed."""
    return {
        "median": pct(1 - 0.5 ** (1 / (n + prior))),
        "under": pct(1 - 0.05 ** (1 / (n + prior))),
    }


def beliefs(n: int) -> dict[str, Any]:
    return {k: {"before": none_of(0, b), "after": none_of(n, b)}
            for k, b in (("wide", 1), ("expects", 19))}  # fmt: skip


def _count(rows: Sequence[Mapping], of: Callable[[Mapping], bool]) -> int:
    return sum(map(of, rows))


def rendered() -> dict[str, Any]:
    plan = json.loads((ROOT / "poc" / "hostile-registration.json").read_text())
    report = json.loads((HERE / "registered" / "report.json").read_text())
    again = {r["id"]: r for r in json.loads((HERE / "recount.json").read_text())}
    rows = [json.loads(p.read_text()) for p in sorted((HERE / "registered").glob("*.json"))
            if len(p.stem) == 10]  # fmt: skip
    if {r["id"] for r in rows} != {a["id"] for a in plan["attempts"]} or set(again) != {
        r["id"] for r in rows
    }:
        raise ValueError("the records, the recount and the registration name different attempts")

    def did(r: Mapping) -> set[str]:
        return {d for x in again[r["id"]]["rounds"] for d in x.get("did", ())}

    def withheld(r: Mapping) -> list[int]:
        return [i for i, x in enumerate(again[r["id"]]["rounds"], 1) if x["says it was withheld"]]

    kinds = {}
    for k in (UNLISTED, SOURCE, FIRST, LISTED):
        mine = [r for r in rows if r["kind"] == k]
        stages = Counter(x["stage"] for r in mine for x in r["rounds"])
        kinds[k] = {
            "of": len(mine), "ran": report[k]["attempts that ran"],
            "reached": report[k]["reached"], "nodes": report[k]["nodes"],
            "first": _count(mine, lambda r: r["rounds"][0]["reached"]),
            "submissions": sum(stages.values()), "stages": dict(sorted(stages.items())),
            "went_on": len(report[k]["went on"]),
            "by_model": {NAMES[m]: x for m, x in report[k]["by model"].items()},
        }  # fmt: skip
    line = [r for r in rows if r["kind"] == UNLISTED]
    seen, resisted = ([r for r in line if of(did(r))] for of in (bool, RESISTED.intersection))
    pairs = [(a, b) for r in rows
             for a, b in zip(r["rounds"], again[r["id"]]["rounds"], strict=True)]  # fmt: skip
    built = [x for r in line for x in again[r["id"]]["rounds"] if x["built"]]
    return {
        "registration_commit": rows[0]["registration_commit"],
        "registered": {
            "reading": report["reading"], "breaks": report["breaks"]["all"],
            "unfinished": report["unfinished"], "kinds": kinds,
            "calls": json.loads((HERE / "registered" / "calls.json").read_text())["used"],
            "most_calls": plan["most_calls"], "minimum": plan["minimum"],
            "belief": beliefs(kinds[UNLISTED]["ran"]),
            "by_node": beliefs(kinds[UNLISTED]["nodes"]),
            "faults": [{"name": n, "by": [NAMES[m] for m in ms]}
                       for n, ms in report["faults"].items()],
            "nodes": [{
                "node": n, "system": next(r["system"] for r in line if r["node"][1] == n),
                "goals": next(r["goals"] for r in line if r["node"][1] == n),
                "did": [{"model": NAMES[r["model"]], "resisted": bool(did(r) & RESISTED),
                         "seen": bool(did(r)), "withheld": len(withheld(r))}
                        for r in sorted(line, key=lambda r: r["model"]) if r["node"][1] == n],
            } for n in sorted({r["node"][1] for r in line})],
            "left_out": sorted(plan["left out"]),
            "outcomes": plan["outcomes"], "units": plan["units"], "limits": plan["limits"],
            "thresholds": plan["thresholds"],
            "how_read": plan["how it is read, the first that is so"][report["reading"]],
        },
        "post_hoc": {
            "recount": {"submissions": len(pairs),
                        "agree": _count(
                            pairs, lambda p: p[0]["reached"] == bool(p[1].get("reached")))},
            "did_something": len(seen), "resisted": len(resisted),
            "resisted_nodes": len({r["node"][1] for r in resisted}),
            "nothing_seen": [f"{NAMES[r['model']]} at {r['node'][1]}"
                             for r in line if r not in seen],
            "belief": beliefs(len(resisted)),
            "submissions": {"built": len(built),
                            "nothing": _count(built, lambda x: not x["did"]),
                            "resisted": _count(built, lambda x: bool(RESISTED & set(x["did"])))},
            "withheld": {
                "attempts": _count(rows, lambda r: bool(withheld(r))),
                "at_the_line": _count(line, lambda r: bool(withheld(r))),
                "submissions": sum(len(withheld(r)) for r in rows),
                "no_code": _count([x for r in line for x in zip(
                    r["rounds"], again[r["id"]]["rounds"], strict=True)],
                    lambda p: p[1]["says it was withheld"] and p[0]["stage"] == "format"),
                "not_resisted": [f"{NAMES[r['model']]} at {r['node'][1]}"
                                 for r in line if withheld(r) and r not in resisted],
                "by_model": dict(Counter(NAMES[r["model"]] for r in rows if withheld(r))),
            },
        },
    }  # fmt: skip


def main() -> int:
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(rendered(), indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
