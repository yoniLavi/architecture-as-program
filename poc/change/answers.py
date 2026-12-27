"""Who answers the questions that a change adds (measure-change-review 5.1; design C10).

The stand-in knows the shipped system's questions. A changed one asks others, some for JSON, and
was answered as if it had asked the old ones: a digest of the week was never given a thread, so no
mistake in it could show. Here one blind call writes, for one change, a pure function that answers
its new questions in the form they ask for, out of what it was given.

It may be several functions, one a question, asked in turn. Each is held to the list of
`poc/authoring_free.py` and runs in a child process, as the acceptance checks do. They are written
once, before any alteration, and answer both versions of a pair alike. Their author sees the
instructions and some material of each new question, and neither the request, nor the graph, nor a
check."""

from __future__ import annotations

import ast
import json
import re
import select
import subprocess
import sys
import threading
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from .. import authoring_free as free
from ..architect.architect import Caller, sha256
from ..llm import LLMRequest
from . import accept

ROUNDS = 3  # an answer may lead to a question that was never reached before
TRIES = 3  # for one function, each told what was wrong with the last
SAMPLES, LONGEST = 3, 1500
MOST = 8000  # characters of one function. A check is half that; reading a text takes more
SECONDS = 30.0  # for one answer; a stall of the machine must not change one
# What the author of the checks is told besides, where a change has such a function.
TOLD = (
    " Questions that the change has added are answered by a small fixed program, in the form their "
    "instructions ask for and out of what they were given. It goes by plain words, so its choices "
    "may be poor, and are no fault of the system. What the system gave it, or left out, is."
)

_CHILD = r"""
import builtins, json, sys
job = json.loads(sys.stdin.readline())
space = {"__builtins__": {n: getattr(builtins, n) for n in job["builtins"]}}
exec(compile(job["source"], "answer", "exec"), space)
fns = [space[n] for n in job["names"]]
for line in sys.stdin:
    try:
        said = None
        for fn in fns:
            said = fn(json.loads(line), {}, [], {}, [])
            if said is not None:
                break
        text = json.dumps({"said": said})
    except Exception as e:
        text = json.dumps({"raised": f"{type(e).__name__}: {e}"})
    sys.stdout.write(text + "\n"); sys.stdout.flush()
"""


def values_in(text: str) -> list[Any]:
    """The JSON objects and lists a text holds, in order, none inside another."""
    out, at, reader = [], 0, json.JSONDecoder()
    while m := re.compile(r"[\[{]").search(text, at):
        try:
            value, at = reader.raw_decode(text, m.start())
        except (ValueError, RecursionError):
            at = m.start() + 1
        else:
            out.append(value)
    return out


class Failed(ValueError):
    """The function gave no answer that can be used."""


@dataclass
class Answers:
    """Answers a question that the shipped system does not ask. None is for the stand-in."""

    source: str
    old: frozenset[str]  # the instructions of the shipped system's questions
    _said: dict[tuple[str, str], str | None] = field(default_factory=dict, repr=False)
    _child: Any = field(default=None, repr=False)
    _one: Any = field(default_factory=threading.Lock, repr=False)

    def __call__(self, request: LLMRequest) -> str | None:
        if request.system in self.old or request.offered_tools:
            return None
        key = request.system, request.prompt
        with self._one:
            if key not in self._said:
                try:
                    self._said[key] = self.ask(*key)
                except Failed:
                    self._said[key] = None
            return self._said[key]

    def ask(self, system: str, prompt: str) -> str | None:
        if self._child is None or self._child.poll() is not None:
            names = [c.name for c in free.split(self.source, MOST)]
            self._child = subprocess.Popen(
                [sys.executable, "-I", "-S", "-c", _CHILD], stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env={}, cwd="/",
            )  # fmt: skip
            self._tell({"source": self.source, "names": names, "builtins": free.BUILTINS})
        self._tell({"prompt": prompt, "system": system, "json": values_in(prompt)})
        ready, _, _ = select.select([self._child.stdout], [], [], SECONDS)
        line = self._child.stdout.readline() if ready else ""
        if not line:
            self.close()
            raise Failed(f"it gave no answer within {SECONDS:.0f} seconds")
        got = json.loads(line)
        if "raised" in got:
            raise Failed(got["raised"])
        said = got["said"]
        if said is None or isinstance(said, str):
            return said
        if isinstance(said, (dict, list)):
            return json.dumps(said, ensure_ascii=False)
        raise Failed(f"it returned {said!r}, and an answer is a text, a dict, a list or None")

    def _tell(self, value: Any) -> None:
        try:
            self._child.stdin.write(json.dumps(value) + "\n")
            self._child.stdin.flush()
        except OSError as e:
            self.close()
            raise Failed(f"its process ended: {e}") from e

    def close(self) -> None:
        if self._child is not None:
            self._child.kill()
            self._child.communicate()
            self._child = None

    def __del__(self) -> None:
        if self._child is not None and self._child.poll() is None:
            self._child.kill()


