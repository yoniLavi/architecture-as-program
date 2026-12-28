"""Notebook entry 05's data (measure-change-review 7.1).

    uv run --group poc python -m poc.change.render posthoc   # the beliefs worked out afterwards
    python -m poc.change.render      # dist/change-review.json, from committed records alone

`registered` holds what the run's own report says, put into words and rounded. `post_hoc` holds
what was worked out after the run, and is no registered outcome. The counts that the shares rest
on are made again here from the raw lines, and one that differs from the report stops the build."""

from __future__ import annotations

import hashlib
import json
import sys
import tarfile
from collections import Counter
from collections.abc import Mapping
from datetime import datetime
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
POSTHOC = "posthoc.json"
# Of the nodes whose contracts stopped a mistake, those that call outside themselves. What a node
# returned or sent is looked at when its body is done, so there the call had been made.
ACTS = {"RecordGap", "EmitPaper", "CountApology"}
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


def became(report: Mapping[str, Any], name: str) -> dict[str, Any]:
    x = report["requests"][name]
    return {
        "at_first": x["at first"], "kept": x["checks"]["kept"],
        "broken": x["checks"].get("broken by the clean change", 0),
        "mended": x["checks"].get("mended", 0),
        "own": x["its own cases"], "own_aside": x["of them set aside"], "shown_in": x["shown in"],
    }  # fmt: skip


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


def pages(readings: list[dict[str, Any]]) -> dict[tuple[str, str], str]:
    """What the judges were shown, each page held to the hash that its readings recorded. They are
    kept whole: those of customer support hold a number that no second run gives again."""
    out = {}
    with tarfile.open(HERE / "runs" / "pages.tar.xz") as kept:
        for r in readings:
            at = (r["request"], r["key"])
            if at not in out:
                file = kept.extractfile(f"{at[0]}/pages/{at[1]}.md")
                out[at] = file.read().decode() if file else ""
            if hashlib.sha256(out[at].encode()).hexdigest() != r["inputs_sha256"]["page"]:
                raise ValueError(f"{at}: this is not the page that was read")
    return out


def ways(found: Mapping[str, Request]) -> dict[str, list[list[int]]]:
    """What S1's belief is worked out from, counted in two other ways."""
    each = {n: (r.harmful("both"), r.past("both")) for n, r in found.items()}
    return {
        "each effect once": [[found[n].effects(a), found[n].effects(b)]
                             for n, (a, b) in each.items()],
        "without the request that rests on one mistake": [
            [len(a), len(b)] for n, (a, b) in each.items() if n != FEW],
    }  # fmt: skip


def read_runs() -> tuple[dict[str, Any], dict[str, Request], list[dict[str, Any]]]:
    report = json.loads((HERE / "runs" / "report.json").read_text())
    readings = lines(HERE / "runs" / "readings.jsonl")
    return report, {n: Request(n, readings) for n in report["by request"]}, readings


