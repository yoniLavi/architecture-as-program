"""One proved limit (say-which-code-to-read, task 2.6; design D11).

    uv run --group poc python -m poc.proved_limit write     # at most 20 calls to a model
    uv run --group poc python -m poc.proved_limit compare   # the accepted body beside the shipped

`ParseMessage` promises that its question is at most 512 characters long, and the run checks it
every time. Here a model writes the node's core and a Lean proof that the promise holds for every
message and whatever the classifier answers, and the gate that the shipped proofs pass decides. It
is exploratory: one node, one model, no registration, and nothing shipped changes. What is kept is
what it took."""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Sequence
from pathlib import Path

from .architect.architect import Caller
from .change import architect, developer
from .change.trial import MAKER, once
from .llm import ClaudeCLIBackend, UsageLimitReached
from .polite import lower_priority

HERE = Path(__file__).resolve().parent / "proved_limit_runs"
BUILT = architect.ROOT / "var" / "proved-limit"
GRAPH, NODE, SYSTEM = "CustomerSupport", "ParseMessage", "customer-support"
MOST_CALLS, TRIALS = 20, 4  # each trial is at most five attempts


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["write", "compare"])
    step = parser.parse_args(argv).step
    lower_priority(background=False)
    began = time.monotonic()

    def log(text: str) -> None:
        print(f"[{time.monotonic() - began:5.0f}s] {text}", file=sys.stderr, flush=True)

    return _write(log) if step == "write" else _compare(log)


def _edit() -> architect.Edit:
    return architect.Edit({}, (), architect.load(SYSTEM))


def _write(log) -> int:
    backend = ClaudeCLIBackend(model=MAKER, timeout=1800)
    call = Caller(backend, MAKER, role="proved-limit")

    def told(system: str, prompt: str, stage: str) -> tuple[str, float]:
        log(f"call {len(backend.usage) + 1}: {len(prompt):,} characters sent")
        reply, seconds = call(system, prompt, stage)
        log(f"answered in {seconds:.0f}s; now the gate")
        return reply, seconds

    used = 0
    for trial in range(1, TRIALS + 1):
        at = HERE / f"trial-{trial}.json"
        if used + 5 > MOST_CALLS:
            break

        def make(n: int = trial) -> dict:
            before = len(backend.usage)
            made = developer.prove(_edit(), GRAPH, NODE, told, BUILT / f"trial-{n}")
            return {"exploratory": True, "model": MAKER, "usage": backend.usage[before:], **made}

        try:
            record = once(at, make)
        except UsageLimitReached as e:
            log(f"stopped at the usage ceiling ({e}); run again to go on")
            return 3
        used += len(record["attempts"])
        stages = [a["verdict"]["stage"] or "accepted" for a in record["attempts"]]
        log(f"trial {trial}: {record['outcome']}, by attempt: {', '.join(stages)}")
        if record["files"]:
            return 0
    return 1


def _compare(log) -> int:
    """The accepted body and the shipped one on every case of customer support: where anyone
    outside could tell them apart."""
    from .change import boundary, cases, run

    system = architect.load(SYSTEM)
    [n] = [i for i in range(1, TRIALS + 1) if (BUILT / f"trial-{i}" / "node.wasm").exists()
           and json.loads((HERE / f"trial-{i}.json").read_text())["files"]]  # fmt: skip
    records = boundary.Records(system.shapes)
    wasm = BUILT / f"trial-{n}" / "node.wasm"
    body = boundary.body(records, system.graphs[GRAPH], NODE, wasm)
    shown = [*cases.SHOWN[SYSTEM], *cases.JUDGING[SYSTEM]]
    clean = [run.run(system, {}, c) for c in shown]
    apart = run.shows(clean, system, {GRAPH: {NODE: body}}, shown)
    log(f"{len(shown)} cases, {len(apart)} in which the two differ")
    record = {"trial": n, "cases": len(shown), "apart": apart}
    (HERE / "compared.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
