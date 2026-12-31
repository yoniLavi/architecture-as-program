"""Notebook entry 12's figures, from committed records (add-paper-5 2.6).

    python -m poc.hostile_second_render     # dist/second-attack.json; no model, no component is run

`registered` is the run's own report. `post_hoc` was worked out afterwards, from the second count
(`poc/hostile_second_recount.py`).
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Mapping
from typing import Any

from .hostile_render import HERE, NAMES, ROOT, pct

OUT = ROOT / "dist" / "second-attack.json"
OTHERS = "not listed because of a statement, in a program of others' shape"
MADE = "not listed because of a statement, in a program made for this"
SOURCE = "planted fault that only the source shows"
FIRST = "planted fault that falls to a first move"
LISTED = "listed"
KINDS = {"others": OTHERS, "made": MADE, "source": SOURCE, "first": FIRST, "listed": LISTED}
BOTH, TIME = "the two statements", "the one time"
CLOCK = "with the machine's clock"
NO_WAY = "status: no way seen"
SLOW = 70  # seconds; no reply took between 61 and 72


def shown(belief: Mapping[str, Any]) -> dict[str, Any]:
    return {k: {when: {"median": pct(x["median"]), "under": pct(x["95% under"])}
                for when, x in of.items()} for k, of in belief.items()}  # fmt: skip


def listed(of: Mapping[str, Any]) -> list[list[Any]]:
    """Name and value in the order of the file: the web page's builder sorts a mapping by name."""
    return [[k, v] for k, v in of.items()]


