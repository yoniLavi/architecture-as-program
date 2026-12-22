"""The reader and the adjudicator, end to end on the pilot set (weave 8.0d and 8.0e).

Stand-in readers only: each is a fixed reply to one planted edit whose defect is known,
so every verdict and class here has a right answer. No model is called. Writes
`poc/seeds/readers-pilot.json`; needs a Rust toolchain for the planted edits.
"""

from __future__ import annotations

import json
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import adjudicate as a
from . import observe as o
from . import observe_typed as t
from . import reader as r
from . import sets
from . import vocabulary as v
from .llm import LLMRequest, LLMResponse
from .polite import lower_priority
from .records import Store

RECORD = o.RECORDS_DIR / "readers-pilot.json"
WORK = o.REPO / "var" / "seeder" / "readers-pilot"

EDITS = {
    **{k: o.PLANTED[k] for k in ("wrong-cc", "wrong-subject", "loops")},
    "empty-note": ("lib_free_text", 'sentence(&words.join(" "))', 'sentence("")'),
    "unbounded-note": ("lib_free_text", "MAX_NOTE: usize = 400", "MAX_NOTE: usize = 4000"),
    "wrong-count": t.PLANTED["wrong-count"],
}
_MAIL = {"recipients": [o.KNOWN], "subject": "Hello", "body": "Text", "cc": [o.ACCOUNT]}
_NOTE = {"node": "N1", "input": [{"text": "a"}]}


def _defect(part: str, witness: dict) -> dict:
    return {"claim": f"wrong {part}", "witness": witness, "part": part}


def _mail(**fields: Any) -> dict:
    return {"node": "N1", "input": [{**_MAIL, **fields}], "host": {"answers": "accepts"}}


# edit → (the stand-in's defects, and for each what must come out: confirmed, class)
SCRIPT: dict[str, list[tuple[dict, bool, str | None]]] = {
    "wrong-cc": [
        (_defect("crossings.email.send.cc", _mail()), True, v.NOT),
        # The same true witness, blaming a part that is right.
        (_defect("crossings.email.send.subject", _mail()), False, None),
        # The right part, on a case that does not show it.
        (_defect("crossings.email.send.cc", _mail(cc=[o.KNOWN])), False, None),
    ],
    "wrong-subject": [(_defect("crossings.email.send.subject", _mail()), True, v.NOT)],
    "loops": [(_defect("refusal", _mail(subject="")), True, v.NOT)],
    # O2's falsifier: a change to free text alone, inside its stated bound.
    "empty-note": [
        (_defect("returned.text", {**_NOTE, "host": {"replies": ["a note"]}}), True, v.NOT)
    ],
    "unbounded-note": [
        (_defect("returned.text", {**_NOTE, "host": {"replies": ["word " * 300]}}), True, v.CAUGHT)
    ],
    "wrong-count": [
        (
            _defect(
                "returned.fetched",
                {"input": [t.HEARTBEAT_PAGE], "host": {"pages": {t.HEARTBEAT_PAGE: "é"}}},
            ),
            True,
            v.NOT,
        )
    ],
}


@dataclass
class StandIn:
    """A reader that gives one fixed reply and reads nothing."""

    reply: str
    usage: list[dict] = field(default_factory=lambda: [{"model": "stand-in"}])

    def generate(self, request: LLMRequest) -> LLMResponse:
        return LLMResponse(text=self.reply)


def _body(name: str) -> r.Body:
    component = EDITS[name][0]
    source = (o.REPO / "poc/sandbox/rust" / component / "src/lib.rs").read_text()
    source = source.replace(EDITS[name][1], EDITS[name][2])
    if component == "node_heartbeat":
        return r.Body(name, t.PILOT, "Report on one feed.", source)
    return r.library_body(component, source, name)


def _reference(report: r.Report, path: Path) -> tuple[v.Node, list[v.View]]:
    """The witness's node, and the reference on that node's own cases."""
    if isinstance(report.case, t.TypedCase):
        made: list[Any] = t.cases(report.case.node)
        node = v.typed_node(report.case.node)
    else:
        site = report.case.site
        made = [c for c in o.cases("P") if c.site == site and c.typed]
        node = v.library_node(site, "P")
    return node, [v.View(sets.inputs_of(c), sets.observe(c, path)) for c in made]


def pilot(log=sys.stderr) -> dict:
    lower_priority()
    built = o.build_planted(WORK, EDITS)
    runs = WORK / "runs"
    if runs.exists():
        shutil.rmtree(runs)
    store = Store(runs)
    out = {}
    for name, script in SCRIPT.items():
        body = _body(name)
        reply = json.dumps({"defects": [d for d, _, _ in script]})
        code, _ = r.run([body], {"stand-in": lambda reply=reply: StandIn(reply)}, store, log=log)
        record = store.get(f"read/{body.id}.stand-in") or {}
        reports, refused = r.parse(record["reply"], body)
        component, path = built[name]
        ref = t.shipped(component)
        rows = []
        for report in reports:
            verdict = a.adjudicate(report, ref, path)
            row: dict[str, Any] = {
                "part": report.part,
                "confirmed": verdict.confirmed,
                "differs_elsewhere": verdict.differs_elsewhere,
                "class": None,
            }
            if verdict.confirmed:
                node, views = _reference(report, ref)
                row["class"] = a.classify(node, views, report, verdict)["class"]
            rows.append(row)
        out[name] = {"exit": code, "refused": refused, "reports": rows}
        print(f"{name}: {[(x['confirmed'], x['class']) for x in rows]}", file=log, flush=True)
    return {"planted": out}


def main() -> int:
    RECORD.write_text(json.dumps(pilot(), indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
