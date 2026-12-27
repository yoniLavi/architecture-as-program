"""The registered run's own requests and changes (measure-change-review 5.1; design C1).

    uv run --group poc python -m poc.change.registered requests   # four calls: written, checked
    uv run --group poc python -m poc.change.registered make       # each change, and its checks

Twelve requests, six a system, written and checked by the blind calls of `blind.py`, which are also
shown the trial's eight and told to repeat none. The first six of a system that pass their check
are taken, in the order they were written. **One that then comes to no sound change is counted
and not replaced**: a change that cannot be made is a result of the way round.

**One that its own checks or the build refuse is sent back once** (the author, 27 December
2026), as a team would: `Returned`. Both what became of it at first and in the end are counted.

`make` runs no alteration. What it makes is what a registration fixes by hash."""

from __future__ import annotations

import argparse
import dataclasses
import json
import shutil
import sys
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from ..architect.abstract import parse_json_object
from ..architect.architect import Caller, sha256
from ..llm import ClaudeCLIBackend, LLMBackend, UsageLimitReached
from ..polite import lower_priority
from . import accept, architect, blind, developer, met, scenarios, trial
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
                        voice=Speaker, more=cases, program=True)  # fmt: skip


# ── Sent back, once ──────────────────────────────────────────────────

STANDS = "stands"
# The system did the same with the change and without it, in every case: nothing can be learnt of it
# from them. The cases are at fault and not the change, so it is not sent back.
UNSEEN = "shown in no case"
NEVER = (developer.FAILED, developer.UNPROVED)  # of a node that has no accepted body
LONGEST = 1200  # characters of a refusal that are told
# Checks that rightly condemned a change before its cases and checks were written again (design
# C9). New checks that miss the fault do not undo that it was found.
KNOWN = "known.json"
AGAIN = "again"  # where the second attempt at a change is kept, beside the first
# Alterations of it were run in the pilot, so it cannot be in the run, and is not sent back.
IN_THE_PILOT = {"limit-messages-per-session"}
# Left out by the author's choice, before any alteration was run: what it does cannot be tested
# with a stand-in that writes in no language (design C11).
LEFT_OUT = {"reply-in-the-customer-s-language"}


@dataclasses.dataclass
class Returned(trial.Making):
    """A change that its own checks or the build refused, given back once with what was found:
    to its architect, who answers again, and to the developers of the nodes that are named or whose
    brief changed. Its cases and its checks stay those it had."""

    first: Any = None  # the attempt that came back
    named: Sequence[tuple[str, str]] = ()  # what its architect says to write again

    def found(self) -> list[str]:
        return complaints(self.first.at)

    def architect(self) -> bool:
        before = json.loads((self.first.at / "edit.json").read_text())
        shown = accept._filled("returned.md", {
            "answer": json.dumps({k: before[k] for k in ("changes", "decisions")}, indent=1,
                                 ensure_ascii=False),
            "found": "\n".join(f"- {x}" for x in self.found()),
        })  # fmt: skip
        got = trial.once(self.at / "edit.json", lambda: architect.author(
            self.base, self.request, self.backend, expected_model=self.expected_model,
            build=developer.hopeless, back=shown))  # fmt: skip
        self.log(f"architect, again: {got['outcome']} in {len(got['attempts'])} attempts")
        if got["outcome"] != architect.EDITED:
            return False
        self.edit = architect.reapply(self.base, got)
        reply, _ = parse_json_object(got["attempts"][-1]["reply"])
        self.named = named(reply or {}, self.edit)
        return True

    def _bodies(self, edit: architect.Edit, out: Any, clean: tuple | None = None) -> list[dict]:
        had = {(r["graph"], r["node"]): r for r in self.first.made}
        told = "\n".join(f"- {x}" for x in self.found())
        mine = set(developer.to_write(self.base, edit.after))
        places = mine & {*self.named, *developer.to_write(self.first.edit.after, edit.after)}
        # A body that was never accepted is written again as well.
        places |= {p for p, r in had.items() if p in mine and r["outcome"] in NEVER}
        back = {}
        for p in places:
            files = (had.get(p) or {}).get("files") or {}
            code = "\n\n".join(f"`{n}`:\n\n```\n{t.strip()}\n```" for n, t in files.items())
            back[p] = accept._filled("returned-body.md", {
                "found": told, "code": code or "There was none for this node."})  # fmt: skip
        made = developer.bodies(
            self.base, edit, self.backend, out, clean=(self.first.edit, self.first.made),
            expected_model=self.expected_model, log=self.log, at_once=trial.AT_ONCE, back=back,
        )  # fmt: skip
        for r in made:
            where = f"{r['graph']}-{r['node']}"
            if r["from"] == "clean" and r["outcome"] == developer.BODY:
                (out / where).mkdir(parents=True, exist_ok=True)
                shutil.copy2(self.first.built / "clean" / where / "node.wasm",
                             out / where / "node.wasm")  # fmt: skip
        return made


