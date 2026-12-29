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
from . import measure, report
from .sample import REGISTRATION, ROOT, VAR

CODE = (
    *(f"poc/others/{f}.py" for f in ("workflow", "kinds", "translate", "measure", "sample",
                                     "report", "registration")),
    *(f"scripts/{f}.py" for f in ("deciding", "remaining_type", "contract_language", "type_parser",
                                  "outward_calls", "graph_validator", "graph_obligations",
                                  "contract_composition")),
    "openspec/changes/try-lists-on-others-systems/rules.md",
)  # fmt: skip


def hashes() -> dict[str, str]:
    return {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in CODE}


def draft() -> dict[str, Any]:
    seen = sorted(int(f.stem.lstrip("t")) for f in (VAR / "seen").glob("t*.json"))
    return {
        "approved": False,
        "question": "What share of a system's steps would have to be read, in systems that others "
        "designed, and is it near the 47% of our own ten?",
        "sample": {
            "from": "n8n's public library: its free workflows",
            "eligible": f"at least {measure.FLOOR} steps that a trigger reaches (triggers, notes "
            "and what is joined to a model left out), one of which or more acts outside",
            "wanted": 200,
            "most": 450,
            "seed": 20261229,
            "seen": seen,
            "order": "all numbers but the seen ones, sorted and shuffled by the seed, taken one "
            "after another until enough are eligible",
        },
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
                "label": "the list with contracts as a share of the list that the checker gives "
                "for the same graph with no contract, which follows services as well as edges",
                "unit": "as O1; beside it, as a share of the steps from which edges lead there, "
                "which can be more than one, and how many lists are not shortened at all",
                "kind": "an estimate: what the settings are worth",
            },
            "O3": {
                "label": "the workflows that are refused, by reason and by size",
                "unit": "one eligible workflow",
                "kind": "an estimate, which bounds what the others say",
            },
            "O4": {
                "label": "O1, had our language a way to hold a condition on one value",
                "unit": "as O1",
                "kind": "an estimate of what one gap in the language costs",
            },
            "O5": {
                "label": "what puts a step on a list, each step for each destination counted once "
                "by the first cause that fits",
                "unit": "one step on one list",
                "kind": "a description, with no belief",
            },
            "O6": {
                "label": "of the steps of hand-written code, those on a list",
                "unit": "one such step for each destination of its workflow",
                "kind": "the second figure of D2: the workflow as it runs today",
            },
            "O7": {
                "label": "O1 by the size of the workflow",
                "unit": "as O1, for " + ", ".join(report.SIZES) + " steps",
                "kind": "a description",
            },
        },
        "how it is read, the first that is so": {
            "refused": f"over {report.REFUSED:.0%} refused. {report.READINGS['refused']}",
            "little use": f"O2 at least {report.NOTHING}. {report.READINGS['little use']}",
            "near ours": f"O1 at most {report.NEAR}. {report.READINGS['near ours']}",
            "longer": f"O2 at most {report.CLEARLY}. {report.READINGS['longer']}",
            "between": f"otherwise. {report.READINGS['between']}",
        },
        "why these thresholds": {
            str(report.NEAR): "ours is 0.47. Above 0.55 a reader would have more than half to read",
            str(report.CLEARLY): "of seven steps that lead to an action, one need not be read",
            str(report.NOTHING): "of twenty, one: not worth a checker",
            str(report.REFUSED): "beyond it the figure is about our language",
        },
        "priors": report.PRIORS,
        "limits": [
            "Every step is taken as code that somebody wrote. In n8n most are the product's own.",
            "The contracts are worked out by our rules. A rule that says too much shortens a list "
            "for no reason. A second reader draws 12 of the graphs from the rules alone.",
            "In doubt the rules leave a value open, so lists are longer than an expert's would be.",
            "A public library holds examples and showpieces, and not what people run.",
            "Two destinations of one workflow are not independent. So a workflow counts once.",
            "Workflows that are refused may differ from the others. The wiring's figure is given "
            "for them too.",
            "The rules were made on the 30 most viewed. On the 16 of them that are eligible the "
            "median was 71% before the registration, and it is in no figure.",
            "The share is no measure of effort: a listed step may be one line or a thousand.",
        ],
        "deviations": "a rule changed after the fetch, or a workflow left out by hand, is reported "
        "with the figures before and after",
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
    if not repo_git.tracked(name) or repo_git.diff_head(name):
        raise NotApproved("refused: the registration is not committed as it is")
    if moved := [f for f, h in hashes().items() if reg["fixed"].get(f) != h]:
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
