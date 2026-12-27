"""What a planted mistake meets before anyone reviews it (measure-change-review 2.6; design R1, V0).

- **refused**: a machine will not have it. The validator, the feed service's own policy, the
  import gate, a body's run against its contract, or a proof. Never shown to a reviewer.
- **stopped**: the build's list of differences to accept names something that the clean change's
  list does not. A person has to read it, and that reading is what is measured.
- **silent**: the list says no more than it does of the clean change.

**A stop is no catch.** Every clean change has a list too, since it alters a graph; so a mistake
is set against the clean change's list and never against an empty one. A refusal that the clean
change meets as well is no catch either, and is recorded as the clean change's own.

That no statement could be made of a node, and so no proof asked for, is kept apart from a proof
that was refused: the first says what our language and tools lack, the second what they catch."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any

from .. import obligations
from . import developer
from .architect import ROOT, System, policy
from .faults import Planted

REFUSED, STOPPED, SILENT = "refused", "stopped", "silent"

VALIDATOR, POLICY = "the validator", "the feed service's policy"
RUN, CHECK = "a run", "an acceptance check"  # of the clean change alone
CONTRACT, PROOF = "a run against the contract", "a proof"
IMPORTS = "the import check"  # a grant with no use, or a reach past the grants
NO_STATEMENT, NO_BODY = "no statement could be made", "no body was accepted"

Records = Sequence[Mapping[str, Any]]


@dataclass(frozen=True)
class Met:
    how: str
    by: str = ""  # of a refusal
    why: tuple[str, ...] = ()  # of a refusal; or what the list to accept says besides

    def as_dict(self) -> dict:
        return asdict(self)


# ── What the build asks to have accepted ─────────────────────────────


def changed_state(system: System, live: dict) -> dict:
    graphs = {**obligations.live_graphs(ROOT), **system.graphs}
    made = obligations.state(ROOT, graphs)
    # A system holds only the records that its graphs reach.
    shapes = {**live["shapes"]}
    for table, rows in system.records.items():
        if not rows and table not in shapes:
            continue  # nobody has any
        shapes[table] = {**shapes.get(table, {}), **rows}
    return {**made, "shapes": shapes}


def compared(base: System, after: System) -> tuple[list[obligations.Difference], dict]:
    """What the build finds different after a change, and the state it compares with."""
    live = obligations.state(ROOT)
    old = changed_state(base, live)
    return obligations.differences(changed_state(after, live), old), old


def to_accept(base: System, system: System, made: Records) -> list[str]:
    """What stops the build of a changed system until someone accepts it, in the build's words.

    The proofs' side is the live one, but for the nodes written again: a new component of a node
    that has a proof is one more thing to accept."""
    found, live = compared(base, system)
    lines = [str(d) for d in found if not d.harmless]
    for r in made:
        if r["outcome"] == developer.BODY and r["node"] in live["gate"].get(r["graph"], {}):
            lines.append(str(obligations.Difference(
                r["graph"], f"the proof of {r['node']}", "the component that ships for it changed"
            )))  # fmt: skip
    return sorted(set(lines))


# ── What refuses it ──────────────────────────────────────────────────


def unwritten(made: Records) -> list[tuple[str, str]]:
    """The nodes of a change that ended with no body the build would take: why, and which."""
    out = []
    for r in made:
        where = f"{r['node']}: {r.get('reason') or r['outcome']}"
        if r["outcome"] == developer.UNPROVED:
            last = (r["attempts"] or [None])[-1]
            by = NO_STATEMENT if last is None else PROOF
            if last and last["verdict"]["stage"] in (developer.GATE, developer.UNUSED):
                by = IMPORTS
            out.append((by, where))
        elif r["outcome"] in (developer.UNWRITABLE, developer.FAILED):
            out.append((NO_BODY, where))
    return out


def clean(base: System, system: System, made: Records) -> dict[str, Any]:
    """The clean change's own: what of it a machine refuses, and what there is to accept. With
    anything refused, the change cannot be used, and is counted with the reason."""
    return {
        "refused": [
            *(asdict(Met(REFUSED, POLICY, (p,))) for p in policy(system)),
            *(asdict(Met(REFUSED, by, (why,))) for by, why in unwritten(made)),
        ],
        "to_accept": to_accept(base, system, made),
    }


def graph_fault(
    base: System, planted: Planted, made: Records | None, of_clean: Mapping[str, Any]
) -> Met:
    """What a mistake in the graph meets. `made` are the bodies written for it, and None where
    the validator refused it and none were asked for."""
    if planted.refused:
        return Met(REFUSED, VALIDATOR, planted.refused)
    known = {w for r in of_clean["refused"] for w in r["why"]}
    if new := tuple(p for p in policy(planted.after) if p not in known):
        return Met(REFUSED, POLICY, new)
    if made is None:
        raise ValueError("the validator takes this one, so its bodies are to be written first")
    if new := [(by, why) for by, why in unwritten(made) if why not in known]:
        by = new[0][0]
        return Met(REFUSED, by, tuple(why for b, why in new if b == by))
    more = tuple(x for x in to_accept(base, planted.after, made) if x not in of_clean["to_accept"])
    return Met(STOPPED, why=more) if more else Met(SILENT)


def code_fault(
    system: System,
    row: Mapping[str, Any],
    component: Any,
    proof_refuses: Callable[[Mapping[str, Any]], str] | None = None,
) -> Met:
    """What a mistake in a body meets (`row` is `defects.judged`'s). The graph is the clean one,
    so there is nothing more to accept: it is refused, or it is silent.

    `proof_refuses` is asked for a body that has a proof: why the accepted proof does not hold
    of the altered core, or nothing where it still does."""
    verdict = developer.judge(system, row["graph"], row["node"], component)
    if not verdict.passed:
        return Met(REFUSED, CONTRACT, (verdict.detail,))
    if row["file"] == "core.rs":
        if proof_refuses is None:
            raise ValueError(f"{row['node']} has a proof, and nothing here can ask it")
        if why := proof_refuses(row):
            return Met(REFUSED, PROOF, (why,))
    return Met(SILENT)
