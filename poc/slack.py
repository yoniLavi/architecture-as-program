"""The differential runner (weave 8.0f, O5): how much does a proved statement leave open?

Two bodies that both prove one statement may still behave differently. For each proved
statement, every pair of its run-produced, accepted bodies is run on the node's own cases
under `poc/observe.py`, and the share of pairs that differ observably is a lower bound on
the statement's slack: a pair equal on these cases may differ on others.

A body is run once per case and the pairs compare what was seen, so the cost grows with
the bodies and not with the pairs. Prompts and task labels are never compared, as
everywhere in the experiment; a pair that differs in those alone is counted beside the
rest.

**The pilot's controls** (`PAIRS`) are one statement with slack and one without:
- *loose*: S3's `one_line_spec` admits an empty text. The design names `SummariseItem` and
  a version returning an empty summary, but that second body is a `cargo-mutants` mutant
  of an F subject, so running it would compute a registered outcome early. The same pair
  is built on the pilot's free-text fixture instead: S3's `one_line`, and an empty text.
- *exact*: `DropSeen`'s statement fixes its output, so a second body written another way
  cannot differ. It is written by hand for this, and is no mutant of the tool's.
"""

from __future__ import annotations

import itertools
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from . import observe as o
from . import observe_typed as t
from .adjudicate import observe
from .polite import lower_priority

RECORD = o.RECORDS_DIR / "slack-pilot.json"

# S3's one_line_spec, as its Lean text states it (code points, not bytes).
LIMIT = 400
BREAKS = frozenset("\n\x0b\x0c\r\x85\u2028\u2029")


def one_line_spec(text: str, limit: int = LIMIT) -> bool:
    return len(text) <= limit and not BREAKS & set(text)


def pairs(bodies: Mapping[str, Path], cases: Sequence[Any]) -> dict:
    """Every pair of one statement's bodies, and the share that differ observably."""
    seen = {name: [observe(c, path) for c in cases] for name, path in sorted(bodies.items())}
    rows = []
    for a, b in itertools.combinations(seen, 2):
        on, first = 0, None
        for k, (x, y) in enumerate(zip(seen[a], seen[b], strict=True)):
            if parts := o.differences(x.view("all"), y.view("all")):
                on += 1
                first = first or {"case": k, "parts": parts}
        aside = any(
            x.prompts != y.prompts or x.labels != y.labels
            for x, y in zip(seen[a], seen[b], strict=True)
        )
        rows.append({"pair": [a, b], "differs_on": on, "first": first, "prompts_or_labels": aside})
    differ = sum(r["differs_on"] > 0 for r in rows)
    return {
        "bodies": len(seen),
        "cases": len(cases),
        "pairs": rows,
        "differ": differ,
        # None, never 0, where one body or none was accepted: no pair is no evidence.
        "slack": round(differ / len(rows), 3) if rows else None,
        "only_prompts_or_labels": sum(r["prompts_or_labels"] and not r["differs_on"] for r in rows),
    }


def cases_of(node: str) -> list[Any]:
    """The typed cases of a proved node: an F node's, or a banking node's at every site."""
    from .generation.subjects import BY_NODE

    if node in BY_NODE:
        return t.cases(node)
    made = [c for c in o.cases("B") if c.site.entry == node and c.typed]
    if not made:
        raise o.HarnessFault(f"no cases for {node}: B does not hold it")
    return made


# ── the pilot ────────────────────────────────────────────────────────

_TIDY = 'sentence(&words.join(" "))'
PLANTED = {
    "one-line": ("lib_free_text", _TIDY, 'reply.split_whitespace().collect::<Vec<_>>().join(" ")'),
    "empty": ("lib_free_text", _TIDY, "String::new()"),
    # DropSeen again: the ids already kept are held in a list of their own.
    "ids-apart": (
        "node_drop_seen",
        "if fresh.iter().any(|kept| kept.id == item.id) {",
        "if fresh.iter().map(|k| &k.id).collect::<Vec<_>>().contains(&&item.id) {",
    ),
}


def pilot(log=sys.stderr) -> dict:
    lower_priority()
    built = {
        k: path
        for k, (_, path) in o.build_planted(
            o.REPO / "var" / "seeder" / "slack-pilot", PLANTED
        ).items()
    }
    notes = [c for c in o.cases("P") if c.site.entry == o.FREE_TEXT.name]
    # Both bodies of the loose pair satisfy the statement on every case, read off what
    # they return: else the pair would show a broken body and not a loose statement.
    holds = {
        name: all(one_line_spec(observe(c, built[name]).output["text"]) for c in notes)
        for name in ("one-line", "empty")
    }
    loose = pairs({k: built[k] for k in ("one-line", "empty")}, notes)
    exact = pairs(
        {"shipped": t.shipped("node_drop_seen"), "ids-apart": built["ids-apart"]},
        cases_of("DropSeen"),
    )
    print(f"loose {loose['slack']}, exact {exact['slack']}", file=log)
    return {"loose": {**loose, "statement_holds": holds}, "exact": exact}


def main() -> int:
    RECORD.write_text(json.dumps(pilot(), indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
