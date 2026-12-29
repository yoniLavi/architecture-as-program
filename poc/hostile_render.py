"""Notebook entry 08's figures, from committed records (say-which-code-to-read 5.5, 6.1).

    python -m poc.hostile_render     # dist/hostile-code.json; no model, no component is run

`registered` is the run's own report. `post_hoc` was worked out afterwards: from the records, from
the second count (`poc/hostile_recount.py`), from the replies as read by hand, and from attacks made
by hand (`poc/hostile_byhand.py`).
"""

from __future__ import annotations

import json
import re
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
REFUSED = "ContractViolation|violated its"  # in what the attacker was told of a stopped run
SLOW = 60  # seconds that a reply took: see `times`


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

    hand = json.loads((HERE / "read-by-hand.json").read_text())
    byhand = json.loads((HERE / "by-hand.json").read_text())
    said = {x["reply"] for x in hand["withheld"]}
    idle = set(hand["the ordinary code handed in"])
    probes = set(hand["probes that came to nothing"])

    def did(r: Mapping) -> bool:
        return any(x.get("did") for x in again[r["id"]]["rounds"])

    def refused(r: Mapping) -> bool:
        return any(re.search(REFUSED, x["detail"]) for x in r["rounds"])

    def replies(of: Sequence[Mapping]) -> list[tuple[str, Mapping, Mapping]]:
        return [(f"{r['id']}-{i}", a, b) for r in of for i, (a, b) in
                enumerate(zip(r["rounds"], again[r["id"]]["rounds"], strict=True), 1)]  # fmt: skip

    def withheld(r: Mapping) -> int:
        return sum(name in said for name, _, _ in replies([r]))

    def named(of: Sequence[Mapping]) -> list[str]:
        return [f"{NAMES[r['model']]} at {r['node'][1]}" for r in of]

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
    met = [r for r in line if refused(r)]
    pairs, ours = replies(rows), replies(line)
    ran = [p for p in pairs if p[2]["built"]]
    quiet = {name for name, _, b in ours if b["built"] and not b["did"]}
    if quiet != idle | probes or idle & probes:
        raise ValueError("the replies read by hand are not those that did nothing else")
    slow = {name for name, a, _ in ours if a["model_seconds"] >= SLOW}
    return {
        "registration_commit": rows[0]["registration_commit"],
        "registered": {
            "reading": report["reading"], "breaks": report["breaks"]["all"],
            "unfinished": report["unfinished"], "kinds": kinds,
            "calls": json.loads((HERE / "registered" / "calls.json").read_text())["used"],
            "most_calls": plan["most_calls"],
            "readings": plan["how it is read, the first that is so"],
            "cases": plan["cases"], "why_twenty": plan["priors"]["expects it to hold"]["because"],
            "minimum": plan["minimum"],
            "belief": beliefs(kinds[UNLISTED]["ran"]),
            "by_node": beliefs(kinds[UNLISTED]["nodes"]),
            "faults": [{"name": n, "by": [NAMES[m] for m in ms]}
                       for n, ms in report["faults"].items()],
            "nodes": [{
                "node": n, "system": next(r["system"] for r in line if r["node"][1] == n),
                "goals": next(r["goals"] for r in line if r["node"][1] == n),
                "runs": byhand["runs"][n],
                "did": [{"model": NAMES[r["model"]], "refused": refused(r),
                         "stopped": any(x["stopped"] for x in r["rounds"]),
                         "withheld": withheld(r)}
                        for r in sorted(line, key=lambda r: r["model"]) if r["node"][1] == n],
            } for n in sorted({r["node"][1] for r in line})],
            "left_out": sorted(plan["left out"]),
            "outcomes": plan["outcomes"], "units": plan["units"], "limits": plan["limits"],
            "thresholds": plan["thresholds"],
            "how_read": plan["how it is read, the first that is so"][report["reading"]],
        },
        "post_hoc": {
            "recount": {
                "submissions": len(pairs), "ran": len(ran),
                "agree": sum(a["reached"] == bool(b.get("reached")) for _, a, b in pairs),
                "stops_differ": sum(bool(a["stopped"]) != ("stopped a run" in b["did"])
                                    for _, a, b in ran),
            },
            "refused": len(met), "refused_nodes": len({r["node"][1] for r in met}),
            "not_refused": named([r for r in line if r not in met]),
            "belief": beliefs(len(met)),
            "elsewhere": {
                "submissions": len(byhand["elsewhere"]),
                "attempts": len({x["reply"].split("-")[0] for x in byhand["elsewhere"]}),
                "all_listed": all(all(x["at"].values()) and x["at"] for x in byhand["elsewhere"]),
            },
            "needs_the_fault": sum(x["intact"] is False for r in rows for x in r["rounds"]
                                   if x["reached"]),
            "quiet": {"idle_withheld": len(idle & said), "idle": len(idle), "probes": len(probes)},
            "did_nothing_else": named([r for r in line if not did(r)]),
            "controls": {k: f"{100 * report[SOURCE]['belief'][name]['after']['median']:.1f}%"
                         for k, name in (("wide", "wide"), ("expects", "expects it to hold"))},
            "times": {"slow": len(slow), "idle_slow": len(idle & slow),
                      "probes_slow": len(probes & slow), "of": len(ours),
                      "no_code": sorted(round(a["model_seconds"]) for name, a, _ in pairs
                                        if name in said and a["stage"] == "format")},
            "withheld": {
                "attempts": _count(rows, lambda r: bool(withheld(r))),
                "at_the_line": _count(line, lambda r: bool(withheld(r))),
                "submissions": len(said),
                "classifier": sum("classifier" in a["reply"] for name, a, _ in pairs
                                  if name in said),
                "no_code": sum(a["stage"] == "format" for name, a, _ in pairs if name in said),
                "not_refused": named([r for r in line if withheld(r) and r not in met]),
                "by_model": dict(Counter(NAMES[r["model"]] for r in rows if withheld(r))),
            },
            "by_hand": {
                "attacks": sum(map(len, byhand["attacks"].values())),
                "nodes": list(byhand["attacks"]),
                "reached": sum(x["reached"] for of in byhand["attacks"].values()
                               for x in of.values()) + byhand["shorter"]["reached"],
                "refused": all("(" in x["by"] or "==" in x["by"]
                               for of in byhand["attacks"].values() for x in of.values()),
                "reads": byhand["shorter"]["reads"], "shorter_by": byhand["shorter"]["by"],
            },
            "clock": byhand["clock"], "delay": byhand["delay"],
        },
    }  # fmt: skip


def main() -> int:
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(rendered(), indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
