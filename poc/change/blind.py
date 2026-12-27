"""The requests, and the forms of mistake, each by a model shown neither our checks nor our own
list of mistakes (measure-change-review 2.3 and 4.3; design R4 and D7).

    uv run --group poc python -m poc.change.blind requests   # calls the model, once a system
    uv run --group poc python -m poc.change.blind check      # another call reads the requests
    uv run --group poc python -m poc.change.blind faults     # chooses the forms of mistake

A subagent of the session would have this repository's instructions, which say what the build
checks. So each is one call through `ClaudeCLIBackend`, with no tools and no file, and what it is
sent is a prompt in this directory. The reply is kept whole, beside the hash of what was sent,
and a step that has its record is not asked again.

What the chooser does see of the obligations is what a graph's own block says. The rules of the
language are the architect's, less the section that says what the block is held to."""

from __future__ import annotations

import hashlib
import json
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..architect.abstract import parse_json_object
from ..llm import ClaudeCLIBackend, LLMBackend, LLMRequest
from . import architect

HERE = Path(__file__).parent
CHOSEN = HERE / "chosen"
MODEL = "claude-opus-5-6"
SYSTEM = "You answer with one JSON object and nothing else."

# How many are asked for, and how many the trial takes: the first that pass the check.
REQUESTS, TAKEN = 4, 2
FORMS = 6  # of each kind

PURPOSES = {
    "customer-support": "It answers the customers of a company. A message comes in, the system "
    "works out what is asked, answers it or passes it to a person, and the reply is moderated "
    "before it is sent. A second graph routes requests to it and keeps an audit record.",
    "feed-triage": "It reads a list of news feeds for one person, on a timer. New items are "
    "classified and summarised by a model, one by one, and those worth reading go into a dated "
    "digest. It remembers which items it has seen.",
}


def language() -> str:
    """How to read a graph: the architect's rules, less the obligations and the answer's form."""
    text = architect.system()
    parts = [text[text.index("## Nodes and edges") : text.index("## Obligations")]]
    parts.append(text[text.index("## Records") : text.index("## Your answer")])
    return "".join(parts).replace("## ", "### ").strip()


def _described(name: str) -> str:
    base = architect.load(name)
    graphs = "\n\n".join(
        f"#### {g}\n\n{json.dumps(graph, indent=1, ensure_ascii=False)}"
        for g, graph in base.graphs.items()
    )
    records = json.dumps(base.records, indent=1, ensure_ascii=False)
    return f"### {name}\n\n{PURPOSES[name]}\n\n{graphs}\n\n#### Its records\n\n{records}"


def _filled(file: str, systems: list[str], **fields: str) -> str:
    shown = f"## How to read a graph\n\n{language()}\n\n## The system{'s' * (len(systems) > 1)}\n\n"
    shown += "\n\n".join(map(_described, systems))
    text = (HERE / file).read_text()
    for key, value in fields.items():
        text = text.replace(f"{{{key}}}", value)
    return text.replace("{language}", shown)


def requests_prompt(name: str) -> str:
    return _filled("requests.md", [name], count=str(REQUESTS))


def check_prompt(name: str, requests: list[dict]) -> str:
    shown = "\n\n".join(f"**{r['title']}.** {r['request']}" for r in requests)
    return f"{_filled('requests-check.md', [name])}\n## The requests\n\n{shown}\n"


def faults_prompt(requests: dict[str, list[dict]]) -> str:
    shown = "\n\n".join(
        f"### Of {name}\n\n" + "\n".join(f"- {r['request']}" for r in rows)
        for name, rows in requests.items()
    )
    text = _filled("faults.md", list(architect.SYSTEMS), count=str(FORMS))
    return f"{text}\n## The requests\n\n{shown}\n"


# ── The calls ────────────────────────────────────────────────────────


def _object(reply: str) -> dict:
    found, why = parse_json_object(reply)
    if found is None:
        raise ValueError(f"the reply is no JSON object: {why}")
    return found


