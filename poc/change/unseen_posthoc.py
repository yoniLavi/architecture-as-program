"""What notebook entry 06 needs beside the registered report, and the build cannot work out by
itself (check-on-unseen-cases 5.3). Not registered: it was asked for by the entry's reviewers.

    python -m poc.change.unseen_posthoc     # writes unseen-posthoc.json; no model is asked

- For each change, how many of its checks have anything to say of the clean change, in at least
  one case, on the first cases and on the new ones. This runs the kept components.
- Of these checks, how many are tied to the first cases: their code names one of those cases, or a
  link that stands in one.
- The belief about T1 on other counts than the registered ones."""

from __future__ import annotations

import ast
import json
import re
import sys
import time

from ..polite import lower_priority
from . import accept, belief, unseen, unseen_registration, unseen_render
from .steady import steady

OUT = unseen_render.HERE / "unseen-posthoc.json"


def speaking(held) -> list[str]:
    """The checks that say yes or no of the clean change in some case."""
    return [
        c.name
        for c in held.checks
        if {accept.free.TRUE, accept.free.FALSE}
        & set(accept.outcomes(c, held.cases, held.before, held.clean).values())
    ]


def tied(held) -> list[str]:
    """The checks whose code names a case they were written on, or a link in one."""
    names = {c.name for c in held.cases}
    shown = " ".join(json.dumps(accept.case_as_dict(c)) for c in held.cases)
    links = set(re.findall(r"https?://[^\s\"\\<>]+", shown))
    out = []
    for c in held.checks:
        said = {n.value for n in ast.walk(ast.parse(c.source))
                if isinstance(n, ast.Constant) and isinstance(n.value, str)}  # fmt: skip
        parts = {s.strip("<)>( ") for s in said if "/" in s}
        parts = {p for p in parts if len(p) >= 5 and not p.endswith("/")}  # no bare address
        if said & names or any(p in x for x in links for p in parts):
            out.append(c.name)
    return out


def main() -> int:
    steady("poc.change.unseen_posthoc")
    lower_priority(background=False)
    names, t0, checks = unseen.names(), time.monotonic(), {}
    first, new = (unseen_registration.changes(names, new=x) for x in (False, True))
    for i, (a, b) in enumerate(zip(first, new, strict=True), 1):
        checks[a.name] = {
            "checks": len(a.held.checks), "tied": len(tied(a.held)),
            "speak on the first": len(speaking(a.held)),
            "speak on the new": len(speaking(b.held)),
        }  # fmt: skip
        print(f"[{time.monotonic() - t0:5.0f}s] {i}/{len(names)} {a.name} {checks[a.name]}",
              file=sys.stderr, flush=True)  # fmt: skip
    beliefs = {
        how: {"counts": counts, "after": belief.said(belief.after([tuple(x) for x in counts]))}
        for how, counts in unseen_render.other_counts().items()
    }
    OUT.write_text(json.dumps({"checks": checks, "beliefs": beliefs}, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
