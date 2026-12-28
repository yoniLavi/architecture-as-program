"""Notebook entry 05's data (measure-change-review 7.1).

    python -m poc.change.render      # dist/change-review.json, from committed records alone

`registered` holds what the run's own report says, put into words and rounded. `post_hoc` holds
what was worked out after the run, and is no registered outcome. The counts that the shares rest
on are made again here from the raw lines, and one that differs from the report stops the build."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
HERE = REPO / "poc" / "change"
OUT = REPO / "dist" / "change-review.json"
NAMES = {
    "out-of-hours-notice-for-handovers": "Out of hours notice",
    "log-questions-we-cannot-answer": "Log questions",
    "warn-us-when-answers-keep-failing": "Warn us",
    "confirm-account-changes-before-acting": "Confirm account changes",
    "carry-over-what-didn-t-fit": "Carry over",
    "weekly-look-back-on-sundays": "Weekly look-back",
    "check-security-items-against-my-stack": "Check security items",
    "queue-must-read-papers-for-later": "Queue must-read papers",
}
FEW = "out-of-hours-notice-for-handovers"  # its judges objected to the change as built
HARMFUL, SHARES = "harmful", ("S1", "S2", "S4")
OUT_OF_THE_COUNT = {"the change as built", "unreadable"}


def lines(path: Path) -> list[dict[str, Any]]:
    return [json.loads(x) for x in path.read_text().splitlines()]


def pct(x: float | None) -> str:
    return "none" if x is None else f"{100 * x:.0f}%"


def mean(of: list[float]) -> float:
    return sum(of) / len(of)


class Request:
    """One request's alterations, and what both judges said of each."""

    def __init__(self, name: str, readings: list[dict[str, Any]]) -> None:
        self.name = name
        self.rows = {r["index"]: r for r in lines(HERE / "runs" / name / "alterations.jsonl")}
        self.said: dict[int, list[str]] = {}
        self.page: dict[int, str] = {}
        for r in readings:
            if r["request"] == name and not r["control"]:
                for i in r["stands_for"]:
                    self.said.setdefault(i, []).append(r["fate"])
                    self.page[i] = r["key"]
        self.scored = {i for i, x in self.said.items() if not OUT_OF_THE_COUNT & set(x)}

    def harmful(self, to: str) -> set[int]:
        whole = all if to == "both" else any
        return {i for i in self.scored if whole(x == HARMFUL for x in self.said[i])}

    def past(self, to: str, *, checks: bool = True) -> set[int]:
        return {
            i for i in self.harmful(to)
            if not self.rows[i]["contracts"] and not (checks and self.rows[i]["checks"])
        }  # fmt: skip

    def counts(self, to: str) -> dict[str, list[int]]:
        bad = self.harmful(to)
        quiet = {i for i in self.scored if not self.rows[i]["checks"]}
        return {"S1": [len(bad), len(self.past(to))],
                "S2": [len(bad), len(self.past(to, checks=False))],
                "S4": [len(quiet), len(quiet & bad)]}  # fmt: skip

    def effects(self, of: set[int]) -> int:
        return len({self.page[i] for i in of})


def believed(x: Mapping[str, Any]) -> str:
    lo, hi = x["interval_90"]
    return f"{pct(x['median'])} ({pct(lo)} to {pct(hi)})"


def chance(x: float) -> str:
    return "under 1%" if x < 0.01 else "over 99%" if x > 0.99 else pct(x)


def told(rows: list[dict[str, Any]], size: int) -> dict[str, Any]:
    """What a run of this size was simulated to tell, as ranges over the two spreads."""
    mine = [r for r in rows if r["requests"] == size]
    free, tied = ([r for r in mine if bool(r.get("tied")) == t] for t in (False, True))

    def between(of: list[dict], key: str) -> str:
        lo, hi = min(r[key] for r in of), max(r[key] for r in of)
        return f"{100 * lo:.0f}" if lo == hi else f"{100 * lo:.0f} to {100 * hi:.0f}"

    def at(true: float, of: list[dict] = free) -> list[dict]:
        return [r for r in of if r["mean"] == true]

    return {
        "width": between(mine, "interval's width"),
        "holds": between(free, "interval holds the truth"),
        "holds_tied": between(tied, "interval holds the truth"),
        "little_at_10": between(at(0.1), "little, at 0.8 or more"),
        "much_at_80": between(at(0.8), "much, at 0.8 or more"),
        "much_at_60": between(at(0.6), "much, at 0.8 or more"),
        "much_at_60_tied": between(at(0.6, tied), "much, at 0.8 or more"),
    }


def kinds(found: Mapping[str, Request]) -> list[dict[str, Any]]:
    """An agent's reading of what nothing stopped. It must speak of each of those once."""
    read = json.loads((HERE / "past-kinds.json").read_text())
    said = [(n, i) for k in read["kinds"] for n, of in k["alterations"].items() for i in of]
    want = {(n, i) for n, r in found.items() for i in r.past("both")}
    if len(said) != len(set(said)) or set(said) != want:
        raise ValueError("the reading is not of the mistakes that nothing stopped, each once")
    uneven = read["judged unevenly"]
    r = found[uneven["request"]]
    if not set(uneven["harmful"]) <= r.harmful("both") or any(
        set(r.said[i]) != {"harmless"} for i in uneven["harmless"]
    ):
        raise ValueError("the judges did not say what the reading says of them")
    return [
        {"kind": k["kind"], "example": k["example"], "why": k["why"],
         "alterations": sum(map(len, k["alterations"].values())),
         "effects": sum(found[n].effects(set(of)) for n, of in k["alterations"].items())}
        for k in read["kinds"]
    ]  # fmt: skip


