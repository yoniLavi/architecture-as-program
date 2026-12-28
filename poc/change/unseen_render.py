"""Notebook entry 06's figures, from committed records (check-on-unseen-cases 5.3).

    python -m poc.change.unseen_render     # dist/unseen-cases.json; no model, no component is run

`registered` is the run's own report, put into words. `post_hoc` was worked out afterwards."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Mapping
from typing import Any

from . import second
from .architect import ROOT
from .measured import JUDGES, _lines
from .mistakes import BEFORE, HARMFUL, UNREADABLE, together
from .render import believed, chance, pct

HERE = ROOT / "poc" / "change"
RUNS = HERE / "unseen-runs"
OUT = ROOT / "dist" / "unseen-cases.json"
ONCE, EVERY = "each effect once", "every alteration"
SHARES = ("T1", "T2", "T3")
SHORT = {"claude-opus-5-6": "Opus 5.6", "claude-sonnet-5-6": "Sonnet 5.6"}
NAMES = {
    "out-of-hours-notice-for-handovers": "Out of hours notice",
    "log-questions-we-cannot-answer": "Log questions",
    "warn-us-when-answers-keep-failing": "Warn us",
    "confirm-account-changes-before-acting": "Confirm account changes",
    "carry-over-what-didn-t-fit": "Carry over",
    "weekly-look-back-on-sundays": "Weekly look back",
    "check-security-items-against-my-stack": "Check security items",
    "queue-must-read-papers-for-later": "Queue must-read papers",
}


class Request:
    """A request's alterations on both sets of cases, and what the judges said."""

    def __init__(self, name: str, readings: list[dict[str, Any]], judge: str = "") -> None:
        first = _lines(HERE / "runs" / name / "alterations.jsonl")
        new = _lines(RUNS / name / "alterations.jsonl")
        self.pairs = {n["index"]: (f, n) for f, n in second.paired(first, new)}
        said: dict[int, list[str]] = {}
        for r in readings:
            if r["request"] == name and not r["control"] and judge in ("", r["model"]):
                for i in r["stands_for"]:
                    said.setdefault(i, []).append(r["fate"])
        self.fate = {i: together(x) for i, x in said.items()}

    def effects(self, fates: set[str]) -> dict[str, list[int]]:
        out: dict[str, list[int]] = {}
        for i, x in self.fate.items():
            if x in fates:
                out.setdefault(second.effect(*self.pairs[i]), []).append(i)
        return out

    def past(self, fates: set[str]) -> list[list[int]]:
        """The effects that nothing stopped before release, each with its alterations."""
        return [of for of in self.effects(fates).values() if not second.told(self.pairs[of[0]][0])]

    def stopped_here(self, i: int) -> bool:
        """Whether the same checks and contracts would stop it on the new cases."""
        n = self.pairs[i][1]
        return bool(n["checks"] or n["contracts"] or n["stops"])

    def silent(self) -> tuple[list[dict], list[dict]]:
        """What does something different outside and goes on: on the first cases, on the new."""
        return tuple([p[k] for p in self.pairs.values() if p[k]["why"].startswith("breaks")]
                     for k in (0, 1))  # fmt: skip


def requests(judge: str = "") -> dict[str, Request]:
    readings = _lines(RUNS / "readings.jsonl")
    report = json.loads((RUNS / "report.json").read_text())
    return {n: Request(n, readings, judge) for n in report["by request"]}


def untold_harmful(r: Request) -> tuple[int, int]:
    """Harmful and past, were the pairs left out harmful wherever nothing had stopped them."""
    more = len(r.past({BEFORE, UNREADABLE}))
    return len(r.effects({HARMFUL})) + more, len(r.past({HARMFUL})) + more


def other_counts() -> dict[str, list[list[int]]]:
    """Counts of T1 that were not registered with a belief, for `unseen_posthoc`."""
    return {
        "Opus alone": [
            [len(r.effects({HARMFUL})), len(r.past({HARMFUL}))]
            for r in requests("claude-opus-5-6").values()
        ],
        "left out and not stopped is harmful": [
            list(untold_harmful(r)) for r in requests().values()
        ],
    }


def share(x: Mapping[str, Any]) -> dict[str, Any]:
    return {k: {"share": pct(x[k]["mean"]), "requests": x[k]["requests"],
                "of": x[k]["in all"][0], "past": x[k]["in all"][1]} for k in SHARES}  # fmt: skip


def _entry_05(names: list[str]) -> dict[str, dict[str, Any]]:
    """For each request, what got past everything in entry 05, each effect once, what was left out,
    and what became here of the alterations that got past there."""
    counts = json.loads((HERE / "posthoc.json").read_text())["each effect once"]["counts"]
    said: dict[tuple[str, int], list[str]] = {}
    for r in _lines(HERE / "runs" / "readings.jsonl"):
        if not r["control"]:
            for i in r["stands_for"]:
                said.setdefault((r["request"], i), []).append(r["fate"])
    order = list(json.loads((HERE / "runs" / "report.json").read_text())["by request"])
    out = {}
    for n in names:
        harmful, past = counts[order.index(n)]
        fates = [together(x) for (m, _), x in said.items() if m == n]
        out[n] = {"harmful": harmful, "past": past, "share": pct(past / harmful),
                  "left_out": sum(f in (BEFORE, UNREADABLE) for f in fates)}  # fmt: skip
    return out


