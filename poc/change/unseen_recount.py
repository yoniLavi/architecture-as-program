"""T1 to T3 of the run on unseen cases again, from the raw lines (check-on-unseen-cases 5.2).

    python poc/change/unseen_recount.py     # says where the report differs, or that it agrees

It imports nothing of the harness on purpose: a fault there would otherwise be repeated here."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

JUDGES = ("claude-opus-5-6", "claude-sonnet-5-6")
ONCE, EVERY = "each effect once", "every alteration"


def lines(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines()]


def recount(at: Path) -> dict[str, dict]:
    """For each request, by who calls it harmful and how it is counted: harmful, T1, T2, T3."""
    readings, out = lines(at / "unseen-runs" / "readings.jsonl"), {}
    for path in sorted((at / "unseen-runs").glob("*/alterations.jsonl")):
        name = path.parent.name
        old = {r["index"]: r for r in lines(at / "runs" / name / "alterations.jsonl")}
        said: dict[int, dict[str, str]] = {}
        for r in readings:
            if r["request"] == name and not r["control"]:
                for i in r["stands_for"]:
                    said.setdefault(i, {})[r["model"]] = r["fate"]
        out[name] = {}
        for harm in ("both", "either"):
            every, once = [], {}
            for r in lines(path):
                fates = [said.get(r["index"], {}).get(m) for m in JUDGES]
                if not set(fates) <= {"harmful", "harmless"}:
                    continue
                if fates.count("harmful") < (2 if harm == "both" else 1):
                    continue
                o = old[r["index"]]
                stopped = bool(o.get("checks") or o.get("contracts") or o.get("stops"))
                seen = (stopped, bool(r["contracts"]), not o["cases"])
                every.append(seen)
                acts = re.sub(r"AUD-\d+", "", json.dumps(o.get("acts", {}), sort_keys=True))
                once[acts, json.dumps(r["acts"], sort_keys=True), seen] = seen
            for how, xs in ((ONCE, list(once.values())), (EVERY, every)):
                past = [x for x in xs if not x[0]]
                used, never = sum(x[1] for x in past), sum(x[2] for x in past)
                out[name][harm, how] = [len(xs), len(past), used, never]
    return out


def differs(at: Path) -> list[str]:
    report = json.loads((at / "unseen-runs" / "report.json").read_text())["by request"]
    counted, wrong = recount(at), []
    for name in sorted({*report, *counted}):
        for harm in ("both", "either"):
            for how in (ONCE, EVERY):
                x = report[name][harm][how]
                was = [x["harmful"], *(x["counts"][t][1] for t in ("T1", "T2", "T3"))]
                now = counted[name][harm, how]
                if was != now:
                    wrong.append(f"{name}, {harm}, {how}: the report has {was}, the recount {now}")
    return wrong


if __name__ == "__main__":
    found = differs(Path(__file__).resolve().parent)
    print("\n".join(found) or "the recount agrees")
    sys.exit(bool(found))
