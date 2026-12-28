"""Notebook entry 07's figures, from committed records (write-checks-as-rules 4.1).

    python -m poc.change.rules_render     # dist/check-rules.json; no model, no component is run

All of it is exploratory. Counts are given for each writing; the one share is the figure by which
the author had fixed beforehand what would follow."""

from __future__ import annotations

import ast
import json
from collections import Counter
from collections.abc import Mapping
from typing import Any

from ..architect.abstract import parse_json_object
from . import rules, stage_one, unseen_render
from .architect import ROOT
from .mistakes import HARMFUL
from .render import pct
from .rules import ARMS, AS_NOW, AS_RULES

OUT = ROOT / "dist" / "check-rules.json"
SETS = stage_one.SETS
KEYS = {AS_NOW: "now", AS_RULES: "rules"}
FEED = "weekly-look-back-on-sundays"
NIGHT = "out-of-hours-notice-for-handovers"
STACK = "check-security-items-against-my-stack"


def first_replies(name: str, arm: str, rep: int) -> list[dict[str, Any]]:
    at = rules.HERE / "written" / name / f"{arm.replace(' ', '-')}-{rep}" / "first.json"
    return parse_json_object(json.loads(at.read_text())["reply"])[0]["checks"]


def kept_checks(name: str, arm: str, rep: int) -> list[dict[str, Any]]:
    """The checks that were asked: the second reply's in place of those that were sent back."""
    at = rules.HERE / "written" / name / f"{arm.replace(' ', '-')}-{rep}"
    got = {c["name"]: c for c in first_replies(name, arm, rep)}
    if (at / "second.json").exists():
        text = json.loads((at / "second.json").read_text())["reply"]
        got |= {c["name"]: c for c in parse_json_object(text)[0]["checks"]}
    held = json.loads((stage_one.ASKED / f"{name}.json").read_text())[f"{arm} {rep}"]["checks"]
    return [got[c["name"]] for c in held]


def put_together(source: str) -> bool:
    """Whether a check makes a text out of parts that are themselves written out in it."""

    def fixed(n: ast.AST) -> bool:
        return isinstance(n, ast.Constant) or (
            isinstance(n, ast.BinOp) and fixed(n.left) and fixed(n.right)
        )

    return any(
        isinstance(n, ast.BinOp) and isinstance(n.left, ast.Constant)
        and isinstance(n.left.value, str) and isinstance(n.op, (ast.Add, ast.Mult))
        and fixed(n.right) for n in ast.walk(ast.parse(source))
    )  # fmt: skip


def wrong_channel(source: str) -> bool:
    """Whether a check of the feed service looks for what is sent among replies alone. The digest
    is a notice, and the service sends no reply."""
    s = source.replace('"', "'")
    return ("'send'" in s or "ResponseChannel" in s) and "'notify'" not in s and "Notifier" not in s


PHRASE = "reply exactly"  # by which some first cases steer the stand-in for the language model


def kinds(found: unseen_render.Request, asked: Mapping[str, Any]) -> dict[str, list[int]]:
    """The mistakes by which sets of checks stop them on the unseen cases: `told` by a contract or a
    stopped run whatever the checks say, stopped by `none`, by `some` or by `all` sets."""
    out: dict[str, list[int]] = {"told": [], "none": [], "some": [], "all": []}
    for of in found.effects({HARMFUL}).values():
        row = found.pairs[of[0]][1]
        by = [any(of[0] in c["unseen"]["stops"] for c in g["checks"]) for g in asked.values()]
        told = row.get("contracts") or row.get("stops")
        out["told" if told else "all" if all(by) else "some" if any(by) else "none"].append(of[0])
    return out


def empty_tickets(found: unseen_render.Request, of: list[int]) -> int:
    """Of these mistakes, those that raise an event with nothing where the ticket's number goes."""
    return sum(any(o["kind"] == "EventEmitter" and o["args"]["event"].startswith(":")
                   for run in found.pairs[i][1]["acts"].values() for o in run["outside"])
               for i in of)  # fmt: skip


