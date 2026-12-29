"""Notebook entry 09's figures, from committed records (try-lists-on-others-systems 5.1).

    python -m poc.others.render     # → dist/others-systems.json; no model, no workflow is read

`registered` is the run's own report by the registered code. `after` is what was worked out
afterwards (`after.py`)."""

from __future__ import annotations

import json
from typing import Any

from . import report
from .sample import RECORDS, REGISTRATION, ROOT, write

MANY = 0.85  # of the steps, from which edges lead to a destination
OUT = ROOT / "dist" / "others-systems.json"


def pct(x: float | None) -> str:
    return "none" if x is None else f"{100 * x:.0f}%"


def _shares(of: Any) -> Any:
    """Every share as a percentage. Counts, which are whole numbers, stay as they are."""
    if isinstance(of, dict):
        return {k: _shares(v) for k, v in of.items()}
    if isinstance(of, list):
        return [_shares(v) for v in of]
    return pct(of) if isinstance(of, float) else of


def _pairs(of: dict) -> list[list]:
    """In a list, since pandoc's Typst reader sorts the keys of a dictionary."""
    return [[k, v] for k, v in of.items()]


def rendered() -> dict[str, Any]:
    plan = json.loads(REGISTRATION.read_text())
    drawn = json.loads((RECORDS / "sample.json").read_text())
    index = json.loads((RECORDS / "index.json").read_text())
    after = json.loads((RECORDS / "after.json").read_text())
    got = report.report(drawn)
    after["spread"]["steps"] = {k: round(v) for k, v in after["spread"]["steps"].items()}
    ours = after["ours"]
    families = {}
    for f in dict.fromkeys(o["family"] for o in ours):
        mine = sorted(o["listed"] for o in ours if o["family"] == f)
        families[f] = {"systems": len(mine), "least": pct(mine[0]), "most": pct(mine[-1])}
    reading = got["reading"]
    done = [r for r in drawn["drawn"] if "destinations" in r]
    by_flow = [
        [d["listed"] / r["steps"] for d in r["destinations"] if d["leads"] / r["steps"] >= MANY]
        for r in done
    ]
    many = [v for of in by_flow for v in of]
    other = [r for r in drawn["drawn"] if r.get("refused") not in (None, "a loop")]
    apart = report.once([[n / r["steps"] for n in r["leads"]] for r in other])
    against = [d["listed"] - d["leads"] for r in done for d in r["destinations"]]
    after = _shares(after)
    after["other readings"] = _pairs(after.pop("other readings of the rules"))
    after["made of"] = _pairs(after.pop("what the lists are made of"))
    return {
        "registered": {
            **_shares(got),
            "sizes": _pairs(_shares(got["by size"])),
            "refused sizes": _pairs(got["refused"]["by size"]),
            "refused share": pct(1 - got["translated"] / got["eligible"]),
            "edges of": {k: pct(v) for k, v in got["led by the edges"].items()},
            "hand-written share": pct(got["hand-written steps"]["listed"]
                                      / got["hand-written steps"]["of"]),
            "refused but for a loop": pct(apart),
            "just as long": sum(v == 0 for v in against),
            "longer": sum(v > 0 for v in against),
            "never given": index["said"] - index["seen"],
            "index": {k: v for k, v in index.items() if k != "free"} | {"free": len(index["free"])},
            "how it is read": report.READINGS[reading],
        },
        "plan": {k: plan[k] for k in ("question", "ours", "outcomes", "limits", "deviations",
                                      "priors", "why these thresholds", "approval", "amendments")}
        | {"readings": _pairs(plan["how it is read, the first that is so"]),
           "wanted": plan["sample"]["wanted"], "most": plan["sample"]["most"],
           "seed": plan["sample"]["seed"], "seen": len(plan["sample"]["seen"])},
        "after": {
            **after,
            "families": families,
            "ours on any list": pct(report.median([o["on any list"] for o in ours])),
            "where many lead": {"lists": len(many),
                                "median": pct(report.once([of for of in by_flow if of])),
                                "at most half": sum(v <= 0.5 for v in many), "many": pct(MANY)},
        },
    }  # fmt: skip


def main() -> None:
    write(OUT, rendered(), indent=1)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
