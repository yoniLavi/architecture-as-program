"""`dist/weave.json`, from committed records alone (weave 8.1): what notebook entry 02 reads.

    python -m poc.experiment_render

The registered report (`poc/experiment-runs/report.json`) is passed through unchanged under
`report`, once its digest holds. Beside it, `described` counts things the report does not
break down (acceptance by model, readers' defects by node and class), and `ended` counts
what the two registrations stopped during `develop` had recorded. Neither is a registered
outcome, and nothing is pooled.

Stdlib only: `make build` runs it, and it calls no model and builds nothing.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from .records import Store

REPO = Path(__file__).resolve().parents[1]
RUNS = REPO / "poc" / "experiment-runs"
ENDED = REPO / "poc" / "experiment-ended"
STOPPED = {"third": "95673cc", "fourth": "b133c4a"}  # registrations ended during `develop`
# The records' own fields, which say where they come from and are no figure.
ORIGIN = ("sha256", "head", "cli")

_ERROR = re.compile(r"^error: (?!build failed|Lean exited)", re.M)


def unexplained(attempt: dict) -> bool:
    """A build refused at the proof stage whose reason names no error."""
    verdict = attempt["verdict"]
    return (
        verdict["stage"] == "proof"
        and "do not build" in verdict["reason"]
        and not _ERROR.search(verdict["reason"])
    )


def trials(records: Iterable[dict]) -> dict:
    records = list(records)
    attempts = [a for r in records for a in r["attempts"]]
    by_model = {}
    for model in sorted({r["model"] for r in records}):
        mine = [r for r in records if r["model"] == model]
        by_model[model] = {
            "trials": len(mine),
            "accepted": sum(r["accepted_on"] is not None for r in mine),
            "accepted_first": sum(r["accepted_on"] == 1 for r in mine),
        }
    return {
        "trials": len(records),
        "accepted": sum(r["accepted_on"] is not None for r in records),
        "by_model": by_model,
        "attempts": len(attempts),
        "proof_refusals": sum(a["verdict"]["stage"] == "proof" for a in attempts),
        "unexplained": sum(map(unexplained, attempts)),
    }


def _all(store: Store, prefix: str) -> list[dict]:
    return [r for n in store.names(prefix) if (r := store.get(n)) is not None]


def ended(commit: str) -> dict:
    root = ENDED / commit
    log = (root / "develop.log").read_text()
    lost = Counter(re.findall(r"^develop/(\w+)\.\S+: the call failed", log, re.M))
    made = trials(_all(Store(root), "develop"))
    return made | {
        "lost": sum(lost.values()),
        "lost_by_node": dict(sorted(lost.items())),
        "attempted": made["trials"] + sum(lost.values()),
        "unfinished": len(list((root / "unfinished").glob("*.json"))),
    }


def readers(judged: Iterable[dict]) -> dict:
    out: dict[str, dict[str, dict[str, int]]] = {}
    for j in judged:
        for d in j["defects"]:
            node = out.setdefault(j["domain"], {}).setdefault(j["node"], {})
            node[d["class"]] = node.get(d["class"], 0) + 1
    return {d: {n: dict(sorted(c.items())) for n, c in sorted(ns.items())}
            for d, ns in sorted(out.items())}  # fmt: skip


def display(seeded: dict) -> dict:
    """Rates and beliefs as the entry prints them: typst and pandoc write the same small
    number differently (0.05 and 5.0e-2), so it is formatted once, here."""
    out = {}
    for name, s in seeded.items():
        both = s["beliefs"]["contrast"]
        after = s["beliefs"]["silent"]["after"]
        out[name] = {
            "mean": f"{s['silent']['mean_over_functions']:.2f}",
            "median": f"{after['median']:.2f}",
            "low": f"{after['interval_90'][0]:.2f}",
            "high": f"{after['interval_90'][1]:.2f}",
            "both": {
                prior: {when: f"{both[prior][when]['both']:.2f}" for when in ("before", "after")}
                for prior in ("stated", "weak")
            },
        }
    return out


def render() -> dict[str, Any]:
    store = Store(RUNS)
    report = store.get("report")
    if report is None:
        raise SystemExit("no report is recorded")
    slack = report["slack"].values()
    spike = [json.loads(x) for x in (ENDED / "95673cc" / "spike-5-6.jsonl").open()]
    return {
        "report": {k: v for k, v in report.items() if k not in ORIGIN},
        "display": display(report["seeded"]),
        "described": {
            "development": trials(_all(store, "develop")),
            "readings": len(store.names("read")),
            "reader_defects": readers(_all(store, "judge")),
            "compared": {"differ": sum(s["differ"] for s in slack),
                      "of": sum(s["pairs"] for s in slack), "statements": len(slack)},
        },
        "ended": {name: ended(commit) for name, commit in STOPPED.items()},
        "spike": {
            "calls": len(spike),
            "answered_in_form": sum(s.get("form") == "ok" for s in spike),
            "slowest_s": max(s["seconds"] for s in spike),
        },
    }  # fmt: skip


def main() -> int:
    path = REPO / "dist" / "weave.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(render(), indent=1, sort_keys=True) + "\n")
    print(f"wrote {path.relative_to(REPO)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
