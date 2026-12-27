"""The registered run's own requests and changes (measure-change-review 5.1; design C1).

    uv run --group poc python -m poc.change.registered requests   # four calls: written, checked
    uv run --group poc python -m poc.change.registered make       # each change, and its checks

Twelve requests, six a system, written and checked by the blind calls of `blind.py`, which are also
shown the trial's eight and told to repeat none. The first six of a system that pass their check
are taken, in the order they were written. **One that then comes to no sound change is counted
and not replaced**: a change that cannot be made is a result of the way round.

`make` runs no alteration. What it makes is what a registration fixes by hash."""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from ..architect.abstract import parse_json_object
from ..architect.architect import Caller, sha256
from ..llm import ClaudeCLIBackend, LLMBackend, UsageLimitReached
from ..polite import lower_priority
from . import architect, blind, scenarios, trial
from .architect import ROOT
from .cases import JUDGING
from .run import Case
from .voice import Speaker

HERE = Path(__file__).with_name("registered")
BUILT = ROOT / "var" / "change" / "registered"
WRITTEN, TAKEN = 8, 6  # a system
MARK = "## Your answer"


def used(name: str) -> list[dict]:
    """The requests that were written for the trial, taken or not."""
    return blind.requests(None)[name]


def requests_prompt(name: str) -> str:
    text = blind._filled("requests.md", [name], count=str(WRITTEN))
    before, after = text.rsplit(MARK, 1)
    had = "\n".join(f"- {r['request']}" for r in used(name))
    return (f"{before}## Asked before\n\nThe owner has asked for these already. Write none of them "
            f"again, nor one that is much the same:\n\n{had}\n\n{MARK}{after}")  # fmt: skip


def checked(backend: LLMBackend | None, out: Path = HERE / "chosen") -> dict[str, list[dict]]:
    made = {}
    for name in architect.SYSTEMS:
        read = blind._rows("requests", {"title": str, "request": str}, WRITTEN)
        rows = blind.ask(f"requests-{name}", requests_prompt(name), read, backend, out)
        fields = {"title": str, "note": str, "wider": bool, **dict.fromkeys(blind.JUDGED, bool)}
        read = blind._rows("checks", fields, WRITTEN)
        said = blind.ask(f"check-{name}", blind.check_prompt(name, rows), read, backend, out)
        made[name] = [{**r, "judged": {k: c[k] for k in (*blind.JUDGED, "wider", "note")}}
                      for r, c in zip(rows, said, strict=True)]  # fmt: skip
    return made


def taken(rows: Mapping[str, Sequence[dict]]) -> dict[str, tuple[str, dict]]:
    """The twelve, by name: the system of each, and its row."""
    out: dict[str, tuple[str, dict]] = {}
    for name, written in rows.items():
        fit = [r for r in written if all(r["judged"][k] for k in blind.JUDGED)][:TAKEN]
        if len(fit) < TAKEN:
            raise ValueError(f"{name}: only {len(fit)} requests passed their check")
        out |= {trial.slug(r["title"]): (name, r) for r in fit}
    if len(out) != TAKEN * len(rows):
        raise ValueError("two requests have one name")
    if again := set(out) & {trial.slug(r["title"]) for n in rows for r in used(n)}:
        raise ValueError(f"used before: {sorted(again)}")
    old = {r["request"] for n in rows for r in used(n)}
    if same := sorted(n for n, (_, r) in out.items() if r["request"] in old):
        raise ValueError(f"used before: {same}")
    return out


def making(name: str, system: str, request: str, backend: Any, model: str | None,
           log: trial.Log) -> trial.Making:  # fmt: skip
    return trial.Making(name, system, request, backend, model, HERE / name, BUILT / name, log,
                        voice=Speaker, more=cases)  # fmt: skip


def cases(work: trial.Making) -> list[Case]:
    """The cases written for this change, once its edit is known: one call, kept whole."""
    had = JUDGING[work.system]
    shown = scenarios.prompt(work.system, work.request, work.edit, had)

    def ask() -> dict[str, Any]:
        call = Caller(work.backend, work.expected_model, role="change-cases")
        reply, found = trial._json_call(call, "cases", shown)
        good, bad = scenarios.read(found, work.system, had)
        work.log(f"cases: {len(good)} written, {len(bad)} that cannot be used")
        return {"prompt_sha256": sha256(shown), "reply": reply, "unusable": bad}

    kept = trial.once(work.at / "cases.json", ask)
    found, _ = parse_json_object(kept["reply"])
    return scenarios.read(found, work.system, had)[0]


def outcome(at: Path) -> str:
    """What became of a request, from its files: a change that stands, why not, or not yet."""

    def read(name: str) -> dict | None:
        path = at / name
        return json.loads(path.read_text()) if path.exists() else None

    if (edit := read("edit.json")) is None:
        return "not made"
    if edit["outcome"] != architect.EDITED:
        return f"no edit: {edit['outcome']}"
    if (met := read("met-clean.json")) is None:
        return "not made"
    if met["refused"]:
        return "refused by " + ", ".join(sorted({r["by"] for r in met["refused"]}))
    if (clean := read("clean.json")) is None:
        return "not made"
    if clean["wrong"]:
        return "wrong by " + ", ".join(sorted({m["by"] for m in clean["wrong"]}))
    return "stands"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("requests", "make"))
    parser.add_argument("--only")
    args = parser.parse_args(argv)
    lower_priority(background=False)
    if args.step == "requests":
        model = ClaudeCLIBackend(model=blind.MODEL, timeout=1800.0)
        for name, (system, row) in taken(checked(model)).items():
            print(f"{system} | {name} | {'wider' if row['judged']['wider'] else ''} | "
                  f"{row['request']} | {row['judged']['note']}")  # fmt: skip
        return 0
    windows: dict[str, float] = {}
    t0, todo = time.monotonic(), taken(checked(None))
    for i, (name, (system, row)) in enumerate(todo.items(), 1):
        if args.only and name != args.only:
            continue

        def log(text: str, where: str = f"{i}/{len(todo)} {name}") -> None:
            took = time.monotonic() - t0
            print(f"[{took:6.0f}s] {where}: {text}", file=sys.stderr, flush=True)

        backend = trial.Told(
            ClaudeCLIBackend(model=trial.MAKER, windows=windows, timeout=1800), log
        )
        work = making(name, system, row["request"], backend, trial.MAKER, log)
        try:
            _ = work.architect() and work.developer() and work.judge()
        except UsageLimitReached as e:
            log(f"stopped at the usage ceiling ({e}); run again to go on")
            return 3
        log(outcome(HERE / name))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
