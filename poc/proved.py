"""What the proof gate last accepted, and what follows from it (weave 5.3, design D9, D10).

**Proofs are opt-in, staleness is not (D10).** `make proofs` runs the gate (Lean,
Aeneas: never part of `make build`), and on ACCEPTED records in `proofs/accepted.json`
the hash of every statement it accepted, with the pins those statements were checked
under. `make build` runs `check_stale` (stdlib only), which regenerates every statement
from the current graph and overlay and fails if

- the committed `Statements.lean` or `statements.json` is not what generation gives now
  (a contract or overlay edit not yet regenerated), or
- a statement's hash differs from the one the gate accepted, or the pins differ from
  those it accepted under (regenerated and re-pinned, but not re-proved).

So editing a proved node's contract fails `make build` until the proof is redone and
the gate run. So does editing any file the proofs rest on (`sources`): every pinned
file, re-hashed (the hand-written hosts, the reference, the translated cores, the
lakefile), the Rust cores and their differential test, and each proved node's shipped
body's source with the crates it depends on by path. A shipped body changed since the
gate accepted is no longer the body the receipt and the runtime's trusted-base
classing speak of (the 5.9 adversarial review). The compiled components are not
hashed, since the proof and the differential test are about the source, but for the nodes
whose component is the core in its shell: those `make proofs` rebuilds and compares.

What this cannot catch: a hand-edited `accepted.json`, which is a forged
record, not a stale one; the gate's own output is the only writer meant for it.

**A proved property is still checked at run time (D9).** The runtime evaluates every
`requires` and `ensures` whether or not it is proved. If a proved `ensures` fails on
the confined tier, running the shipped body the proof is about, the failure is not the
body's fault as the proof states it: the proof, the translation (Charon, Aeneas), the
compiler (`rustc`, `wit-bindgen`), the shell, or the differential test's reach is wrong.
`proof_of` names the proof, and the runtime raises `TrustedBaseFault`, which the effect
log records under that class. On the host tier, or with a body passed in, the code that
ran is not the code proved, and a failure is the body's as always.
"""

from __future__ import annotations

import hashlib
import json
import sys
from functools import cache, lru_cache
from pathlib import Path

from . import statements

ROOT = Path(__file__).resolve().parents[1]
ACCEPTED = ROOT / "proofs" / "accepted.json"
PINS = ROOT / "proofs" / "statements.sha256"
MAKEFILE = ROOT / "Makefile"


def _sha(text: str | bytes) -> str:
    return hashlib.sha256(text.encode() if isinstance(text, str) else text).hexdigest()


def _theorems(root: Path = ROOT) -> dict[str, str]:
    """Statement definition → theorem, from the Makefile's PROVED list (what the gate
    is run over)."""
    text = (root / "Makefile").read_text()
    start = text.index("PROVED =")
    out = {}
    for line in text[start:].splitlines():
        for item in line.replace("PROVED =", "").replace("\\", "").split():
            theorem, _, statement = item.partition("=")
            out[statement] = theorem
        if not line.rstrip().endswith("\\"):
            break
    return out


def sources(root: Path = ROOT) -> list[str]:
    """Every file the accepted proofs rest on, relative to `root`, sorted."""
    out = set()
    lean = root / "proofs" / "lean"
    for line in (root / "proofs" / "statements.sha256").read_text().splitlines():
        if line.strip():
            out.add((lean / line.split(None, 1)[1].strip()).relative_to(root).as_posix())
    out |= {"proofs/cores/Cargo.toml", "proofs/cores/src/lib.rs",
            "proofs/cores/tests/differential.rs", "proofs/cores/tests/shells.rs",
            "proofs/receipts.json"}  # fmt: skip
    bodies = json.loads((root / "proofs" / "receipts.json").read_text())["nodes"]
    crates = {root / b["body"] for b in bodies.values()}
    # A component that is the core in its shell: the gate's run rebuilt it (make proofs),
    # under the shells' workspace, whose profile keeps overflow a panic.
    if linked := {b["component"] for b in bodies.values() if "component" in b}:
        out |= linked | {"proofs/shells/Cargo.toml", "proofs/shells/Cargo.lock"}
    seen: set[Path] = set()
    while crates:
        crate = crates.pop().resolve()
        if crate in seen:
            continue
        seen.add(crate)
        manifest = crate / "Cargo.toml"
        out.add(manifest.relative_to(root.resolve()).as_posix())
        for f in sorted((crate / "src").rglob("*.rs")):
            out.add(f.relative_to(root.resolve()).as_posix())
        for line in manifest.read_text().splitlines():
            if "path =" in line:
                crates.add(crate / line.split("path =", 1)[1].split('"')[1])
    return sorted(out)