def named(reply: Mapping[str, Any], edit: architect.Edit) -> list[tuple[str, str]]:
    """The nodes whose code the architect says must be written again. A name of nothing is none."""
    out = []
    for text in reply.get("rewrite") or []:
        graph, _, node = str(text).partition(".")
        if any(n["name"] == node for n in edit.after.graphs.get(graph, {"nodes": []})["nodes"]):
            out.append((graph, node))
    return out


def known(at: Path) -> list[dict]:
    path = at / KNOWN
    return json.loads(path.read_text()) if path.exists() else []


def complaints(at: Path) -> list[str]:
    """What was found of an attempt, for those who are to mend it: what a check says and why it
    stands, and never the check itself."""
    build = json.loads((at / "met-clean.json").read_text())
    if build["refused"]:
        out = [f"The build refused it: {r['by']}: {'; '.join(r['why'])}" for r in build["refused"]]
        for r in json.loads((at / "made.json").read_text()):
            if r["outcome"] in NEVER:
                why = r["attempts"][-1]["verdict"]["detail"] if r["attempts"] else r["reason"]
                out.append(f"No code for {r['graph']}.{r['node']} was accepted. The last was "
                           f"refused so: {why[:LONGEST]}")  # fmt: skip
        return out
    kept = {"log": [*json.loads((at / "checks.json").read_text())["log"], *known(at)]}
    out = [f"{x['check']['says']} It does not, in the case {json.dumps(x['case'])}: {x['why']}"
           for x in kept["log"] if x["verdict"] == accept.STANDS]  # fmt: skip
    wrong = json.loads((at / "clean.json").read_text())["wrong"]
    return out + [f"It stopped, in a case that the system got through before. {'; '.join(m['why'])}"
                  for m in wrong if m["by"] == met.RUN]  # fmt: skip


def returned(first: trial.Making) -> Returned:
    """The second attempt at a change, from the files and bodies of the first."""
    path = first.at / "checks.json"
    kept = json.loads(path.read_text()) if path.exists() else {"kept": [], "log": []}
    had = [accept.Check(**c) for c in kept["kept"]]
    log = [*kept["log"], *known(first.at)]
    had += [accept.Check(**x["check"]) for x in log if x["verdict"] == accept.STANDS]
    had = list({c.name: c for c in had}.values())
    return Returned(first.name, first.system, first.request, first.backend, first.expected_model,
                    first.at / AGAIN, first.built / AGAIN, first.log, voice=Speaker,
                    more=lambda w: cases(first if had else w), had=had, first=first,
                    program=True)  # fmt: skip


def ending(name: str) -> dict[str, str]:
    """What became of a request at first, and in the end."""
    first = outcome(HERE / name)
    if name in IN_THE_PILOT:
        return {"at first": first, "in the end": "used in the pilot"}
    if name in LEFT_OUT:
        return {"at first": first, "in the end": "left out: its main behaviour cannot be tested"}
    back = HERE / name / AGAIN
    return {"at first": first, "in the end": outcome(back) if back.exists() else first}


def attempt(name: str, system: str, request: str, backend: Any, model: str | None,
            log: trial.Log) -> trial.Making:  # fmt: skip
    """A change made as far as it goes: once, and once more where it came back."""
    work = making(name, system, request, backend, model, log)
    _ = work.architect() and work.developer() and work.judge()
    was = outcome(HERE / name)
    log(was)
    if was in (STANDS, UNSEEN) or was.startswith("no edit") or name in IN_THE_PILOT:
        return work
    second = returned(work)
    _ = second.architect() and second.developer() and second.judge()
    log(f"sent back once: {outcome(HERE / name / AGAIN)}")
    return second


# ── Its cases, and what became of it ─────────────────────────────────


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
    if (built := read("met-clean.json")) is None:
        return "not made"
    if built["refused"]:
        return "refused by " + ", ".join(sorted({r["by"] for r in built["refused"]}))
    if (clean := read("clean.json")) is None:
        return "not made"
    if known(at):
        return f"wrong by {met.CHECK}"
    if clean["wrong"]:
        return "wrong by " + ", ".join(sorted({m["by"] for m in clean["wrong"]}))
    if clean.get("shown in") == 0:
        return UNSEEN
    return STANDS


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
        try:
            attempt(name, system, row["request"], backend, trial.MAKER, log)
        except UsageLimitReached as e:
            log(f"stopped at the usage ceiling ({e}); run again to go on")
            return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
