"""Closed work is not checked again while its own files are unchanged.

The author, 27 December 2026: "no need to recheck old work if nothing changed"
(state-what-is-sent, D6). `closed_work.json` names the tools and records of notebook entries
02 to 04 and the tests that exercise them alone, with a hash of each. While every hash holds,
`conftest.py` leaves those tests uncollected, unless one is named on the command line. When
one differs, they run, and `test_closed_work.py` fails until the list is written again:

    uv run python tests/closed_work.py write

**What this does not show**: these tools import live code too, the runtime for one, and
nothing here says that they still run on it. Their results are committed and do not depend on
that. To run one again, use the commit it ran at.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIST = Path(__file__).resolve().parent / "closed_work.json"


def digest(path: Path) -> str:
    """A file's hash, or one over a directory's file names and contents."""
    if path.is_file():
        return hashlib.sha256(path.read_bytes()).hexdigest()
    h = hashlib.sha256()
    for p in sorted(path.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store":
            h.update(f"{p.relative_to(path)}\0".encode())
            h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def load(path: Path = LIST) -> dict[str, dict[str, str]]:
    return json.loads(path.read_text())


def changed(listed: dict[str, dict[str, str]], root: Path = ROOT) -> list[str]:
    """The listed files that are gone or differ."""
    entries = {**listed["files"], **listed["tests"]}
    return [p for p, was in entries.items() if not (root / p).exists() or digest(root / p) != was]


def resting(listed: dict, named: set[str], root: Path = ROOT) -> set[str]:
    """The tests that need not run: none if anything listed changed, and never one that was
    asked for by name."""
    return set() if changed(listed, root) else set(listed["tests"]) - named


if __name__ == "__main__":
    if sys.argv[1:] != ["write"]:
        raise SystemExit("usage: closed_work.py write")
    now = {part: {p: digest(ROOT / p) for p in sorted(load()[part])} for part in ("files", "tests")}
    LIST.write_text(json.dumps(now, indent=2) + "\n")