def record(root: Path = ROOT) -> dict:
    """The record the gate writes on ACCEPTED: per node, its theorem, its statement's
    hash, where it comes from, and the graph and overlay lines it proves."""
    generated = json.loads(statements.outputs(root)[root / "proofs" / "statements.json"])
    overlay = json.loads((root / "proofs" / "overlay.json").read_text())
    theorems = _theorems(root)
    nodes = {}
    for node, st in generated["statements"].items():
        theorem = theorems.get(st["definition"])
        if theorem is None:
            raise SystemExit(f"{node}: {st['definition']} is generated but not in PROVED")
        source = overlay["nodes"][node]["source"]
        nodes[node] = {
            "theorem": theorem,
            "statement": st["definition"],
            "sha256": st["sha256"],
            "source": source,
            "proves": sorted(
                c["source"]
                for c in st["clauses"]
                # `ensures` only: a failed `requires` is the caller's, proved or not.
                if c["part"] == "post" and c["origin"] != statements.AT_GATE
            ),
        }
    return {
        "_doc": "Written by `make proofs` when the gate accepts (poc/proved.py); never by "
        "hand. `make build` fails if a statement generated now differs from these.",
        "pins_sha256": _sha((root / "proofs" / "statements.sha256").read_bytes()),
        "sources": {rel: _sha((root / rel).read_bytes()) for rel in sources(root)},
        "nodes": nodes,
    }


def check_stale(root: Path = ROOT) -> list[str]:
    """Every way the committed proofs are stale against the current graph (D10)."""
    problems = []
    try:
        outputs = statements.outputs(root)
    except statements.StatementError as e:
        return [f"a proved node's statement can no longer be generated: {e}"]
    for path, text in outputs.items():
        if not path.exists() or path.read_text() != text:
            problems.append(
                f"{path.relative_to(root)} is not what the graph and overlay generate now: "
                f"run `uv run python -m poc.statements write`, re-pin, redo the proof, and "
                f"run `make proofs`"
            )
    accepted_path = root / "proofs" / "accepted.json"
    if not accepted_path.exists():
        return [*problems, "proofs/accepted.json is missing: run `make proofs`"]
    accepted = json.loads(accepted_path.read_text())
    generated = json.loads(outputs[root / "proofs" / "statements.json"])["statements"]
    for node, st in generated.items():
        was = accepted["nodes"].get(node)
        if was is None:
            problems.append(f"{node}: no proof of it has been accepted; run `make proofs`")
        elif was["sha256"] != st["sha256"]:
            problems.append(
                f"{node}: its statement changed since the gate accepted "
                f"{was['theorem']}; redo the proof and run `make proofs`"
            )
    for node in set(accepted["nodes"]) - set(generated):
        problems.append(f"{node}: accepted, but no longer generated; run `make proofs`")
    if accepted["pins_sha256"] != _sha((root / "proofs" / "statements.sha256").read_bytes()):
        problems.append(
            "proofs/statements.sha256 changed since the gate last accepted; run `make proofs`"
        )
    was = accepted.get("sources", {})
    try:
        now = sources(root)
    except (OSError, KeyError, IndexError) as e:
        return [*problems, f"the files the proofs rest on cannot be listed: {e}"]
    for rel in sorted(set(now) | set(was)):
        f = root / rel
        if rel not in was:
            problems.append(f"{rel}: the proofs now rest on it, but the gate never saw it")
        elif not f.exists() or _sha(f.read_bytes()) != was[rel]:
            problems.append(f"{rel} changed since the gate last accepted; run `make proofs`")
    return problems


@lru_cache(maxsize=1)
def _accepted() -> dict:
    return json.loads(ACCEPTED.read_text()) if ACCEPTED.exists() else {"nodes": {}}


@cache
def _graph_name(path: str) -> str | None:
    try:
        return json.loads((ROOT / path).read_text())["name"]
    except (OSError, KeyError, ValueError):
        return None


def proof_of_library(entry: str, predicate: str) -> str | None:
    """The theorem proving `predicate` of the library entry `entry`'s shipped body, if
    the gate accepted one. A graph that puts one of the statement's proved lines on a
    node using that entry (`each sent.send: it.recipient == in0.recipient` on a SendMoney) has
    the runtime evaluate it there (the 5.9 conformance review). Lines the overlay adds
    are proved but are not the graph's, so they reach here only if a graph states
    them too."""
    was = _accepted()["nodes"].get(entry)
    if was is None or was["source"].get("library") != entry:
        return None
    return was["theorem"] if predicate.strip() in was["proves"] else None


def proof_of(graph: str, node: str, predicate: str) -> str | None:
    """The theorem proving `predicate` of `node` in the graph named `graph`, if the gate
    accepted one: a graph source. A library node goes through `proof_of_library`."""
    entry = _accepted()["nodes"].get(node)
    if entry is None or "graph" not in entry["source"]:
        return None
    if _graph_name(entry["source"]["graph"]) != graph:
        return None
    return entry["theorem"] if predicate in entry["proves"] else None


def main(argv: list[str]) -> int:
    if argv == ["record"]:
        ACCEPTED.write_text(json.dumps(record(), indent=2, ensure_ascii=False) + "\n")
        print(f"recorded {ACCEPTED.relative_to(ROOT)}")
        return 0
    if argv == ["check"]:
        problems = check_stale()
        for p in problems:
            print(f"STALE PROOF: {p}")
        if problems:
            return 1
        # Each proved node's assumptions, in a file the build prints (D21).
        from . import receipts

        out = ROOT / "dist" / "proofs" / "assumptions.txt"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(receipts.assumptions())
        print(f"{out.relative_to(ROOT)}:\n{out.read_text()}", end="")
        return 0
    print("usage: python -m poc.proved record|check", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
