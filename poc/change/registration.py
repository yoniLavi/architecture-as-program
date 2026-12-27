"""What the registered run fixes, and the run (measure-change-review 5.2, 6; design C1 to C4).

    uv run --group poc python -m poc.change.registration draft     # writes it, not approved
    uv run --group poc python -m poc.change.registration alter     # no model; minutes a request
    uv run --group poc python -m poc.change.registration judge     # the readings
    uv run --group poc python -m poc.change.registration prove     # no model; at most three each
    uv run --group poc python -m poc.change.registration report

Every step but the first is refused unless the registration is committed as it stands, approved by
the author and named by an open notebook entry, and the tree is the one it was made on. Each line
that is kept names the registration's commit and carries a digest of itself, and is checked before
it is read."""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from .. import authoring_registration as guards
from .. import experiment as e
from .. import observe as o
from ..architect import cost_model
from ..architect.architect import sha256
from ..llm import ClaudeCLIBackend
from ..polite import lower_priority
from ..records import RecordRefused, digest
from . import belief, defects, judge, measured, mistakes, registered

REGISTRATION = "poc/change/registration.json"
RUNS = "poc/change/runs"
EXCEPTED = (RUNS, REGISTRATION)
Refused = e.Refused
PRIORS = {"stated": cost_model.PRIORS["primary"], "other": cost_model.PRIORS["sensitivity"]}
CLAIMED = ("S1", "S2", "S4")

OUTCOMES = {
    "S1": {
        "label": "harmful mistakes that nothing stops: no contract of the graph in a run, and no "
        "acceptance check",
        "unit": "harmful mistakes not stopped / harmful mistakes, for each request, then the mean "
        "over requests that have any",
        "kind": "the primary outcome: an estimate and a belief, before and after",
    },
    "S2": {
        "label": "harmful mistakes that the graph's contracts do not stop in a run",
        "unit": "as S1",
        "kind": "an estimate and a belief, before and after",
    },
    "S3": {
        "label": "harmful mistakes that an acceptance check stops and no contract does, by whether "
        "a check that stops it came from the request or from a decision; one may be in both",
        "unit": "as S1",
        "kind": "an estimate, with no prediction",
    },
    "S4": {
        "label": "of the alterations that change something outside and break no acceptance check, "
        "whether or not a contract stops them, those that are harmful",
        "unit": "harmful / such alterations, for each request, then the mean over requests that "
        "have any; those out of the count for an objection to the change as built are left out",
        "kind": "an estimate and a belief, before and after",
    },
    "S5": {
        "label": "how often the two judges say the same of a pair; how often each objects to one "
        "side of a control",
        "unit": "pairs of runs, a count over all requests; controls, a count for each judge",
        "kind": "descriptive: how far S1 to S4 can be trusted",
    },
}
BY_CONSTRUCTION = (
    "S2 is never below S1",
    "S3 is S2 less S1",
    "a change that breaks its own contracts or checks is not used, so none is stopped before it is "
    "altered",
    "a mistake that no case brings out is not counted, so no share speaks of it",
    "an alteration that the import check refuses, or that only stops the run, is in no share",
)
RULE = (
    "no outcome passes or fails. Harmful is harmful to both judges; harmful to either is the other "
    "end of the range, and the two are given together. Each belief is given before and after, "
    "under both priors; where the medians end more than 0.1 apart, the answer is said to be the "
    "prior's. The requests' own shares are always given beside the mean"
)
COUNTS_ON = tuple({"path": p} for p in (
    "refused by the import check", "only stops the run", "changes nothing outside",
    "breaks no check", "breaks a check", "a contract stops it", "no contract stops it",
    "a check from a decision stops it", "harmful to both", "harmful to one", "harmless to both",
    "a control passed", "a control objected to", "a proof refuses it", "a proof still holds",
))  # fmt: skip


class Session(guards.Run):
    """A session of this run: its lines are stamped, and the tree looked at again for each."""

    RUNS = RUNS
    EXCEPTED = EXCEPTED

    def stamp(self, row: Mapping[str, Any]) -> dict[str, Any]:
        self.before_trial()
        made = {**row, "registration_commit": self.registration_commit, "head": self.head,
                "cli": self.cli}  # fmt: skip
        return {**made, "sha256": digest(made)}

    def whole(self) -> None:
        """Every kept line is one that this run wrote."""
        for path in sorted((self.root / RUNS).rglob("*.jsonl")):
            check_lines(path, self.registration_commit)


