"""The follow-up run: the same writers, told what was decided and shown what was answered
(measure-stated-contracts, design D9).

    python -m poc.authoring_followup pilot      # calls the models, on pilot nodes alone
    python -m poc.authoring_followup coverage   # judges the pilot; what it reached, to its record
    python -m poc.authoring_followup design     # the registration, not approved, to stdout
    python -m poc.authoring_followup check | ask | judge | report

The first run found that contracts caught little, and two reasons that were ours: a writer was
not told what a node's architect had decided, and no check was shown what a call was answered.
Both were found with the results in view, so this is a second registration, and its other side
is asked again and not taken from the first run. The guards are the first run's
(`authoring_registration.ready`), over a file and a store of its own. The two are never pooled.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from . import authoring_brief as brief
from . import authoring_judge as j
from . import authoring_nodes as nodes
from . import authoring_purposes as purposes
from . import authoring_registration as first
from . import authoring_report as rep
from . import authoring_run as run
from . import belief, coverage
from . import experiment as e
from . import observe as o
from .authoring_views import PRIMARY, RECORDS, Views
from .polite import lower_priority
from .records import Store

REGISTRATION = "poc/authoring-followup-registration.json"
RUNS = "poc/authoring-followup-runs"
EXCEPTED = (RUNS, REGISTRATION)
PILOT = RECORDS / "pilot-followup"
COVERAGE = RECORDS / "pilot-followup-coverage.json"
REACH = RECORDS / "followup-reach.json"
REPETITIONS = 3
Refused = e.Refused

CONDITIONS: dict[str, tuple[str, brief.Told]] = {
    "language": (j.LANGUAGE, brief.Told()),
    "language+decisions": (j.LANGUAGE, brief.Told(decisions=True)),
    "free": (j.FREE, brief.Told()),
    "free+decisions": (j.FREE, brief.Told(decisions=True)),
    "free+answers": (j.FREE, brief.Told(answers=True)),
    "free+decisions+answers": (j.FREE, brief.Told(decisions=True, answers=True)),
}
CONTRASTS = (  # what is added, and to what
    ("language+decisions", "language"),
    ("free+decisions", "free"),
    ("free+answers", "free"),
    ("free+decisions+answers", "free"),
    ("free+decisions+answers", "free+decisions"),
    ("free+decisions+answers", "free+answers"),
    ("free+decisions", "language+decisions"),
)


def _prior(mu: float, sd: float = 1.0) -> dict:
    return {"mu": ("normal", mu, sd), "tau": ("halfnormal", 1.0)}


# Written after the first run was read, and so with its figures in them.
CAUGHT = {
    "language": (_prior(-3.6, 0.8), "the first run ended at about 2%"),
    "language+decisions": (_prior(-2.4, 0.8), "a reviewer's contracts reached 20% in 4 of "
                           "the 16 functions, so little more is likely: the "
                           "decisions settle formats and limits, which the "
                           "language can state of a length or a literal; most else that they "
                           "settle is how an answer is read, which it cannot"),
    "free": (_prior(-2.2, 0.8), "the first run ended at 18% for Opus and 8% for Sonnet"),
    "free+decisions": (_prior(-1.2), "a check can hold an output to a stated rule where the rule "
                       "is about inputs; 8 of the 16 functions with a defect read an answer that "
                       "no check is shown, and a ninth reads the clock's"),
    "free+answers": (_prior(-1.6), "an answer alone says little without the rule for reading it, "
                     "though an obvious reading can be guessed"),
    "free+decisions+answers": (_prior(0.4), "nearly all that a body does is then told and shown; "
                               "what is left is what a writer leaves out or gets wrong"),
}  # fmt: skip
FALSE = {
    "plain": (_prior(-3.6, 0.9), "the first run ended at about 2 to 3% in both forms"),
    "told": (_prior(-3.6, 1.1), "it could go either way: more is stated, and more exactly, but "
             "mostly from a text that is true of the body. In the pilot all 12 false statements "
             "came of one decision the writer had not been told; 0 of 219 were false when told"),
}  # fmt: skip
OUTCOMES = {
    "T1": {
        "label": "silent defects caught in the language form when the writer is told what was "
        "decided, less those caught when it is not",
        "unit": "a difference of two means over functions, each averaged over repetitions; and as "
        "a count of defects",
        "kind": "the primary outcome: an estimate and a belief, before and after",
    },
    "T2": {
        "label": "the same for free checks: told, shown answers, and both",
        "unit": "as T1",
        "kind": "estimates and beliefs, before and after",
    },
    "T3": {
        "label": "false statements in each condition, never apart from what it catches",
        "unit": "as S1 of the first run: false / (true or false) for each contract, averaged over "
        "a node's repetitions and then over nodes",
        "kind": "estimates and beliefs, before and after",
    },
    "T4": {
        "label": "what is caught in each condition, and the defects that none catches",
        "unit": "defects caught / silent defects, averaged over repetitions, as a mean over "
        "functions and as a count; strictly; and unforgiving",
        "kind": "estimates and beliefs, before and after",
    },
}
BY_CONSTRUCTION = (
    "the decisions were written from the bodies and are nearly a specification of them, so this "
    "is what a writer can do who is told all of it, and not what an architect would write down",
    "no decision names a defect, but a defect is a departure from the body, so most defects "
    "depart from some decision; what is open is whether a writer states it, and rightly",
    "T1 can hardly come out below zero, since the first run's contracts in the language caught "
    "about one defect of 106: what is open is how far above it is, up to what the language reaches",
    "a check that is shown answers and told every rule can do the node's work again, so a high "
    "figure there means that the node was written twice, and not that it was specified",
    "the language has no word for an answer, so it is not asked for in that condition",
)
COUNTS_ON = (
    *({"arm": c, "path": p} for c in CONDITIONS for p in (j.TRUE, "caught")),
    # None was false where the decisions were told. They change the prompt and not the judging,
    # which the conditions beside them reached, with answers and without.
    *({"arm": c, "path": j.FALSE} for c in ("language", "free", "free+answers")),
    *({"arm": c, "path": "reads an answer"} for c in CONDITIONS if c.endswith("answers")),
)


def reach() -> dict[str, dict]:
    """What a reviewer's contracts, written from the decisions, catch in each condition: a
    condition can reach at least this. It is what a figure is read against."""
    from .authoring_answers import answered

    out = {}
    for c, said in json.loads(REACH.read_text())["contracts"].items():
        arm, told = CONDITIONS[c]
        silent, got = [], []
        for n in PRIMARY:
            views = answered(n) if told.answers else run.load(n)
            here = views.silent()
            silent += here
            for s in views.subjects.values():
                for text in said.get(s.node.name, ()):
                    x = (j.free.admit(text) if arm == j.FREE
                         else j.statement(s.node, text, j.operations(s)))  # fmt: skip
                    got.append(j.judge(s, here, x))
        if wrong := [x.text for x in got if x.verdict != j.TRUE]:
            raise o.HarnessFault(f"{c}: not true of the references: {wrong[0]}")
        hit = {i for x in got for i in x.breaks}
        by: dict[str, list[bool]] = {}
        for d in silent:
            by.setdefault(f"{d.unit}::{d.function}", []).append(d.id in hit)
        mean = float(np.mean([np.mean(x) for x in by.values()]))
        out[c] = {"defects": len(hit), "of": len(silent),
                  "mean_over_functions": round(mean, 3),
                  "functions": sum(any(x) for x in by.values())}  # fmt: skip
    return out


class Run(first.Run):
    RUNS = RUNS
    EXCEPTED = EXCEPTED


def jobs() -> list[run.Job]:
    """Every contract, a whole repetition at a time, the conditions beside each other."""
    return [run.Job(n, s.key, arm, model, r, told)
            for r in range(1, REPETITIONS + 1) for n in PRIMARY for s in nodes.subjects(n)
            for arm, told in CONDITIONS.values() for model in run.MODELS]  # fmt: skip


def pilot_jobs() -> list[run.Job]:
    return [run.Job(n, s.key, arm, model, r, told)
            for r in (1, 2) for n in ("C", "D") for s in nodes.subjects(n)
            for arm, told in CONDITIONS.values() for model in run.MODELS]  # fmt: skip


def template_digest() -> str:
    asked = [brief.prompt(s, arm, told) for n in ("C", "D") for s in nodes.subjects(n)
             for arm, told in CONDITIONS.values()]  # fmt: skip
    held = [asked, brief.SYSTEM, brief.REPAIRS, brief.MOST, brief.ANSWERS,
            brief.free.BUILTINS, brief.free.METHODS]  # fmt: skip
    return first._sha(held)


def asked_with() -> dict[str, str]:
    return {
        f"{n}:{s.key}:{c}": hashlib.sha256(brief.prompt(s, arm, told).encode()).hexdigest()
        for n in PRIMARY for s in nodes.subjects(n) for c, (arm, told) in CONDITIONS.items()
    }  # fmt: skip


def fixed(root: Path = o.REPO) -> dict:
    was = first.fixed(root)
    return {
        **was,
        "tree_sha256": e.tree_digest(root, EXCEPTED),
        "prompts_sha256": first._sha(asked_with()),
        "decisions_sha256": purposes.digest(brief.DECISIONS.read_text()),
        "views_sha256": {n: was["views_sha256"][n] for n in PRIMARY},
    }


def design() -> dict:
    return json.loads(json.dumps({
        "approved": False,
        "follows": first.REGISTRATION,
        "models": run.MODELS,
        "conditions": list(CONDITIONS),
        "contrasts": CONTRASTS,
        "repetitions": REPETITIONS,
        "nodes": {n: len(nodes.subjects(n)) for n in PRIMARY},
        "contracts": len(jobs()),
        "primary": "T1",
        "outcomes": OUTCOMES,
        "priors": {"caught": {k: {**p, "because": why} for k, (p, why) in CAUGHT.items()},
                   "false": {k: {**p, "because": why} for k, (p, why) in FALSE.items()}},
        "rule": "no outcome passes or fails. Each belief is given before and after, under the "
        "stated prior and the weak one of poc/belief.py. The belief in a difference takes the two "
        "conditions as independent, which they are not (the nodes are the same), so it is wider "
        "than it need be. The stated priors expect a rise, so with no difference in the data they "
        "still lean to one: the weak prior is given beside them every time, and first",
        "can_reach_at_least": json.loads(REACH.read_text())["reach"],
        "by_construction": BY_CONSTRUCTION,
        "counts_on": COUNTS_ON,
        "fixed": fixed(),
    }))  # fmt: skip


def ready(root: Path = o.REPO, **over: Any) -> Run:
    given = {"current": fixed, "pilot": pilot_coverage, "at": REGISTRATION, "wanted": design,
             "kind": Run} | over  # fmt: skip
    return first.ready(root, **given)  # type: ignore[return-value]


# ── the report ───────────────────────────────────────────────────────


def _prior_false(condition: str) -> dict:
    return FALSE["told" if "+" in condition else "plain"][0]


def _difference(more: Sequence[tuple[float, float]], less: Sequence[tuple[float, float]],
                priors: tuple[Mapping, Mapping]) -> dict:  # fmt: skip
    """A belief in one condition less another, before and after, taking the two as independent."""
    out: dict[str, Any] = {}
    for name, (p, q) in (("stated", priors), ("weak", (belief.WEAK, belief.WEAK))):
        n = max(1, len(more))
        pairs = {
            "before": (belief.before(p, n, seed=1), belief.before(q, n, seed=2)),
            "after": (belief.after(p, more, seed=1), belief.after(q, less, seed=2)),
        }
        out[name] = {}
        for when, (a, b) in pairs.items():
            d = np.asarray(a) - np.random.default_rng(3).permutation(np.asarray(b))
            out[name][when] = {**belief.said(d), "above_zero": round(float((d > 0).mean()), 3)}
    return out


def report(views: Mapping[str, Views], rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Every outcome, for each model. `rows` are records with their verdicts."""
    silent = [d for x in views.values() for d in x.silent()]
    unruled = dict.fromkeys((d.id for d in silent), False)
    out: dict[str, Any] = {}
    for model in sorted({r["model"] for r in rows}):
        made, counts = {}, {}
        for c in CONDITIONS:
            these = [r for r in rows if r["model"] == model and r["condition"] == c]
            got = rep.one(views, these, unruled)
            counts[c] = rep.counts_caught(views, got)
            got["belief"] = {
                "caught": rep.believed(counts[c], CAUGHT[c][0]),
                "false": rep.believed(rep.counts_false(got), _prior_false(c)),
            }
            made[c] = got
        out[model] = {
            "conditions": made,
            "contrasts": {
                f"{a} less {b}": {
                    "mean_over_functions": round(made[a]["caught"]["mean_over_functions"]
                                                 - made[b]["caught"]["mean_over_functions"], 4),
                    "defects": round(made[a]["caught"]["defects"]
                                     - made[b]["caught"]["defects"], 3),
                    "belief": _difference(counts[a], counts[b], (CAUGHT[a][0], CAUGHT[b][0])),
                }
                for a, b in CONTRASTS
            },
            "caught_in_no_condition": sorted(
                d.id for d in silent if not any(made[c]["by_defect"][d.id] for c in CONDITIONS)
            ),
        }  # fmt: skip
    return out


