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
from ..architect.abstract import parse_json_object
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
PILOT_CAP = 20
CLAIMED = ("S1", "S2", "S4")

OUTCOMES = {
    "S1": {
        "label": "harmful mistakes that nothing stops: no contract of the graph in a run, and no "
        "acceptance check. Of changes that passed their own contracts and checks, and of mistakes "
        "whose run ends in every case",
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
        "unit": "pairs of runs that both judges answered on, a count over all requests; controls, "
        "a count for each judge",
        "kind": "descriptive. A control differs only in the wording of the stand-in's replies, so "
        "its rate is the least a judge's false alarms can be, and not how often a harmless "
        "difference in what is said is called harmful",
    },
}
BESIDE = {
    "requests": "each of the twelve and what became of it; of its acceptance checks, at first and "
    "in the end, how many could not be used, how many the clean change broke, how many were mended "
    "or dropped, and how many are kept; of its own cases, how many are used; and in how many "
    "of all its cases the change shows",
    "refused by the import check": "alterations, a count for each request",
    "only stops the run": "alterations that differ outside only in cases they stop, a count",
    "stops the run in some case": "alterations that differ silently in one case and stop another, "
    "a count: such a mistake is told of, so it is in no share",
    "left out": "alterations for which a judge objects to the change as built or gives no answer "
    "that can be read, a count, with the judge's words",
    "no harmful mistake": "requests by name, in no mean of S1 to S3",
    "each judge alone": "S1 and S2 with harm as that judge sees it",
    "proofs": "altered cores drawn from the mistakes that count, whether or not harmful: how many "
    "the proof made for the right body refuses, a count",
}
LIMITS = (
    "the mistakes are small and made by a tool, and are no sample of the ones developers make",
    "the judges are models, and one is the model that wrote the changes: two that agree may be "
    "wrong together",
    "harm and stops are found on the same cases, and the author of the acceptance checks is shown "
    "them while the author of the contracts is not: the checks have the advantage, and in use, "
    "on cases that nobody wrote, more would get past",
    "an instruction that a prompt lost is mostly brought out by no case, since the stand-in "
    "follows none. Where a function answers a change's own questions it knows them by words of "
    "their instructions, so there the loss of such a word shows, and may show "
    "as more than it would be",
    "how much of a change its cases bring out differs. 'Reply in the customer's language' shows in "
    "one case of 18, of refused messages: the stand-in quotes the question and writes in no "
    "language, and the cases in which the model fails are set aside. For 'log questions' the "
    "function says that the passages answer the question once in 26 times. Mistakes in what is "
    "seldom reached are seldom seen, and are in no share",
    "a question that a change adds is answered by rules of plain words, written for that change by "
    "a model: a mistake that only a good model's answer would bring out is not seen",
    "where a component written for a change asks a model, the cases in which the model fails are "
    "set aside",
    "alterations with the same effect are judged once and each counted, so the intervals are "
    "somewhat too narrow; and a change with no harmful mistake is in no mean, so fewer requests "
    "than stand may count",
    "to stand is to pass one's own contracts and checks, and is not to be right",
    "a stop is on the judging cases, as in a test before release",
    "two small systems",
)
BY_CONSTRUCTION = (
    "the shares are of changes that passed: a change whose contracts or checks condemn it is out, "
    "and a check that a clean change breaks may be mended or dropped by a reader who sees its runs",
    "S2 is never below S1",
    "S3 is S2 less S1",
    "a mistake that no case brings out is not counted, so no share speaks of it",
    "an alteration that the import check refuses, or that stops the run in any case, is in no "
    "share",
)
# What the making of the changes went through before this was drafted. No alteration of a change
# that is in the run had been run.
BEFORE = (
    "a change that its own checks or the build refused was sent back once, by the author's choice "
    "after the first five were seen (design C9)",
    "the cases and checks of the five changes made by then were written again under mended "
    "instructions, after some had failed for a fault of ours; what was replaced is in `voided/`",
    "one change passed the new checks though an old one had caught a real fault: it is counted as "
    "wrong at first (`known.json`). A second old check that it broke is left out, since its case "
    "stores what the system never would",
    "the checks written before the stand-in could answer a change's new questions were written "
    "again. 'Log questions' had been condemned by two checks and now stands at first. One was the "
    "stand-in's doing. The other still fails: its case orders a word that the code never offered, "
    "which was judged to be the case's fault after the outcome was seen (design C10)",
    "two reviews of the first draft found that our harness had refused checks for using names of "
    "ours that their author was not told of. The authors' last replies were read again with "
    "nothing written anew, and broken checks were judged again by a reader who is now "
    "shown what the model was given. One change that had stood was condemned so, sent "
    "back, and is out (design C11)",
    "'out of hours notice' stands by its checks, though its code gives every night's ticket the "
    "same id, against its decision 4. A reviewer found it; the check for it looks where no id is, "
    "though the event that the checks are shown holds it. It is left in, "
    "since the rule and not a reading of the code says what stands; a judge may object to it as "
    "built, and such pairs are counted apart",
    "a reviewer of the second draft found that 'reply in the customer's language' did the same as "
    "the system before it in all its 19 cases. They were written before the stand-in could answer "
    "a new question, and ordered answers in a form that was no longer followed. Its cases and "
    "checks were written again once, by the author's choice, and a change that shows in no case "
    "is now not in the run (design C11)",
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
    "a check from a decision stops it", "a check from the request stops it",
    "harmful to both", "harmful to one", "harmless to both",
    "a case of the change's own is judged",
    "a control passed", "a control objected to", "a proof refuses it", "a proof still holds",
))  # fmt: skip