def check_lines(path: Path, commit: str) -> None:
    for i, row in enumerate(measured._lines(path), 1):
        if row.get("sha256") != digest(row):
            raise RecordRefused(f"{path}, line {i}: its digest is not of what it holds")
        if row.get("registration_commit") != commit:
            raise RecordRefused(f"{path}, line {i}: made under another registration")


def fixed(root: Path = o.REPO) -> dict[str, Any]:
    """The tree holds the requests, edits, bodies, cases and checks, and all that reads them."""
    return {
        "tree_sha256": e.tree_digest(root, EXCEPTED),
        "judge_prompt_sha256": sha256(judge.PROMPT.read_text()),
        "toolchain": e.toolchain(root),
    }


def design() -> dict[str, Any]:
    """The registration, whole but for the author's approval."""
    became = {n: registered.outcome(registered.HERE / n)
              for n in registered.taken(registered.checked(None))}  # fmt: skip
    stand = [n for n, x in became.items() if x == "stands"]
    return json.loads(json.dumps({
        "approved": False,
        "requests": became,
        "models": measured.JUDGES,
        "cap": mistakes.CAP,
        "controls": judge.CONTROLS,
        "proofs": mistakes.PROOFS,
        "most_readings": len(stand) * (mistakes.CAP + judge.CONTROLS) * len(measured.JUDGES),
        "primary": "S1",
        "outcomes": OUTCOMES,
        "claims": {"little": f"the mean is under {belief.LITTLE}",
                   "much": f"the mean is over {belief.MUCH}"},
        "priors": PRIORS,
        "rule": RULE,
        "by_construction": BY_CONSTRUCTION,
        "counts_on": COUNTS_ON,
        "fixed": fixed(),
    }))  # fmt: skip


def reached() -> dict[str, Any]:
    """What the pilot reached, by the names that the registration counts on."""
    names = {
        defects.GATE: "refused by the import check", defects.LOUD: "only stops the run",
        defects.LATENT: "changes nothing outside", defects.UNASKED: "breaks no check",
        defects.HARM: "breaks a check",
    }  # fmt: skip
    rows: Counter[str] = Counter()
    at = measured.PILOT
    for path in sorted(at.glob("*/alterations.jsonl")):
        known = json.loads((measured.trial.HERE / path.parent.name / "checks.json").read_text())
        source = {c["name"]: c["source_of"].split()[0] for c in known["kept"]}
        for r in measured._lines(path):
            rows[names.get(r["why"], r["why"])] += 1
            if r["why"] in mistakes.SILENT:
                rows[("a" if r["contracts"] else "no") + " contract stops it"] += 1
                for s in {source[c] for c in r["checks"]}:
                    rows[f"a check from {'the request' if s == 'request' else 'a decision'} "
                         "stops it"] += 1  # fmt: skip
        for r in measured._lines(path.with_name("proofs.jsonl")):
            rows["a proof refuses it" if r["refused"] else "a proof still holds"] += 1
    pairs: dict[tuple, list[str]] = {}
    for r in measured._lines(at / "readings.jsonl"):
        if r["control"]:
            hit = r["fate"] == judge.CONTROL_OBJECTED
            rows["a control objected to" if hit else "a control passed"] += 1
        else:
            pairs.setdefault((r["request"], r["key"]), []).append(r["fate"])
    for said in pairs.values():
        n = said.count(mistakes.HARMFUL)
        rows[("harmless to both", "harmful to one", "harmful to both")[n]] += 1
    return {"rows": dict(sorted(rows.items()))}


def ready(
    root: Path = o.REPO, *, current: Callable[[], dict] = fixed,
    pilot: Callable[[], dict] = reached, wanted: Callable[[], dict] = design,
) -> Session:  # fmt: skip
    got = guards.ready(root, current=current, pilot=pilot, at=REGISTRATION, wanted=wanted,
                       kind=Session)  # fmt: skip
    assert isinstance(got, Session)
    got.whole()
    return got