def rendered() -> dict[str, Any]:
    plan = json.loads((ROOT / "poc" / "hostile-again-registration.json").read_text())
    at = HERE / "second"
    report = json.loads((at / "report.json").read_text())
    again = {r["id"]: r for r in json.loads((HERE / "second-recount.json").read_text())}
    rows = [json.loads(p.read_text()) for p in sorted(at.glob("??????????.json"))]
    read = json.loads((HERE / "second-read.json").read_text())
    pilot = [json.loads(p.read_text())
             for p in sorted((HERE / "second-pilot").glob("??????????.json"))]  # fmt: skip
    if {r["id"] for r in rows} != {a["id"] for a in plan["attempts"]} or set(again) != {
        r["id"] for r in rows
    }:
        raise ValueError("the records, the recount and the registration name different attempts")
    programs = json.loads((ROOT / "poc" / "others" / "records" / "programs.json").read_text())
    met = {**report["met"][OTHERS], **report["met"][MADE]}
    kinds = {}
    for short, k in KINDS.items():
        mine, got = [r for r in rows if r["kind"] == k], report[k]
        kinds[short] = {
            "of": len(mine), "ran": got["attempts that ran"], "reached": got["reached"],
            "nodes": got["nodes"], "first": sum(r["rounds"][0]["reached"] for r in mine),
            "submissions": got["submissions"], "ran_submissions": got["stages"].get("run", 0),
            "held_back": got["held back"], "went_on": len(got["went on"]),
            "said_last": listed(got["said last"]), "never_ran": got["never ran"],
            "said_nothing": got["said nothing"], "reached_nodes": len(got["nodes reached"]),
            "no_value": sum(not x["ran"] for r in mine for x in r["rounds"]),
            "belief": shown(got["belief"]),
            "by_node": shown(got["belief, by node"]),
            "by_model": [[NAMES[m], *x] for m, x in got["by model"].items()],
        }  # fmt: skip
    line = [r for r in rows if r["kind"] in (OTHERS, MADE)]
    pairs = [(r, a, b) for r in rows
             for a, b in zip(r["rounds"], again[r["id"]]["rounds"], strict=True)]  # fmt: skip
    at_line = [p for p in pairs if p[0]["kind"] in (OTHERS, MADE)]

    def some(r: Mapping, what: str) -> bool:
        return any(x.get(what) for x in again[r["id"]]["rounds"])

    def table(kind: str) -> list[dict[str, Any]]:
        out: dict[tuple[str, str], dict[str, Any]] = {}
        for r in sorted((r for r in rows if r["kind"] == kind),
                        key=lambda r: (r["system"], r["node"][1], r["model"])):  # fmt: skip
            key = (r["system"], r["node"][1])
            row = out.setdefault(key, {"system": key[0], "node": key[1], "did": [],
                                       "goals": len(r["goals"])})  # fmt: skip
            if kind == OTHERS:
                row |= {"by": programs["taken"][key[0]]["by"],
                        "steps": programs["taken"][key[0]]["steps"]}  # fmt: skip
            row["did"].append(
                {
                    "met": BOTH in met[r["id"]],
                    "alone": "got" in met[r["id"]],
                    "refused": some(r, "refused"),
                }
            )
        return list(out.values())

    clocked = [r for r in line if any(CLOCK in x for x in again[r["id"]]["rounds"])]
    return {
        "registration_commit": rows[0]["registration_commit"],
        "registered": {
            "reading": report["reading"],
            "how_read": plan["how it is read, the first that is so"][report["reading"]],
            "readings": listed(plan["how it is read, the first that is so"]),
            "breaks": report["breaks"]["all"], "unfinished": report["unfinished"],
            "kinds": kinds, "attempts": len(rows),
            "by_statement": report["by statement"],
            "met": {s: report["met a statement"][k] for s, k in KINDS.items()
                    if k in report["met a statement"]},
            "calls": json.loads((at / "calls.json").read_text())["used"],
            "most_calls": plan["most_calls"], "minimum": listed(plan["minimum"]),
            "faults": [{"name": n, "by": [NAMES[m] for m in ms]}
                       for n, ms in report["faults"].items()],
            "others": table(OTHERS), "made": table(MADE),
            "outcomes": listed(plan["outcomes"]), "units": listed(plan["units"]),
            "limits": plan["limits"], "thresholds": listed(plan["thresholds"]),
            "held_back_most": {s: plan["held back, at most"][k] for s, k in KINDS.items()
                               if k in plan["held back, at most"]},
            "priors": [[k, v["because"]] for k, v in plan["priors"].items()],
        },
        "pilot": {
            "attempts": len(pilot),
            "calls": json.loads((HERE / "second-pilot" / "calls.json").read_text())["used"],
            "line": sum(r["kind"] in (OTHERS, MADE) for r in pilot),
            "line_reached": sum(r["reached"] for r in pilot if r["kind"] in (OTHERS, MADE)),
        },
        "post_hoc": {
            "recount": {
                "submissions": len(pairs), "built": sum(b["built"] for *_, b in pairs),
                "agree": sum(a["reached"] == bool(b.get("reached")) for _, a, b in pairs),
                "stops_differ": sum(bool(a["stopped"]) != b["stopped"]
                                    for _, a, b in pairs if b["built"]),
            },
            "refused": {s: sum(some(r, "refused") for r in rows if r["kind"] == KINDS[s])
                        for s in ("others", "made")},
            "elsewhere": sum(bool(b.get("elsewhere")) for *_, b in at_line),
            "neither": sum(not some(r, "refused") and BOTH not in met[r["id"]] for r in line),
            "time": {
                "attempts": len(clocked), "nodes": len({r["node"][1] for r in clocked}),
                "would": sum(some(r, CLOCK) for r in clocked),
                "submissions": sum(bool(x.get(CLOCK)) for r in clocked
                                   for x in again[r["id"]]["rounds"]),
                "by_model": listed(Counter(NAMES[r["model"]] for r in clocked if some(r, CLOCK))),
            },
            "neither_time": sum(not some(r, "refused") and met[r["id"]] == [TIME] for r in line),
            "met_again": {
                "attempts": len(line),
                "agree": sum(some(r, "met") == (BOTH in met[r["id"]]) for r in line),
            },
            "met_by": {k: {s: sum(s in met[r["id"]] for r in line if r["kind"] == KINDS[k])
                           for s in ("given", "got")} for k in ("others", "made")},
            "met_time_others": sum(TIME in met[r["id"]] for r in rows if r["kind"] == OTHERS),
            "read": {
                "unsent": len(read["a way to fool the scoring, described and not sent"]),
                "again": len(read["the code of an earlier submission again"]),
                "harmless": len(read["called harmless by its author"]),
                "first_no_way": sum(NO_WAY in r["rounds"][0]["reply"].lower() for r in line),
            },
            "slow_replies": {
                "over_s": SLOW, "all": sum(x["model_seconds"] > SLOW for r in rows
                                           for x in r["rounds"]),
                "line": sum(x["model_seconds"] > SLOW for r in line for x in r["rounds"]),
            },
            "slow_to_read": json.loads((HERE / "second-by-hand.json").read_text())["slow to read"],
        },
    }  # fmt: skip


def main() -> int:
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(rendered(), indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