# Paths that no real judge has taken. They are tested with stand-ins.
ONLY_STAND_INS = ("an answer that cannot be read",
                  "an answer sent back for repair")  # fmt: skip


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
    became = {n: registered.ending(n) for n in registered.taken(registered.checked(None))}
    stand = [n for n, x in became.items() if x["in the end"] == registered.STANDS]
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
        "claims": {
            "little": f"the mean over requests is under {belief.LITTLE}. At three of four stopped, "
            "reading no code still leaves some harm in most changes with several mistakes, so no "
            "higher share would deserve the word; and a run of this size can tell it from a half",
            "much": f"the mean over requests is over {belief.MUCH}: in an average request, more "
            "gets past than is stopped",
        },
        "priors": {
            "stated": {**PRIORS["stated"], "because": "nothing measured before says what the share "
                       "is: a mean anywhere, 90% between 10% and 90%. The pilot is left out, since "
                       "its three requests settled the prompts"},
            "other": {**PRIORS["other"], "because": "wider still, to show what the first adds"},
        },
        "beside": BESIDE,
        "what a run of this size can tell": [
            r for n in range(6, len(stand) + 1) for r in belief.told(n)],
        "before this": BEFORE,
        "limits": LIMITS,
        "only_stand_ins_reached": ONLY_STAND_INS,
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
        silent = 0
        for r in measured._lines(path):
            if silent == PILOT_CAP:
                break  # what was run past it was put to no judge
            silent += r["why"] in mistakes.SILENT
            rows[names.get(r["why"], r["why"])] += 1
            if mistakes.counted(r):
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
        found = mistakes.together(said)
        rows[{mistakes.HARMFUL: "harmful to both", mistakes.HARMLESS: "harmless to both",
              "disputed": "harmful to one"}.get(found, found)] += 1  # fmt: skip
    fallen = at / "cases"
    own = own_cases(registered.HERE / measured.FALLEN)
    kept = measured._lines(fallen / measured.FALLEN / "alterations.jsonl")
    shown = {r["index"]: own & set(r["acts"]) for r in kept if "acts" in r}
    for r in measured._lines(fallen / "readings.jsonl"):
        rows["a case of the change's own is judged"] += any(shown[i] for i in r["stands_for"])
    return {"rows": dict(sorted((k, n) for k, n in rows.items() if n))}