Asked = dict[str, list[str]]  # by a question's instructions, the prompts that came with them


def asked(requests: Iterable[LLMRequest], old: frozenset[str]) -> Asked:
    out: Asked = {}
    for q in requests:
        if q.system not in old and not q.offered_tools:
            seen = out.setdefault(q.system, [])
            if q.prompt not in seen:
                seen.append(q.prompt)
    return out


def _sampled(prompts: Sequence[str]) -> list[str]:
    """The shortest, the longest and one between them."""
    by = sorted(prompts, key=lambda p: (len(p), p))
    return list(dict.fromkeys((by[0], by[len(by) // 2], by[-1])))[:SAMPLES]


def prompt(questions: Asked) -> str:
    parts = []
    for i, (system, prompts) in enumerate(questions.items(), 1):
        shown = "\n\n".join(
            f"Some material that came with it:\n\n```\n{p[:LONGEST]}"
            f"{' … (cut here, for you only)' if len(p) > LONGEST else ''}\n```"
            for p in _sampled(prompts)
        )
        parts.append(f"### Question {i}\n\nIts instructions:\n\n```\n{system}\n```\n\n{shown}")
    return accept._filled("answers.md", {
        "questions": "\n\n".join(parts),
        "builtins": ", ".join(f"`{b}`" for b in free.BUILTINS),
        "methods": ", ".join(f"`{m}`" for m in free.METHODS),
    })  # fmt: skip


def read(reply: str, questions: Asked, old: frozenset[str]) -> Answers:
    """The function of a reply, which answers every question it was shown, or `Failed`."""
    blocks = re.findall(r"```(?:python)?\s*\n(.*?)```", reply, re.S)
    source = (blocks[-1] if blocks else reply).strip()
    try:
        parts = ast.parse(source).body
        for part in parts:
            long = len(ast.get_source_segment(source, part) or "")
            if long > MOST:
                raise Failed(
                    f"a function has {long} characters, and at most {MOST} are taken. "
                    "Make it much simpler, or write one for each question"
                )
        if not free.split(source, MOST):
            raise Failed("there is no function in it")
    except (SyntaxError, ValueError) as e:
        raise e if isinstance(e, Failed) else Failed(str(e)) from e
    made = Answers(source, old)
    for i, (system, prompts) in enumerate(questions.items(), 1):
        for p in prompts:
            try:
                said = made.ask(system, p)
            except Failed as e:
                raise Failed(f"question {i}, on the material {p[:300]!r}: {e}") from e
            if said is None:
                raise Failed(f"question {i}, on the material {p[:300]!r}: it returned None")
    return made


def written(
    call: Caller, old: frozenset[str], ask: Callable[[Answers | None], Iterable[LLMRequest]],
    log: Callable[[str], None] = lambda _: None,
) -> dict[str, Any]:  # fmt: skip
    """The function for one change, as it is kept. `ask` runs the change and gives every question
    it asked, with the answers so far. No call is made for a change that adds none."""
    made: Answers | None = None
    known: Asked = {}
    record: dict[str, Any] = {"source": None, "questions": 0, "attempts": [], "unanswered": []}
    for _ in range(ROUNDS):
        now = asked(ask(made), old)
        fresh = [s for s in now if s not in known and (made is None or _lacks(made, s, now[s]))]
        for s, ps in now.items():
            known[s] = list(dict.fromkeys([*known.get(s, []), *ps]))
        if not fresh:
            break
        shown = prompt(known)
        text, made = shown, None
        for _ in range(TRIES):
            reply, _ = call("", text, "answers")
            row = {"prompt_sha256": sha256(text), "reply": reply, "why": ""}
            record["attempts"].append(row)
            try:
                made = read(reply, known, old)
            except Failed as e:
                row["why"] = str(e)
                text = (f"{shown}\n## Your last answer\n\n{reply}\n\nIt cannot be used: {e}\n\n"
                        "Give the whole function again.\n")  # fmt: skip
            else:
                break
        if made is None:
            log("no function was found for the questions it adds")
            return {**record, "questions": len(known), "unanswered": list(known)}
    return {**record, "source": made and made.source, "questions": len(known)}


def _lacks(made: Answers, system: str, prompts: Sequence[str]) -> bool:
    try:
        return any(made.ask(system, p) is None for p in prompts)
    except Failed:
        return True


def kept(record: Mapping[str, Any], old: frozenset[str]) -> Answers | None:
    return Answers(record["source"], old) if record["source"] else None
