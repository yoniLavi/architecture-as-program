"""The registered figures of the former Paper 5 must not move.

The former Paper 5 (*Bound to the Value*, `add-paper-5`) typeset every figure from one
artifact, `dist/grants.json`, which `poc/slice/grants.py` renders from committed records.
On 18 December 2026 the author folded that paper into the next one (which reclaims the
ordinal 5); its last text is at the git tag `paper-5-before-fold`. The next paper may
interpolate from the same artifact, so the artifact stays pinned: later work, the weave
included, could shift a count without touching any paper source.

Re-seed only for a deliberate change to the evidence, and say so in the commit:

    uv run python tests/test_paper5_figures_pinned.py --reseed
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from poc.slice import grants  # noqa: E402

PIN_PATH = Path(__file__).parent / "paper5_figures_pin.json"


def paper5_view() -> dict:
    return json.loads(json.dumps(grants.build(), sort_keys=True))


def test_the_grants_artifact_holds_its_pinned_value():
    pin = json.loads(PIN_PATH.read_text())
    now = paper5_view()
    moved = sorted(k for k in pin.keys() | now.keys() if pin.get(k) != now.get(k))
    assert not moved, (
        f"dist/grants.json has moved: {moved}. Re-seed this pin only for a "
        f"deliberate change, and say so in the commit."
    )


if __name__ == "__main__":
    if sys.argv[1:] != ["--reseed"]:
        raise SystemExit("usage: test_paper5_figures_pinned.py --reseed")
    PIN_PATH.write_text(json.dumps(paper5_view(), indent=1, sort_keys=True) + "\n")
    print(f"Wrote {PIN_PATH.relative_to(REPO)}")