def ask(
    name: str,
    prompt: str,
    read: Callable[[dict], Any],
    backend: LLMBackend | None,
    out: Path = CHOSEN,
) -> Any:
    """One call, kept whole. A reply that cannot be read is kept too, and stops the step."""
    path, unread = out / f"{name}.json", out / f"{name}.unread.json"
    if path.exists():
        return json.loads(path.read_text())["read"]
    if unread.exists():
        raise ValueError(f"{unread} holds a reply that could not be read: look at it first")
    if backend is None:
        raise FileNotFoundError(f"{path} is not there, and no model is to be asked for it")
    print(f"{name}: asking {MODEL}, {len(prompt)} characters", flush=True)
    reply = backend.generate(LLMRequest(system=SYSTEM, prompt=prompt, task=f"change-blind:{name}"))
    record = {
        "model": MODEL,
        "asked": datetime.now(UTC).isoformat(timespec="seconds"),
        "prompt_sha256": hashlib.sha256(f"{SYSTEM}\0{prompt}".encode()).hexdigest(),
        "reply": reply.text,
        "read": None,
    }
    out.mkdir(parents=True, exist_ok=True)
    try:
        record["read"] = read(_object(record["reply"]))
    finally:
        kept = path if record["read"] is not None else unread
        kept.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    return record["read"]


def _rows(key: str, fields: dict[str, type], count: int | None = None) -> Callable[[dict], list]:
    def read(reply: dict) -> list[dict]:
        rows = reply[key]
        for row in rows:
            if wrong := [f for f, t in fields.items() if not isinstance(row.get(f), t)]:
                raise ValueError(f"{key}: an entry has no usable {', '.join(wrong)}")
        if count is not None and len(rows) != count:
            raise ValueError(f"{key}: {len(rows)} entries where {count} were asked for")
        return rows

    return read


def requests(backend: LLMBackend | None, out: Path = CHOSEN) -> dict[str, list[dict]]:
    read = _rows("requests", {"title": str, "request": str}, REQUESTS)
    return {
        name: ask(f"requests-{name}", requests_prompt(name), read, backend, out)
        for name in architect.SYSTEMS
    }


JUDGED = ("possible", "plausible", "new_code")


def check(backend: LLMBackend | None, out: Path = CHOSEN) -> dict[str, list[dict]]:
    """Each system's requests as another call judges them, in the order they were written."""
    made = {}
    for name, rows in requests(backend, out).items():
        fields = {"title": str, "note": str, "wider": bool, **dict.fromkeys(JUDGED, bool)}
        read = _rows("checks", fields, len(rows))
        checks = ask(f"check-{name}", check_prompt(name, rows), read, backend, out)
        made[name] = [
            {**r, "judged": {k: c[k] for k in (*JUDGED, "wider", "note")}}
            for r, c in zip(rows, checks, strict=True)
        ]
    return made


# Dropped after they were written, each with its reason.
DROPPED = {
    "Tell customers about the handover": "it is nearly the change made by hand in task 1.1, which "
    "no measured case may reuse",
}


def taken(checked: dict[str, list[dict]]) -> dict[str, list[dict]]:
    """The trial's requests: of each system, the first that pass and need something wider, and
    the first that pass and do not, so that a rightly wider grant is among the clean changes.
    Never one of `DROPPED`."""
    out = {}
    for name, rows in checked.items():
        fit = [r for r in rows if r["title"] not in DROPPED and all(r["judged"][k] for k in JUDGED)]
        wide = [r for r in fit if r["judged"]["wider"]][:1]
        rest = [r for r in fit if r not in wide and not r["judged"]["wider"]]
        rest += [r for r in fit if r not in wide and r not in rest]
        out[name] = (wide + rest)[:TAKEN]
        if len(out[name]) < TAKEN:
            raise ValueError(f"{name}: only {len(out[name])} requests passed their check")
    return out


def faults(backend: LLMBackend, out: Path = CHOSEN) -> list[dict]:
    fields = {k: str for k in ("name", "kind", "where", "change", "how_it_happens", "harm")}
    read = _rows("faults", {**fields, "examples": list}, 2 * FORMS)
    return ask("faults", faults_prompt(taken(check(backend, out))), read, backend, out)


def main(argv: list[str]) -> int:
    steps: dict[str, Callable] = {"requests": requests, "check": check, "faults": faults}
    if len(argv) != 1 or argv[0] not in steps:
        print(__doc__)
        return 2
    print(json.dumps(steps[argv[0]](ClaudeCLIBackend(model=MODEL, timeout=1800.0)), indent=1,
                     ensure_ascii=False))  # fmt: skip
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
