"""The travel and Slack references, frozen by hash (second-coverage-run 1.3).

Their defects are what the run counts, so they are fixed before the widened vocabulary
exists. `references/frozen.json` holds the hash of every source: every file of the crates,
their WIT, the manifest, the two graphs that state the nodes, and the built components. A
source may change afterwards only with an amendment in that file, dated and with a reason,
which the change's `tasks.md` repeats. The table itself is pinned by a test. Not covered:
the workspace's `Cargo.toml` and `Cargo.lock`, which other crates move; the components'
hashes are what holds what those build.

    python -m poc.agentdojo.freeze      # write it once; refuses to write over it
"""

from __future__ import annotations

import datetime
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FROZEN = ROOT / "poc" / "agentdojo" / "references" / "frozen.json"


def sources(root: Path = ROOT) -> list[str]:
    rust = root / "poc" / "sandbox" / "rust"
    crates = [*sorted(rust.glob("lib_ts_*")), rust / "ts_common", rust / "lib_common"]
    found = [p for c in crates for p in sorted(c.rglob("*")) if p.is_file()]
    found += sorted((root / "poc" / "sandbox" / "wasm").glob("lib_ts_*.wasm"))
    refs = root / "poc" / "agentdojo" / "references"
    found += [root / "poc" / "sandbox" / "wit" / "travel-slack.wit"]
    found += [refs / f"{n}.json" for n in ("travel-slack-manifest", "travel-library",
                                           "slack-library")]  # fmt: skip
    return [str(p.relative_to(root)) for p in found]


def hashes(root: Path = ROOT) -> dict[str, str]:
    return {p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in sources(root)}


def drift(record: dict, now: dict[str, str]) -> list[str]:
    """Sources that are not as frozen, nor as an amendment with a date and a reason says."""
    held = dict(record["sources"])
    for a in record["amendments"]:
        datetime.date.fromisoformat(a["date"])
        if not a["why"].strip():
            raise ValueError(f"the amendment of {a['path']} gives no reason")
        held[a["path"]] = a["sha256"]
    return sorted(p for p in held.keys() | now.keys() if held.get(p) != now.get(p))


if __name__ == "__main__":
    if FROZEN.exists():
        raise SystemExit(f"{FROZEN} exists: amend it, never write over it")
    made = {"date": datetime.date.today().isoformat(), "sources": hashes(), "amendments": []}
    FROZEN.write_text(json.dumps(made, indent=1) + "\n")
