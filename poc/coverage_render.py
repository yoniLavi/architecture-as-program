"""`dist/coverage.json`, from committed records alone (second-coverage-run 7.1): what notebook
entry 03 reads.

    python -m poc.coverage_render

`registered` is the run's own account and `corrected` the same made again, after the run, with a
fault of the harness mended. In each, the report passes through unchanged under `report`, once
its digest holds; `shown` holds its figures as the entry prints them; `believed` is the belief
about each coverage, from the same classes; `mutants` counts what became of each. `left_over`
sorts the silent defects V1 cannot speak of by what they touch: it was read off after the run,
as was `strict`, and neither is a registered outcome.

Stdlib only: `make build` runs it, and it calls no model and builds nothing.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from .records import Store

REPO = Path(__file__).resolve().parents[1]
RUNS = REPO / "poc" / "coverage-runs"
CORRECTED = REPO / "poc" / "coverage-corrected"  # post hoc: `coverage_corrected.py`
ORIGIN = ("sha256", "head", "cli")
SCOPES = {"both": "both operators", "tool": "the tool's alone"}
LISTS = r"\b(participants|recipients|attachments|cc|bcc|texts)\b"


def two(x: float | None) -> str:
    """Formatted once, here: typst and pandoc write one small number differently."""
    return "none" if x is None else f"{x:.2f}"


def chance(p: float) -> str:
    return "under 0.01" if p < 0.005 else "over 0.99" if p > 0.995 else two(p)


def claims(contrast: dict) -> dict:
    return {
        "claims": {
            c: {
                prior: {t: chance(contrast[prior][t][c]) for t in ("before", "after")}
                for prior in ("stated", "weak")
            }
            for c in ("half", "twice", "both")
        },
        "prior_s": contrast["the_answer_is_the_prior_s"],
        "seen": contrast["seen"],
        "functions": contrast["functions"],
        "defects": contrast["defects"],
    }


def scope(report: dict) -> dict:
    return {
        "R1": {
            v: {
                "all": claims(c),
                "without_readers": claims(c["without_readers"]),
                "with_banking": claims(c["with_banking"]),
            }
            for v, c in report["R1"].items()
        },
        "mean": {
            k: {v: two(report[k]["all"][v]["mean_over_functions"]) for v in ("V0", "V1")}
            for k in ("R2", "R3")
        },
        "family_mean": {
            f: {v: two(x[v]["mean_over_functions"]) for v in ("V0", "V1")}
            for f, x in report["R2"]["by_family"].items()
        },
    }


def estimate(c: dict) -> str:
    low, high = c["after"]["interval_90"]
    return f"{two(c['after']['median'])} ({two(low)} to {two(high)})"


def touches(name: str) -> str:
    """What an uncovered silent defect changes, by its mutant's name."""
    if re.search(LISTS, name):
        return "a list"
    return "an optional value" if "None" in name or "location" in name else "other"


def account(report: dict, classed: dict) -> dict[str, Any]:
    """One making of the run's figures, registered or corrected."""
    by = classed["versions"]
    every = by["V1"]["mutants"]
    left = [m for m in every if m.get("side") == "silent" and m["class"] == "not-statable"]
    return {
        "report": {k: v for k, v in report.items() if k not in ORIGIN},
        "shown": {k: scope(report[name]) for k, name in SCOPES.items()},
        "believed": {
            k: {
                v: {side: estimate((x if k == "both" else x["tool_alone"])["beliefs"][side])
                    for side in ("silent", "loud")}
                for v, x in by.items()
            }
            for k in SCOPES
        },
        "strict": {
            k: {v: (x if k == "both" else x["tool_alone"])["summary"]["silent"][
                "coverage_on_every_case"] for v, x in by.items()}
            for k in SCOPES
        },
        "classes": {v: x["summary"]["silent"]["classes"] for v, x in by.items()},
        "mutants": {
            "made": len(every),
            "by_us": sum(m["genre"] == "argument" for m in every),
            "refused_at_the_gate": sum(m["class"] == "gate-refused" for m in every),
            "not_seen_to_differ": sum(
                m.get("side") is None and m["class"] != "gate-refused" for m in every
            ),
            "silent": sum(m.get("side") == "silent" for m in every),
            "loud": sum(m.get("side") == "loud" for m in every),
        },
        "ours": {v: _less(report, v) for v in ("V0", "V1")},
        "left_over": dict(Counter(touches(m["name"].split(": ", 1)[1]) for m in left)),
    }  # fmt: skip