def _heap(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Requests whose checks are mostly tied to the first cases, or the others, in one heap."""
    k = {x: sum(r[x] for r in rows) for x in ("checks", "tied", "harmful", "past", "missed_here")}
    return {"names": [r["name"] for r in rows], **k, "before": pct(k["past"] / k["harmful"]),
            "here": pct(k["missed_here"] / k["harmful"])}  # fmt: skip


def kinds(found: Mapping[str, Request]) -> list[dict[str, Any]]:
    """The reading of what got past. It must speak of each effect once, and of nothing else."""
    read = json.loads((HERE / "unseen-kinds.json").read_text())["kinds"]
    left = {(n, i): of for n, r in found.items() for of in r.past({HARMFUL}) for i in of}
    out = []
    for k in read:
        never = checks = 0
        for n, of in k["of"].items():
            for i in of:
                same = left[n, i]
                for j in same:
                    del left[n, j]
                first, new = found[n].pairs[i]
                never += first["why"] == "nothing outside differs"
                checks += bool(new["checks"])
        out.append({**{w: k[w] for w in ("kind", "example", "why")},
                    "effects": sum(map(len, k["of"].values())), "never_shown": never,
                    "a_check_speaks_now": checks})  # fmt: skip
    if left:
        raise ValueError(f"the reading leaves out {sorted(left)}")
    return out


def rendered() -> dict[str, Any]:
    report = json.loads((RUNS / "report.json").read_text())
    fixed = json.loads((HERE / "unseen-registration.json").read_text())
    readings, found = _lines(RUNS / "readings.jsonl"), requests()
    asked = json.loads((HERE / "unseen-posthoc.json").read_text())
    if {k: b["counts"] for k, b in asked["beliefs"].items()} != other_counts():
        raise ValueError("unseen-posthoc.json was not worked out from these records")
    before = _entry_05(list(found))
    rows, crossed = [], Counter()
    for n, f in report["by request"].items():
        x, was = f["both"][ONCE], fixed["changes"][n]
        mistakes = [of[0] for of in found[n].effects({HARMFUL}).values()]
        for i in mistakes:
            crossed[bool(second.told(found[n].pairs[i][0])), found[n].stopped_here(i)] += 1
        missed = sum(not found[n].stopped_here(i) for i in mistakes)
        rows.append({
            "name": NAMES[n], "run": f["run again"], "judged": sum(f["judged"].values()),
            "harmful": x["harmful"], "past": x["counts"]["T1"][1], "T1": pct(x["T1"]),
            "T1_every": pct(f["both"][EVERY]["T1"]), "T1_either": pct(f["either"][ONCE]["T1"]),
            "used": x["counts"]["T2"][1], "never": x["counts"]["T3"][1],
            "left_out": sum(f["left out"].values()),
            "left_out_untold": f["left out"].get("not told of", 0),
            "stops_in_some_case": f["stops the run in some new case"],
            "cases": was["written"] - was["set aside"], "wrote": was["written"],
            "asked_for_in": was["does what was asked in"],
            "again": "yes" if was["written again"] else "no",
            "before": before[n], "missed_here": missed,
            "missed_here_share": pct(missed / len(mistakes)), "missed": missed / len(mistakes),
            "checks": asked["checks"][n]["checks"],
            "tied": asked["checks"][n]["tied"],
                "speak_first": asked["checks"][n]["speak on the first"],
            "speak_new": asked["checks"][n]["speak on the new"],
        })  # fmt: skip
    # Were every pair that was left out harmful after all.
    any_of = {HARMFUL, BEFORE, UNREADABLE}
    worst = [len(r.past(any_of)) / len(r.effects(any_of)) for r in found.values()]
    untold = [untold_harmful(r) for r in found.values()]
    stopped_too = [len(r.past({HARMFUL})) / (len(r.effects({HARMFUL}))
                   + len(r.effects({BEFORE, UNREADABLE})) - len(r.past({BEFORE, UNREADABLE})))
                   for r in found.values()]  # fmt: skip
    read = json.loads((HERE / "unseen-kinds.json").read_text())["kinds"]
    numbers = next(k["of"] for k in read if k["kind"].startswith("A ticket number"))
    no_numbers = [(r["past"] - len(numbers.get(n, ())), r["harmful"] - len(numbers.get(n, ())))
                  for n, r in zip(found, rows, strict=True)]  # fmt: skip
    silent = [
        [len(rs), sum(not r["checks"] for r in rs)]
        for rs in ([x for r in found.values() for x in r.silent()[k]] for k in (0, 1))
    ]
    steady = [r for r in rows if r["name"] != NAMES["out-of-hours-notice-for-handovers"]]
    beside, shown = report["beside"], report["beside"]["shown by which cases"]
    why = Counter(w for f in report["by request"].values() for w, n in f["on the new cases"].items()
                  for _ in range(n))  # fmt: skip
    j = report["judges"]
    main = report["by request"].values()
    return {
        "registration_commit": report["registration_commit"],
        "registered": {
            "fixed": {k: fixed[k] for k in ("limits", "by_construction", "claims", "approval")}
            | {"told": [{"mean": x["mean"], "spread": x["spread"], "tied": x["tied"],
                         "width": x["interval's width"], "holds": x["interval holds the truth"],
                         "little": x["little, at 0.8 or more"]}
                        for x in fixed["what a run of this size can tell"]]},
            "alterations": fixed["alterations"], "readings": len(readings),
            "most": fixed["most_readings"], "requests": rows,
            "over": {h: {"once": share(x[ONCE]), "every": share(x[EVERY])}
                     for h, x in report["over requests"].items()},
            "a_first_check_speaks": report["over requests"]["both"][ONCE][
                "of T1, a first check speaks on a new case"],
            "late": report["over requests"]["both"][ONCE]["of T2, the wrong call was made first"],
            "stopped_by": dict(sum((Counter(f["both"][ONCE]["stopped before release by"])
                                    for f in main), Counter())),
            "beliefs": {
                h: {w: {p: {"before": believed(x[q]["before"]), "after": believed(x[q]["after"]),
                            "little": chance(x[q]["after"]["little"]),
                            "much": chance(x[q]["after"]["much"])}
                        for p, q in (("wide", "wide"), ("entry_05", "from entry 05"))}
                    | {"agree": x["the priors agree"]}
                    for w, x in (("once", report["beliefs"][f"T1, harmful to {h}, {ONCE}"]),
                                 ("every", report["beliefs"][f"T1, harmful to {h}, {EVERY}"]))}
                for h in ("both", "either")
            },
            "without_the_faulty": share(beside["without out-of-hours-notice-for-handovers"]),
            "without_the_word": share(beside["without the tool's word"]),
            "alone": [{"name": SHORT[m],
                       "T1": pct(beside["each judge alone"][m]["T1"]["mean"]),
                       "controls": j[m]["controls"], "objected": j[m]["objected to one"]}
                      for m in JUDGES],
            "papers_objected": {k: sum(
                r["request"] == "queue-must-read-papers-for-later" and not r["control"]
                and r["model"] == m and r["fate"] == BEFORE for r in readings)
                for k, m in (("opus", JUDGES[0]), ("sonnet", JUDGES[1]))},
            "agree": j["agree"], "read_by_both": j["pairs"],
            "shown": {k.replace(" ", "_"): v for k, v in shown.items()},
            "why": {k.replace(" ", "_"): v for k, v in why.items()},
            "stops_in_some_case": sum(r["stops_in_some_case"] for r in rows),
            "entry_05": {"once": pct(report["entry 05"][ONCE]),
                         "every": pct(report["entry 05"][EVERY])},
        },
        "post_hoc": {
            "with_all_left_out_harmful": pct(sum(worst) / len(worst)),
            "with_the_unstopped_left_out_harmful": pct(sum(b / a for a, b in untold) / len(untold)),
            "papers_with_them": dict(zip(("of", "past"), untold[list(found).index(
                "queue-must-read-papers-for-later")], strict=True)),
            "without_the_numbers": pct(sum(a / b for a, b in no_numbers) / len(no_numbers)),
            "beliefs": {k: {"after": believed(b["after"]), "little": chance(b["after"]["little"])}
                        for k, b in asked["beliefs"].items()},
            "with_only_the_stopped_left_out_harmful": pct(sum(stopped_too) / len(stopped_too)),
            "tied": [_heap([r for r in rows if (2 * r["tied"] > r["checks"]) == most])
                     for most in (True, False)],
            "on_the_new_cases": {
                "missed": pct(sum(r["missed"] for r in rows) / len(rows)),
                "in_all": sum(r["missed_here"] for r in rows),
                "stopped_only_before": crossed[True, False],
                "stopped_only_here": crossed[False, True],
            },
            "breaks_no_check": {k: {"of": a, "none": b, "share": pct(b / a)}
                                for k, (a, b) in zip(("first", "new"), silent, strict=True)},
            "checks": {k: sum(r[k] for r in rows)
                       for k in ("checks", "tied", "speak_first", "speak_new")},
            "without_the_faulty_before": pct(
                sum(r["before"]["past"] / r["before"]["harmful"] for r in steady) / len(steady)),
            "in_one_heap": pct(sum(r["past"] for r in rows) / sum(r["harmful"] for r in rows)),
            "kinds": kinds(found),
        },
    }  # fmt: skip


def main() -> int:
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(rendered(), indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
