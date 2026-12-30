"""Notebook entry 11's figures, from committed records (shorten-lists-by-two-statements 3.1).

python -m poc.others.moves_render     # → dist/shorter-lists.json; no model, no workflow is read
"""

from __future__ import annotations

import json
from typing import Any

from .render import _pairs, _shares
from .sample import RECORDS, ROOT, write

OUT = ROOT / "dist" / "shorter-lists.json"
RAN = ("same", "fails", "differs by itself")  # the verdicts where fields were changed
BUILT = "both, as our language can say it"
NAMES = {
    "nothing new": "nothing new",
    "promises": "entry 10's promises",
    "what a step uses, without the promises": "what a step uses, without the promises",
    "what a step uses, with the promises": "what a step uses, with the promises",
    "what was answered, with the promises": "what was answered, with the promises",
    "both, with the promises": "both, with the promises",
    "both, with what our language can say": BUILT,
    "both, but for a model's answer": "both, but for what a model answered",
}
# Our own destinations, in words.
OURS = {
    ("DBHandle", "audit"): "the audit log",
    ("DBHandle", "billing"): "the billing records",
    ("EventEmitter", "support-queue"): "the queue for the support staff",
    ("ResponseChannel", "agent-session"): "a member of the support staff",
    ("ResponseChannel", "user-session"): "the customer",
    ("HTTPClient", ""): "the web",
    ("Notifier", "digest"): "the digest's readers",
    ("StateHandle", "seen"): "the store of what was seen",
}


def rendered() -> dict[str, Any]:
    got = json.loads((RECORDS / "moves.json").read_text())
    trial = json.loads((RECORDS / "trial-moves.json").read_text())
    settings = json.loads((RECORDS / "trial-settings.json").read_text())
    ours = json.loads((RECORDS / "moves-ours.json").read_text())["destinations"]
    ways = {name: got["ways"][way] for way, name in NAMES.items()}
    built, promised = ways[BUILT], ways["entry 10's promises"]
    said = got["what a step uses"]["said"], got["what was answered"]["said"]
    fewer = promised["entries on lists"] - built["entries on lists"]
    made = got["made-up bodies"]
    models = got["answers of a model"]
    # One workflow whose steps are mostly model steps gives a large part of the gain.
    off = sorted(
        (
            (
                sum(r["listed"]["promises"])
                - sum(r["listed"]["both, with what our language can say"]),
                r,
            )
            for r in got["rows"]
        ),
        key=lambda x: -x[0],
    )
    most, where = off[0]
    # A row of the trial holds the versions of a case that came out alike.
    cases = {(r["kind"], r["case"]) for r in trial["rows"]}
    changed = {(r["kind"], r["case"]) for r in trial["rows"] if r["uses"] in RAN}
    return {
        "workflows": got["workflows"],
        "steps": got["steps"],
        "ways": _pairs(_shares(ways)),
        "said": {"uses": said[0], "answered": said[1], "by a model": models,
                 "by a service": said[1] - models, "together": said[0] + models,
                 "workflows with an answer": got["workflows with an answer"]},
        "entries": {"fewer than with the promises": fewer,
                    "statements for each": round((said[0] + models) / fewer, 1),
                    "from one workflow": most, "its steps": where["steps"]},
        "lists made longer": got["lists made longer"],
        "why not, what it uses": _pairs({k: v for k, v in got["what a step uses"].items()
                                         if k != "said"}),
        "why not, what was answered": _pairs({k: v for k, v in got["what was answered"].items()
                                              if k != "said"}),
        "still listed": _pairs(got["steps still on some list"]),
        "made-up bodies": _pairs({
            way: {k: made[f"{way}: {k}"] for k in ("runs", "reached", "stopped", "differs")}
            for way in ("both held", "uses not held", "answers not held")}),
        "one step too short": {k: made[f"a listed step left out: {k}"] for k in ("tried", "seen")},
        "trial": {"cases": len(cases), "changed": len(changed), "settings": settings["settings"],
                  "steps": sum(settings["uses"].values()), "failed": settings["uses"]["fails"]},
        "yardstick": {"workflows": got["workflows"] // 2, "median": "65%"},
        "ours": [[OURS[tuple(r["to"])], r["nodes"], *r["listed"].values(),
                  " and ".join(r["left"]) or "none"] for r in ours],
        "ours rest on an answer": sum(r["rests on an answer"] for r in ours),
    }  # fmt: skip


def main() -> None:
    write(OUT, rendered(), indent=1)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