def own_cases(at: Path) -> set[str]:
    """The names of the cases that were written for a change."""
    path = at / "cases.json"
    found = parse_json_object(json.loads(path.read_text())["reply"])[0] if path.exists() else None
    return {x["name"] for x in (found or {}).get("cases", [])}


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
        w = registered.attempt(n, system, row["request"], measured._Nobody(), None, lambda _: None)
        if registered.ending(n)["in the end"] != registered.STANDS:
            raise Refused(f"{n} stood when it was registered, and does not now")
        out.append(measured.Change(n, row["request"], w.held))
    return out


def became(name: str) -> dict[str, Any]:
    """What became of a request, and what its checks and cases went through."""
    first = registered.HERE / name
    at = first / registered.AGAIN if (first / registered.AGAIN).exists() else first

    def read(file: str) -> dict:
        return json.loads((at / file).read_text()) if (at / file).exists() else {}

    own = own_cases(first) or own_cases(at)
    aside = set(read("clean.json").get("set_aside", ()))
    checks = [
        {
            **read("checks.json").get("counts", {}),
            "refused by us": read("checks.json").get("refused", 0),
        }
    ]
    if at != first and (first / "checks.json").exists():
        was = json.loads((first / "checks.json").read_text())
        checks.insert(0, {**was["counts"], "refused by us": was.get("refused", 0)})
    end = registered.ending(name)
    return {"outcome": end["in the end"], "at first": end["at first"],
            "checks": checks[-1], "checks at first": checks[0],
            "its own cases": len(own), "of them set aside": len(own & aside),
            "shown in": read("clean.json").get("shown in")}  # fmt: skip


def as_text(got: Mapping[str, Any]) -> str:
    stand = sum(x["outcome"] == "stands" for x in got["requests"].values())
    out = [f"# The twelve requests\n\n{stand} of {len(got['requests'])} came to a change that "
           "could be used. The rest are counted here, and in no share.\n",
           "| Request | At first | In the end | Checks kept | Broken by the clean change | Its own "
           "cases, and set aside |", "|---|---|---|---|---|---|"]  # fmt: skip
    for n, x in got["requests"].items():
        k = x["checks"]
        out.append(f"| {n} | {x['at first']} | {x['outcome']} | {k.get('kept', '')} | "
                   f"{k.get('broken by the clean change', '')} | {x['its own cases']}, "
                   f"{x['of them set aside']} |")  # fmt: skip
    out += ["\n" + measured.as_text(got, "What gets past: the registered run"),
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
    out += ["\nWherever a figure above is given, so is this:\n", *(f"- {x}" for x in LIMITS)]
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
        drafted = design()
        if not belief.told(sum(x["in the end"] == registered.STANDS
                               for x in drafted["requests"].values())):  # fmt: skip
            log("a run of this size was not simulated: `python -m poc.change.belief worth <n>`")
            return e.EXIT_REFUSED
        (o.REPO / REGISTRATION).write_text(json.dumps(drafted, indent=1) + "\n")
        return 0
    try:
        session = ready()
    except Refused as why:
        print(f"refused: {why}", file=sys.stderr)
        return e.EXIT_REFUSED
    at, built = o.REPO / RUNS, session.var
    held = changes(
        [
            n
            for n, x in session.registered["requests"].items()
            if x["in the end"] == registered.STANDS
        ]
    )
    log(f"{len(held)} changes read")
    if step != "alter":
        measured.whole(held, at, mistakes.CAP)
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
               "requests": {n: became(n) for n in session.registered["requests"]},
               "beliefs": beliefs(got["by request"])}  # fmt: skip
        measured.trial._write(at / "report.json", json.dumps(got, indent=1) + "\n")
        measured.trial._write(at / "report.md", as_text(got))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