def beliefs(by_request: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """Each share that is believed something of, at both ends of harm and under both priors."""
    out: dict[str, Any] = {}
    for harm in ("both", "either"):
        for k in CLAIMED:
            counts = [tuple(f[harm]["counts"][k]) for f in by_request.values()]
            found = {name: {"before": belief.said(belief.before(prior=p)),
                            "after": belief.said(belief.after(counts, prior=p))}
                     for name, p in PRIORS.items()}  # fmt: skip
            gap = abs(found["stated"]["after"]["median"] - found["other"]["after"]["median"])
            out[f"{k}, harmful to {harm}"] = {**found, "counts": counts, "gap": round(gap, 3),
                                              "the priors agree": gap <= 0.1}  # fmt: skip
    return out


# ── The steps ────────────────────────────────────────────────────────


def changes(names: Sequence[str]) -> list[measured.Change]:
    """The changes that stand, from their records. No model is asked."""
    todo = registered.taken(registered.checked(None))
    out = []
    for n in names:
        system, row = todo[n]
        w = registered.making(n, system, row["request"], measured._Nobody(), None, lambda _: None)
        if not (w.architect() and w.developer() and w.judge()):
            raise Refused(f"{n} stood when it was registered, and does not now")
        out.append(measured.Change(n, row["request"], w.held))
    return out


def as_text(got: Mapping[str, Any]) -> str:
    out = [measured.as_text(got, "What gets past: the registered run"),
           "What is believed of requests like these, before and after:\n",
           "| | Before | After | Under a quarter | Over a half | The other prior |",
           "|---|---|---|---|---|---|"]  # fmt: skip

    def of(x: Mapping[str, Any]) -> str:
        lo, hi = x["interval_90"]
        return f"{x['median']:.0%} ({lo:.0%} to {hi:.0%})"

    for k, x in got["beliefs"].items():
        a, b = x["stated"]["before"], x["stated"]["after"]
        apart = "" if x["the priors agree"] else ", apart"
        out.append(f"| {k} | {of(a)} | {of(b)} | {b['little']:.2f} | {b['much']:.2f} | "
                   f"{of(x['other']['after'])}{apart} |")  # fmt: skip
    return "\n".join(out) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("draft", "alter", "judge", "prove", "report"))
    step = parser.parse_args(argv).step
    lower_priority(background=False)
    t0 = time.monotonic()

    def log(text: str) -> None:
        print(f"[{time.monotonic() - t0:6.0f}s] {text}", file=sys.stderr, flush=True)

    if step == "draft":
        (o.REPO / REGISTRATION).write_text(json.dumps(design(), indent=1) + "\n")
        return 0
    try:
        session = ready()
    except Refused as why:
        print(f"refused: {why}", file=sys.stderr)
        return e.EXIT_REFUSED
    at, built = o.REPO / RUNS, session.var
    held = changes([n for n, x in session.registered["requests"].items() if x == "stands"])
    log(f"{len(held)} changes read")
    if step == "alter":
        measured.alter(held, at, built, mistakes.CAP, log, session.stamp)
    elif step == "prove":
        for c in held:
            mistakes.proofs(c.held, c.name, measured.kept_rows(c, at, mistakes.CAP),
                            at / c.name / "proofs.jsonl", built / c.name / "proof",
                            lambda s, n=c.name: log(f"{n}: {s}"), session.stamp)  # fmt: skip
    elif step == "judge":
        todo = [x for c in held for x in measured.pairs(c, at, mistakes.CAP)]
        windows: dict = {}
        return bool(measured.ask(
            todo, at / "readings.jsonl", session.registered["most_readings"],
            lambda m: ClaudeCLIBackend(model=m, windows=windows, timeout=600),
            log=log, stamp=session.stamp))  # fmt: skip
    else:
        got = measured.results(held, at, at / "readings.jsonl", mistakes.CAP)
        got = {"registration_commit": session.registration_commit, **got,
               "beliefs": beliefs(got["by request"])}  # fmt: skip
        measured.trial._write(at / "report.json", json.dumps(got, indent=1) + "\n")
        measured.trial._write(at / "report.md", as_text(got))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
