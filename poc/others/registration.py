"""The registration of the measured run, and what holds the run to it.

    python -m poc.others.registration draft      # writes it, not approved

The sampler refuses to run unless the file is committed, unedited and approved, and the code that
the figures come from is the code that was registered."""

from __future__ import annotations

import hashlib
import json
import sys
from typing import Any

from .. import repo_git
from . import definitions, measure, report
from .sample import REGISTRATION, ROOT, VAR

BEFORE = (
    "The rules were made on the 30 most viewed. 15 of them are eligible and 10 translated, and "
    "their median by these rules was 0.73. It is in no figure."
)
CODE = (
    *(f"poc/others/{f}.py" for f in ("workflow", "definitions", "kinds", "translate", "measure",
                                     "sample", "report", "registration")),
    "poc/others/RULES.md",
    *(f"scripts/{f}.py" for f in ("deciding", "remaining_type", "contract_language", "type_parser",
                                  "outward_calls", "graph_validator", "graph_obligations",
                                  "contract_composition")),
    "poc/graph.py",
)  # fmt: skip


def hashes() -> dict[str, str]:
    of = {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in CODE}
    return {**of, "var/others/definitions.json": definitions.digest()}


def draft() -> dict[str, Any]:
    seen = sorted(int(f.stem.lstrip("t")) for f in (VAR / "seen").glob("t*.json"))
    return {
        "approved": False,
        "question": "What share of a system's steps would have to be read, in systems that others "
        "designed, and is it more than in our own ten?",
        "ours": "0.50 of our own ten systems, each counted once as here. The 47% given before "
        "counts each destination. Eight of the ten are changes to two graphs",
        "sample": {
            "from": "n8n's public library: its free workflows",
            "eligible": f"at least {measure.FLOOR} steps to read (triggers, notes, steps that do "
            "nothing or are switched off, and what is joined to another step left out), one of "
            "which or more acts outside",
            "wanted": 200,
            "most": 600,
            "if fewer": "after 600 the run goes on with those that are eligible, and says so",
            "seed": 20261229,
            "seen": seen,
            "order": "all numbers but the seen ones, sorted and shuffled by the seed, taken one "
            "after another until enough are eligible",
            "if the library does not answer": "the run stops and is started again later. None is "
            "skipped, but for a number that the library lists and does not have",
        },
        "defaults": {k: v[0] for k, v in definitions.PACKAGES.items()},
        "primary": "O1",
        "outcomes": {
            "O1": {
                "label": "the share of a workflow's steps that are on the list for a destination: "
                "the median over the destinations of the translated workflows, each workflow "
                "counting once however many destinations it has",
                "unit": "one workflow, shared evenly among its destinations; beside it, the plain "
                "median over destinations",
                "kind": "the primary outcome: an estimate, and a belief before and after",
            },
            "O2": {
                "label": "the list as a share of the one that the checker gives for the same graph "
                "with no contract",
                "unit": "as O1. Beside it: the share of steps on the list with no contract, and "
                "the share from which edges lead to the destination; the list as a share of those; "
                "how many lists are not shortened",
                "kind": "an estimate of what contracts are worth, those that a setting wrote and "
                "those that the kind of step did. It is at most 1 by construction. The list with "
                "no contract follows services as well as edges, so it is the longer of the two",
            },
            "O3": {
                "label": "the workflows that are refused, by reason and by size",
                "unit": "one eligible workflow",
                "kind": "an estimate, which bounds what the others say",
            },
            "O4": {
                "label": "O1, had our language a way to hold a condition on one value",
                "unit": "as O1",
                "kind": "an estimate of what one gap in the language costs. It is at most O1 by "
                "construction. Where the validator refuses the graph with every condition held, "
                "the list as it is stands in, and those are counted",
            },
            "O5": {
                "label": "the steps that are listed, by what the checker says each decides (what "
                "it sends, whether or where it goes on, what it hands on), and by kind",
                "unit": "one step on one list. A step may decide several of the three",
                "kind": "a description, with no belief",
            },
            "O6": {
                "label": "of the steps of hand-written code, those on a list",
                "unit": "one such step for each destination of its workflow. Code in a tool of a "
                "model is part of the model's step, and is not counted",
                "kind": "the second figure of D2: the workflow as it runs today",
            },
            "O7": {
                "label": "O1, O4 and the two shares of O2 by the size of the workflow",
                "unit": "as O1, for " + ", ".join(report.SIZES) + " steps",
                "kind": "a description",
            },
        },
        "how it is read, the first that is so": {
            "refused": f"over {report.REFUSED:.0%} refused. {report.READINGS['refused']}",
            "little use": f"O2 at least {report.NOTHING}. {report.READINGS['little use']}",
            "at most about ours": f"O1 at most {report.NEAR}. "
            f"{report.READINGS['at most about ours']}",
            "longer": f"O2 at most {report.CLEARLY}. {report.READINGS['longer']}",
            "between": f"otherwise. {report.READINGS['between']}",
            "said with it": f"always O1 and O2, and the belief that O1 is at most {report.NEAR}. "
            "The reading rests on the medians alone",
        },
        "why these thresholds": {
            str(report.NEAR): f"ours is {report.OURS:.2f}, and 200 workflows place a middle to "
            "within about 0.04. Above 0.55 a reader would have more than half to read",
            str(report.CLEARLY): "of seven steps on the list with no contract, one is taken off",
            str(report.NOTHING): "of twenty, one: not worth a checker",
            str(report.REFUSED): "beyond it the figure is about our language",
        },
        "priors": report.PRIORS,
        "limits": [
            "Every step is taken as code that somebody wrote. In n8n most are the product's own.",
            "The contracts are worked out by our rules. A rule that says too much shortens a list "
            "for no reason. A second reader draws 12 of the graphs from the rules alone.",
            "In doubt the rules leave a value open, so lists are longer than an expert's would be.",
            "Every step but a few kinds is taken as one that may give nothing or several things, "
            "and so as deciding whether what follows it runs.",
            "Whether a step only reads is told from the name of its operation.",
            "Defaults are those of one version of n8n. An option that was left out of a group is "
            "filled in only where it would take something from what comes in.",
            "Which steps send what comes in, though no setting says so, was found by reading "
            "n8n's code at one version. One that we missed makes a list too short.",
            "With several items, two ways out of one step may both run. A step that names one on "
            "the other way may then use its result, and the list leaves that step out. How many "
            "workflows have such a step is reported.",
            "Two steps that write to one service share a destination, whatever their accounts, and "
            "a service that has two names is two destinations.",
            "Which item of several goes with which is not in the graph.",
            "A public library holds examples and showpieces, some nearly alike, and not what "
            "people run.",
            "Two destinations of one workflow are not independent. So a workflow counts once.",
            "Workflows that are refused may differ from the others. Those that go through their "
            "items in batches are always refused, as loops. The edges' figure is given for them.",
            BEFORE,
            "The share is no measure of effort: a listed step may be one line or a thousand.",
        ],
        "deviations": "a rule or a fault that is mended after the fetch, or a workflow left out by "
        "hand, is reported with the figures before and after. The new hashes are added to this "
        "file as a dated amendment that says why, and nothing above it is changed",
        "fixed": hashes(),
        "approval": None,
    }


class NotApproved(SystemExit):
    pass


def approved() -> dict[str, Any]:
    """The registration, if the run may start."""
    name = str(REGISTRATION.relative_to(ROOT))
    if not REGISTRATION.exists():
        raise NotApproved("refused: there is no registration")
    reg = json.loads(REGISTRATION.read_text())
    if not reg.get("approved") or not reg.get("approval"):
        raise NotApproved("refused: the registration is not approved")
    repo = repo_git.at(ROOT)
    if not repo.tracked(name) or repo.diff_head(name):
        raise NotApproved("refused: the registration is not committed as it is")
    fixed = reg["fixed"]
    for a in reg.get("amendments") or []:
        fixed = {**fixed, **a["fixed"]}
    if moved := [f for f, h in hashes().items() if fixed.get(f) != h]:
        raise NotApproved(f"refused: changed since the registration: {', '.join(moved)}")
    return reg


def main(args: list[str]) -> None:
    if args != ["draft"]:
        raise SystemExit(__doc__)
    if REGISTRATION.exists() and json.loads(REGISTRATION.read_text())["approved"]:
        raise SystemExit("refused: the registration is approved")
    REGISTRATION.write_text(json.dumps(draft(), indent=1) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