def rendered() -> dict[str, Any]:
    report = json.loads((HERE / "runs" / "report.json").read_text())
    fixed = json.loads((HERE / "registration.json").read_text())
    readings = lines(HERE / "runs" / "readings.jsonl")
    found = {n: Request(n, readings) for n in report["by request"]}
    for n, r in found.items():
        for to in ("both", "either"):
            if r.counts(to) != report["by request"][n][to]["counts"]:
                raise ValueError(f"{n}, {to}: the report's counts are not those of the lines")

    over, judges = report["over requests"], report["judges"]
    s1 = {n: r.counts("both")["S1"] for n, r in found.items()}
    proofs = [(n, p) for n, ps in report["proofs"].items() for p in ps]
    why = Counter(x["why"] for r in found.values() for x in r.rows.values())
    names = list(fixed["models"])
    return {
        "registration_commit": report["registration_commit"],
        "registered": {
            "run": {
                "requests": len(found), "asked": len(report["requests"]),
                "alterations": sum(len(r.rows) for r in found.values()),
                "why": {k.replace(" ", "_"): v for k, v in sorted(why.items())},
                "silent": sum(len(r.said) for r in found.values()),
                "stops_in_some_case": sum(
                    f["stops the run in some case"] for f in report["by request"].values()),
                "readings": len(readings), "most": fixed["most_readings"],
                "pages": len(readings) // len(names), "cap": fixed["cap"],
                "repaired": sum(len(r["attempts"]) > 1 for r in readings),
            },
            "requests": [
                {"name": NAMES[n], "tried": f["tried"], "silent": sum(f["judged"].values()),
                 "left_out": sum(f["judged"].get(k, 0) for k in OUT_OF_THE_COUNT),
                 "both": f["both"]["harmful"], "either": f["either"]["harmful"],
                 **{k: pct(f["both"][k]) for k in ("S1", "S2", "S3", "S4")},
                 "past": s1[n][1]}
                for n, f in report["by request"].items()
            ],
            "over": {
                to: {k.replace(" ", "_"): {"share": pct(x["mean"]), "requests": x["requests"]}
                     for k, x in over[to].items() if isinstance(x, dict)}
                for to in ("both", "either")
            },
            "stopped_by_contracts": pct(1 - over["both"]["S2"]["mean"]),
            "beliefs": {
                to: {
                    k: {"before": believed(b["stated"]["before"]),
                        "after": believed(b["stated"]["after"]),
                        "other": believed(b["other"]["after"]),
                        "little": chance(b["stated"]["after"]["little"]),
                        "much": chance(b["stated"]["after"]["much"]),
                        "agree": b["the priors agree"]}
                    for k in SHARES for b in [report["beliefs"][f"{k}, harmful to {to}"]]
                }
                for to in ("both", "either")
            },
            "judges": {
                "pairs": judges["pairs"], "agree": judges["agree"],
                "each": [
                    {"name": m, "controls": judges[m]["controls"],
                     "objected": judges[m]["objected to one"],
                     "harmful": judges[m]["of the pairs"].get(HARMFUL, 0),
                     "harmless": judges[m]["of the pairs"].get("harmless", 0),
                     "as_built": judges[m]["of the pairs"].get("the change as built", 0),
                     **{k: pct(mean([f["each judge alone"][m][k]
                                     for f in report["by request"].values()
                                     if f["each judge alone"][m][k] is not None]))
                        for k in ("S1", "S2")}}
                    for m in names
                ],
            },
            "proofs": {"tried": len(proofs), "refused": sum(p["refused"] for _, p in proofs)},
            "fixed": {k: fixed[k] for k in ("limits", "by_construction", "before this", "rule",
                                            "claims", "outcomes")},
            "told": told(fixed["what a run of this size can tell"], len(found)),
        },
        "post_hoc": {
            "past": sum(x[1] for x in s1.values()), "harmful": sum(x[0] for x in s1.values()),
            "pooled": pct(sum(x[1] for x in s1.values()) / sum(x[0] for x in s1.values())),
            "without_few": pct(mean([b / a for n, (a, b) in s1.items() if n != FEW])),
            "effects_past": sum(r.effects(r.past("both")) for r in found.values()),
            "effects": sum(r.effects(r.harmful("both")) for r in found.values()),
            "by_effect": pct(mean([r.effects(r.past("both")) / r.effects(r.harmful("both"))
                                   for r in found.values()])),
            "kinds": kinds(found),
            "proofs_of_past": {
                "tried": sum(p["index"] in found[n].past("both") for n, p in proofs),
                "refused": sum(p["index"] in found[n].past("both") and p["refused"]
                               for n, p in proofs),
            },
            "few": {
                "objected_by_both": sum(x.count("the change as built") == len(names)
                                        for x in found[FEW].said.values()),
                "objected_by_one": sum(x.count("the change as built") == 1
                                       for x in found[FEW].said.values()),
            },
        },
    }  # fmt: skip


def main() -> int:
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(rendered(), indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
