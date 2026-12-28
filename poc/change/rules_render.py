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


def past_all(name: str, asked: Mapping[str, Any]) -> int:
    """The mistakes that get past every writing under both instructions, on the unseen cases."""
    found = unseen_render.Request(name, unseen_render._lines(unseen_render.RUNS / "readings.jsonl"))
    stops = {i for g in asked.values() for c in g["checks"] for i in c["unseen"]["stops"]}
    left = 0
    for of in found.effects({HARMFUL}).values():
        row = found.pairs[of[0]][1]
        left += not (of[0] in stops or row.get("contracts") or row.get("stops"))
    return left


def rendered() -> dict[str, Any]:
    report = json.loads(stage_one.REPORT.read_text())
    if report != json.loads(json.dumps(stage_one.report())):
        raise ValueError("stage-one.json was not worked out from these records")
    by = report["by request"]
    asked = {n: json.loads((stage_one.ASKED / f"{n}.json").read_text()) for n in by}
    reps = stage_one.REPS
    requests = []
    for n, f in by.items():
        w = f["writings"]
        requests.append({
            "name": unseen_render.NAMES[n], "harmful": f["harmful"],
            "past_all": past_all(n, asked[n]),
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
    without = {KEYS[a]: pct(stage_one.mean([f["share"][a]["unseen"] for n, f in by.items()
                                            if n != FEED])) for a in ARMS}  # fmt: skip
    diff = report["as now less as rules"]["unseen"]
    readings = Counter(x["reading"] for c in json.loads((rules.HERE / "reading.json").read_text())[
        "checks"].values() for x in c.values())  # fmt: skip
    return {
        "harmful": harmful, "requests": requests, "writings": writings, "arms": arms,
        "less_as_rules": f"{100 * diff['mean']:.1f}", "least": 10, "calls": report["calls"],
        "most": stage_one.MOST, "changes": len(requests), "without_weekly": without,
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