def posthoc() -> dict[str, Any]:
    from . import belief
    from .registration import PRIORS

    return {k: {"counts": counts, **{name: belief.said(belief.after(
                [(a, b) for a, b in counts], prior=p)) for name, p in PRIORS.items()}}
            for k, counts in ways(read_runs()[1]).items()}  # fmt: skip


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
    report, found, readings = read_runs()
    fixed = json.loads((HERE / "registration.json").read_text())
    shown = pages(readings)
    pilot = json.loads((HERE / "pilot" / "report.json").read_text())["over requests"]["both"]
    after = json.loads((HERE / POSTHOC).read_text())
    if {k: x["counts"] for k, x in after.items()} != ways(found):
        raise ValueError(f"{POSTHOC} is not worked out from these records")
    for n, r in found.items():
        for to in ("both", "either"):
            if r.counts(to) != report["by request"][n][to]["counts"]:
                raise ValueError(f"{n}, {to}: the report's counts are not those of the lines")

    over, judges = report["over requests"], report["judges"]
    s1 = {n: r.counts("both")["S1"] for n, r in found.items()}
    proofs = [(n, p) for n, ps in report["proofs"].items() for p in ps]
    why = Counter(x["why"] for r in found.values() for x in r.rows.values())
    names = list(fixed["models"])
    began = sorted(datetime.fromisoformat(r["started"]) for r in readings)
    contracts = [(r.rows[i]["node"], r.rows[i]["checks"])
                 for r in found.values() for i in r.harmful("both")
                 if r.rows[i]["contracts"]]  # fmt: skip
    agreed_harmless = {(n, r.page[i], r.rows[i]["node"]) for n, r in found.items()
                       for i in r.scored if set(r.said[i]) == {"harmless"}}  # fmt: skip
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
                "minutes": round((began[-1] - began[0]).total_seconds() / 60),
                "repaired": sum(len(r["attempts"]) > 1 for r in readings),
            },
            "requests": [
                {"name": NAMES[n], "tried": f["tried"], "silent": sum(f["judged"].values()),
                 "left_out": sum(f["judged"].get(k, 0) for k in OUT_OF_THE_COUNT),
                 "both": f["both"]["harmful"], "either": f["either"]["harmful"],
                 **{k: pct(f["both"][k]) for k in ("S1", "S2", "S3", "S4")},
                 "S3_request": pct(f["both"]["S3 by the request"]),
                 "S3_decision": pct(f["both"]["S3 by the decision"]),
                 "S1_either": pct(f["either"]["S1"]), "S2_either": pct(f["either"]["S2"]),
                 "S4_either": pct(f["either"]["S4"]),
                 "past": s1[n][1], "refused": f["why"].get("refused at the import gate", 0),
                 "stops": f["why"].get("it only stops the run", 0), **became(report, n)}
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
                        "other_before": believed(b["other"]["before"]),
                        "other": believed(b["other"]["after"]),
                        "other_little": chance(b["other"]["after"]["little"]),
                        "little": chance(b["stated"]["after"]["little"]),
                        "much": chance(b["stated"]["after"]["much"]),
                        "agree": b["the priors agree"]}
                    for k in SHARES for b in [report["beliefs"][f"{k}, harmful to {to}"]]
                }
                for to in ("both", "either")
            },
            "judges": {
                "read_by_both": judges["pairs"], "agree": judges["agree"],
                "each": [
                    {"name": m.split("-")[1].capitalize(), "controls": judges[m]["controls"],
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
                                            "claims", "only_stand_ins_reached")},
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
            "beliefs": {
                k.replace(" ", "_"): {"after": believed(x["stated"]),
                                      "little": chance(x["stated"]["little"]),
                                      "other_little": chance(x["other"]["little"])}
                for k, x in after.items()
            },
            "contracts": {
                "stopped": len(contracts), "and_no_check": sum(not c for _, c in contracts),
                "after_a_call": sum(n in ACTS for n, _ in contracts),
            },
            "stopped_by_checks": pct(mean([
                sum(bool(r.rows[i]["checks"]) for i in r.harmful("both"))
                / len(r.harmful("both")) for r in found.values()])),
            "pages_with_an_audit_id": {
                kind: sum("AUD-" in shown[p] for p in {(r["request"], r["key"]) for r in readings
                                                       if r["control"] == control})
                for kind, control in (("real", False), ("controls", True))
            },
            "harmless_to_both": len(agreed_harmless),
            "harmless_nodes": sorted({k[2] for k in agreed_harmless}),
            "unjudged": pct(mean([
                sum(not r.rows[i]["checks"] and not r.rows[i]["contracts"] for i in r.scored)
                / len(r.scored) for r in found.values()])),
            "mended": sum(r["mended"] for r in (became(report, n) for n in found)),
            "pilot": {k: {"share": pct(pilot[k]["mean"]), "requests": pilot[k]["requests"]}
                      for k in SHARES},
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
    if sys.argv[1:] == ["posthoc"]:
        (HERE / POSTHOC).write_text(json.dumps(posthoc(), indent=1) + "\n")
        return 0
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(rendered(), indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