def rendered() -> dict[str, Any]:
    report = json.loads(stage_one.REPORT.read_text())
    if report != json.loads(json.dumps(stage_one.report())):
        raise ValueError("stage-one.json was not worked out from these records")
    by = report["by request"]
    asked = {n: json.loads((stage_one.ASKED / f"{n}.json").read_text()) for n in by}
    reps = stage_one.REPS
    found = unseen_render.requests()
    sorts = {n: kinds(found[n], asked[n]) for n in by}
    requests = []
    for n, f in by.items():
        w = f["writings"]
        requests.append({
            "name": unseen_render.NAMES[n], "harmful": f["harmful"],
            **{k: len(v) for k, v in sorts[n].items()},
            **{KEYS[a]: {**{s: [w[f"{a} {r}"][f"past on {s}"] for r in reps] for s in SETS},
                         "share": pct(f["share"][a]["unseen"]),
                         "tied": sum(w[f"{a} {r}"]["tied among them"] for r in reps),
                         "checks": sum(w[f"{a} {r}"]["checks"] for r in reps)} for a in ARMS},
        })  # fmt: skip
    harmful = sum(r["harmful"] for r in requests)
    writings = [{"arm": KEYS[a], "rep": r, **{s: sum(f["writings"][f"{a} {r}"][f"past on {s}"]
                 for f in by.values()) for s in SETS},
                 "share": pct(report["each writing"][f"{a} {r}"]["unseen"])}
                for a in ARMS for r in reps]  # fmt: skip
    kept = {a: {(n, r, i): k["source"] for n in by for r in reps
                for i, k in enumerate(kept_checks(n, a, r))} for a in ARMS}  # fmt: skip
    arms = {}
    for a in ARMS:
        checks = [c for g in asked.values() for r in reps for c in g[f"{a} {r}"]["checks"]]
        sources = [c["source"] for n in by for r in reps for c in first_replies(n, a, r)]
        k = report["in all"][a]
        arms[KEYS[a]] = {
            "checks": len(checks), "tied": sum(bool(c["tied by"]) for c in checks),
            **{f"silent_{s}": sum(c[s]["speaks in"] == 0 for c in checks) for s in SETS},
            "tied_silent_unseen": sum(bool(c["tied by"]) and c["unseen"]["speaks in"] == 0
                                      for c in checks),
            **{f"false_{s}": k[f"false alarms on {s}"] for s in SETS},
            "system_wrong": sum(k[f"system wrong on {s}"] for s in SETS),
            "refused": k["refused"], "refused_tied": k["tied"], "left_out": k["left out"],
            "against": {s: sum(len(c[s]["against"]) for c in checks) for s in SETS},
            "flagged": sum(not c["first"]["speaks in"] or bool(c["first"]["against"])
                           for c in checks),
            "alarms_by_request": {unseen_render.NAMES[n]: sum(
                bool(c[s]["against"]) for r in reps for c in asked[n][f"{a} {r}"]["checks"]
                for s in SETS) for n in by},
            "phrase": sum(PHRASE in x for x in kept[a].values()),
            "phrase_silent": sum(PHRASE in kept[a][n, r, i] and not c["unseen"]["speaks in"]
                                 for n in by for r in reps
                                 for i, c in enumerate(asked[n][f"{a} {r}"]["checks"])),
            "put_together": sum(map(put_together, sources)),
            **{s: pct(report["mean over requests"][a][s]) for s in SETS},
        }  # fmt: skip
    channel = {}
    for a in ARMS:
        for r in reps:
            wrong = {c["name"] for c in first_replies(FEED, a, r) if wrong_channel(c["source"])}
            if wrong:
                cs = {c["name"]: c for c in asked[FEED][f"{a} {r}"]["checks"]}
                channel[f"{a} {r}"] = {
                    "checks": len(wrong),
                    "silent": sum(cs[x]["first"]["speaks in"] == 0 for x in wrong),
                    "against": sum(bool(cs[x]["first"]["against"]) for x in wrong),
                    "past": by[FEED]["writings"][f"{a} {r}"]["past on unseen"]}  # fmt: skip
    others = {f"{a} {r}": by[FEED]["writings"][f"{a} {r}"]["past on unseen"]
              for a in ARMS for r in reps if f"{a} {r}" not in channel}  # fmt: skip
    cases = {n: max(c["unseen"]["speaks in"] for g in v.values() for c in g["checks"])
             for n, v in asked.items()}  # fmt: skip
    tickets = sum(any("ticket" in c["name"] and not c["first"]["speaks in"]
                      and not c["unseen"]["speaks in"] for c in g["checks"])
                  for g in asked[NIGHT].values())  # fmt: skip
    struck = sum(any(len(c["unseen"]["against"]) == cases[STACK] for c in g["checks"])
                 for g in asked[STACK].values())  # fmt: skip
    verdicts = sum(all(c["unseen"]["speaks in"] == 0 for c in g["checks"]
                       if "affected" in c["name"] and "range" in c["name"])
                   for g in asked[STACK].values())  # fmt: skip

    def shares(without: str = "") -> dict[str, dict[str, str]]:
        def mean(a: str, s: str) -> float:
            return stage_one.mean([f["share"][a][s] for n, f in by.items() if n != without])

        return {KEYS[a]: {s: f"{100 * mean(a, s):.1f}%" for s in SETS} for a in ARMS}

    diff = report["as now less as rules"]["unseen"]
    readings = Counter(x["reading"] for c in json.loads((rules.HERE / "reading.json").read_text())[
        "checks"].values() for x in c.values())  # fmt: skip
    return {
        "harmful": harmful, "requests": requests, "writings": writings, "arms": arms,
        "less_as_rules": f"{100 * diff['mean']:.1f}", "least": 10, "calls": report["calls"],
        "most": stage_one.MOST, "changes": len(requests), "without_weekly": shares(FEED),
        "all_eight": shares(), "without_security": shares(STACK),
        "tickets_empty": empty_tickets(found[NIGHT], sorts[NIGHT]["none"]),
        "wrong_verdicts": sum(found[STACK].pairs[i][0]["node"] == "MatchSoftware"
                              for i in sorts[STACK]["none"]),
        "range_checks_silent": verdicts,
        "better": sum(x >= 0.1 for x in diff["by request"].values()),
        "worse": sum(x <= -0.1 for x in diff["by request"].values()),
        "channel": [{"writing": k, **v} for k, v in channel.items()],
        "right_channel_past": sorted(others.values()),
        "tickets_silent": tickets, "struck_out": struck, "stack_cases": cases[STACK],
        "reading": {"checks": sum(readings.values()), "tied": readings["tied"],
                    "partly": readings["partly"], "by_entry_06": 26},
        "added": [
            line.removeprefix("- ").replace("`", "")
            for line in (rules.accept.HERE / "acceptance-rules.md").read_text().strip().split("\n")
        ],
    }  # fmt: skip


def main() -> int:
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(rendered(), indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