def _less(report: dict, version: str) -> dict[str, int]:
    """Our operator's silent defects: all, less the tool's."""
    whole, tool = (report[SCOPES[k]]["R2"]["all"][version] for k in ("both", "tool"))
    return {k: whole[k] - tool[k] for k in ("covered", "of")}


def render() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name, root in (("registered", RUNS), ("corrected", CORRECTED)):
        store = Store(root)
        report, classed = store.get("report"), store.get("TS.classified")
        if report is None or classed is None:
            raise SystemExit(f"the {name} run is not recorded whole")
        out[name] = account(report, classed)
    seeds = Store(RUNS).get("TS.seeds") or {}
    writers = {m["unit"] for m in seeds["mutants"] if m["genre"] == "argument"}
    sent_only = Store(REPO / "poc" / "experiment-corrected").get("B.sent-only") or {}
    contrast = sent_only["beliefs"]["contrast"]
    pilots = {}
    for n in ("P", "PA"):
        made = json.loads((REPO / "poc" / "seeds" / f"{n}-widened.json").read_text())
        both = made["versions"]["V1"]["beliefs"]["contrast"]["stated"]
        pilots[n] = {t: chance(both[t]["both"]) for t in ("before", "after")}
    return {
        **out,
        "library": {"components": len(seeds["reference"]), "writers": len(writers)},
        "pilots": pilots,
        "gain": {
            k: {
                "all": two(
                    out["corrected"]["report"][name]["R2"]["all"]["V1 less V0"][
                        "mean_over_functions"
                    ]
                )
            }
            for k, name in SCOPES.items()
        },
        "seen_mean": {
            n: {
                "loud": two(x["loud"]["all"]["V1"]["mean_over_functions"]),
                **{v: two(x["silent"]["all"][v]["mean_over_functions"]) for v in ("V0", "V1")},
            }
            for n, x in out["corrected"]["report"]["R6"].items()
        },
        "banking_before": {
            "both": chance(contrast["stated"]["after"]["both"]),
            "defects": contrast["defects"]["structured from input"],
        },
    }


def banking() -> dict[str, Any]:
    """Banking on the reading the author did not take, beside entry 02's own. A file apart, so
    that entry 02's addendum can read it without resting on entry 03's."""
    other = Store(CORRECTED).get("B.only-writes")
    then = Store(REPO / "poc" / "experiment-corrected").get("B.classified")
    if other is None or then is None:
        raise SystemExit("banking's two readings are not recorded")

    def of(rows: list, side: str) -> dict[str, int]:
        mine = [m for m in rows if m.get("side") == side]
        return {
            "covered": sum(m["class"] != "not-statable" for m in mine),
            "of": len(mine),
        }

    r6 = other["R6"]["V1"]["mutants"]
    both = {
        name: x["beliefs"]["contrast"]["stated"]["after"]["both"]
        for name, x in (("other", other["entry 02"]), ("entry_02", then))
    }
    return {
        "R6": {side: of(r6, side) for side in ("silent", "loud")},
        "entry_02": {side: of(then["mutants"], side) for side in ("silent", "loud")},
        "other": {side: of(other["entry 02"]["mutants"], side) for side in ("silent", "loud")},
        "both": {name: chance(p) for name, p in both.items()},
    }


def main() -> int:
    for name, made in (("coverage", render()), ("coverage-banking", banking())):
        path = REPO / "dist" / f"{name}.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(made, indent=1, sort_keys=True) + "\n")
        print(f"wrote {path.relative_to(REPO)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