def rows(store: Store, todo: Sequence[run.Job]) -> list[dict]:
    return [{**r, "condition": x.condition}
            for r, x in zip(first.rows(store, todo), todo, strict=True)]  # fmt: skip


# ── what the pilot reached ───────────────────────────────────────────


def pilot_store() -> Store:
    return Store(PILOT / template_digest()[:10])


def reached(store: Store | None = None) -> dict:
    found: dict[str, int] = {}
    for r in rows(store or pilot_store(), pilot_jobs()):
        for x in r["judged"]:
            paths = [x["verdict"], *(["caught"] if x["breaks"] else [])]
            if x["breaks"] and '"answer"' in x["text"].replace("'", '"'):
                paths.append("reads an answer")
            for p in paths:
                name = f"{r['condition']} | {p}"
                found[name] = found.get(name, 0) + 1
    return {"prompts": template_digest(), "rows": dict(sorted(found.items()))}


def pilot_coverage() -> dict:
    if not COVERAGE.exists():
        raise Refused("the pilot has no record of what it reached")
    held = json.loads(COVERAGE.read_text())
    if held["prompts"] != template_digest():
        raise Refused("the pilot was of other prompts")
    return held


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poc.authoring_followup")
    steps = ("pilot", "coverage", "design", "check", "ask", "judge", "report")
    parser.add_argument("step", choices=steps)
    step = parser.parse_args(argv).step
    if step == "design":
        print(json.dumps(design(), indent=1, ensure_ascii=False))
        return 0
    lower_priority(background=False)
    if step == "pilot":
        return 1 if first.ask_step(pilot_store(), pilot_jobs(), None) else 0
    if step == "coverage":
        first.judge_step(pilot_store(), pilot_jobs())
        made = reached()
        coverage.check_registration(COUNTS_ON, made)
        COVERAGE.write_text(json.dumps(made, indent=1) + "\n")
        return 0
    try:
        session = ready()
        if step == "check":
            print(f"registered at {session.registration_commit[:10]}, and may run")
        elif step == "ask":
            return 1 if first.ask_step(session.store, jobs(), session) else 0
        elif step == "judge":
            first.judge_step(session.store, jobs())
        else:
            views = {n: run.load(n) for n in PRIMARY}
            made = report(views, rows(session.store, jobs()))
            session.store.put("report", {"registration_commit": session.registration_commit,
                                         "models": made})  # fmt: skip
    except Refused as err:
        print(f"may not run: {err}", file=sys.stderr)
        return e.EXIT_REFUSED
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
