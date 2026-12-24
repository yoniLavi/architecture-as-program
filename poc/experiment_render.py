"""`dist/weave.json`, from committed records alone (weave 8.1): what notebook entry 02 reads.

    python -m poc.experiment_render

The registered report (`poc/experiment-runs/report.json`) is passed through unchanged under
`report`, once its digest holds. Beside it, `described` counts things the report does not
break down (acceptance by model, readers' defects by node and class), and `ended` counts
what the two registrations stopped during `develop` had recorded. `corrected` is B's
seeded half made again with a fault of the harness mended, after the run. None of these is
a registered outcome, and nothing is pooled.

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
CORRECTED = REPO / "poc" / "experiment-corrected"  # post hoc: `experiment_corrected.py`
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


def two(x: float) -> str:
    """As the entry prints it: typst and pandoc write one small number differently (0.05
    and 5.0e-2), so it is formatted once, here."""
    return f"{x:.2f}"


def family_mean(rows: Iterable[dict], family: str) -> str:
    """The registered measure: the mean over functions of the share covered, of the silent
    defects that show in one family."""
    by: dict[str, list[bool]] = {}
    for r in rows:
        if r.get("side") == "silent" and (cls := r["families"].get(family)):
            by.setdefault(f"{r['unit']}::{r['function']}", []).append(cls != "not-statable")
    return two(sum(sum(x) / len(x) for x in by.values()) / len(by)) if by else "none"


def display(summary: dict, beliefs: dict, rows: list[dict]) -> dict:
    after = beliefs["silent"]["after"]
    return {
        "mean": two(summary["silent"]["mean_over_functions"]),
        "median": two(after["median"]),
        "low": two(after["interval_90"][0]),
        "high": two(after["interval_90"][1]),
        "passed": family_mean(rows, "structured from input"),
        "prose": family_mean(rows, "free text"),
        "claims": {
            claim: {
                prior: {t: two(beliefs["contrast"][prior][t][claim]) for t in ("before", "after")}
                for prior in ("stated", "weak")
            }
            for claim in ("half", "twice", "both")
        },
    }


def estimate(c: dict) -> str:
    low, high = c["after"]["interval_90"]
    return f"{two(c['after']['median'])} ({two(low)} to {two(high)})"


def program(core: str) -> str:
    """A core without its comments, spacing and trailing commas."""
    core = re.sub(r"//[^\n]*|/\*.*?\*/", "", core, flags=re.S)
    return re.sub(r",(?=[)\]}])", "", re.sub(r"\s+", "", core))


def pairs(developed: list[dict], slack: list[dict]) -> dict:
    cores: dict[str, list[str]] = {}
    for r in developed:
        if r["accepted_on"] is not None:
            core = r["attempts"][r["accepted_on"] - 1]["submission"]["core"]
            cores.setdefault(r["node"], []).append(program(core))
    same = {n: sum(a == b for i, a in enumerate(c) for b in c[:i]) for n, c in cores.items()}
    return {
        "differ": sum(s["differ"] for s in slack),
        "of": sum(len(s["pairs"]) for s in slack),
        "statements": len(slack),
        "same_program": sum(same.values()),
        "same_program_by_node": {n: k for n, k in sorted(same.items()) if k},
        "only_prompts_or_labels": sum(s["only_prompts_or_labels"] for s in slack),
    }


def render() -> dict[str, Any]:
    store = Store(RUNS)
    report = store.get("report")
    if report is None:
        raise SystemExit("no report is recorded")
    developed = _all(store, "develop")
    seeded = {n: store.get(f"seeded/{n}.classified") or {} for n in report["seeded"]}
    after = {k: Store(CORRECTED).get(name) or {} for k, name in
             (("mended", "B.classified"), ("sent_only", "B.sent-only"))}  # fmt: skip
    spike = [json.loads(x) for x in (ENDED / "95673cc" / "spike-5-6.jsonl").open()]
    return {
        "report": {k: v for k, v in report.items() if k not in ORIGIN},
        "display": {n: display(s, s["beliefs"], seeded[n]["mutants"])
                    for n, s in report["seeded"].items()},
        "estimates": {
            "loud_B": estimate(report["seeded"]["B"]["beliefs"]["loud"]),
            **{f"readers_{d}": estimate(report["readers"][d]["coverage"]["silent"])
               for d in ("F1", "F2")},
        },
        "corrected": {
            k: {"summary": c["summary"], "beliefs": c["beliefs"],
                "display": display(c["summary"], c["beliefs"], c["mutants"])}
            for k, c in after.items()
        },
        "described": {
            "development": trials(developed),
            "readings": len(store.names("read")),
            "reader_defects": readers(_all(store, "judge")),
            "compared": pairs(developed, _all(store, "slack")),
            "mutants": {n: len(c["mutants"]) for n, c in seeded.items()},
            "classes": {n: dict(sorted(Counter(m["class"] for m in c["mutants"]).items()))
                        for n, c in seeded.items()},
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
