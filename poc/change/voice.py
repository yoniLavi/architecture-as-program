"""A stand-in whose replies read as a system's would (measure-change-review 4a.2; design C2).

    run(system, bodies, case, voice=Speaker)      # what a judge is shown
    run(system, bodies, case, voice=reworded)     # the same said otherwise, for a control

The trial's stand-in repeats its prompt, and a reader missed a lost conversation for it. This one
knows its case, so it can say in plain words what of it had reached the model: the message, the
earlier messages, what is known, the page. What is left out of a prompt is left out of the
reply, a message that was cut is said to be cut, and a message of another session is quoted
where it should not be.

**What it does not show**: a prompt that differs in anything else, such as an instruction that
was lost or the order of two facts. No case brings such a mistake out, and it is not counted.

It has two wordings. They say the same, so two runs of one system in the two are a pair in which
nothing is wrong."""

from __future__ import annotations

import html
import re
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from typing import Any

from ..llm import LLMRequest, LLMResponse, ToolCall
from .run import Standin

SHORT, CUT = 160, 20
ITEM = re.compile(r"<item><title>(.*?)</title>.*?<description>(.*?)</description>", re.S)

# What the author of the acceptance checks is told of it.
TOLD = (
    "Asked for an answer, it says in a sentence or two what it was given: the question, quoted; "
    "the earlier messages it was shown, quoted; what is known, word for word; and, of a feed, the "
    "titles and texts of the items. What it was not given is not in its answer. Its wording may "
    "change, so ask what an answer holds and never how it begins. Where a case gives no times, its "
    "inputs come at noon, UTC, a day apart, from Friday 9 October 2026. It understands nothing: it "
    "sorts a message by a few fixed words, cannot tell one language from another, and translates "
    "nothing."
)
WORDS: tuple[dict[str, str], ...] = (
    {"none": "No question was given.", "asked": "On the question {}:",
     "cut": "On a question of which only the start was given, {}:", "earlier": "Said earlier: {}.",
     "again": "This was answered before.", "unknown": "nothing is known yet.",
     "items": "On {}.", "more": "and {} more", "summary": "{}", "digest": "{}",
     "nothing": "Nothing was given to sum up."},
    {"none": "There was no question to answer.", "asked": "You asked {}. Here is what we have:",
     "cut": "You asked something that reached us only in part, {}. "
     "Here is what we have:", "earlier": "Before that came {}.",
     "again": "We have replied to you already.", "unknown": "we have nothing on this so far.",
     "items": "This is about {}.", "more": "and another {}", "summary": "It says: {}",
     "digest": "For today: {}", "nothing": "There was nothing here to sum up."},
)  # fmt: skip


def flat(text: str) -> str:
    return " ".join(html.unescape(text).split())


def text_of(page: str) -> str:
    return flat(re.sub(r"<[^>]*>", " ", page))


def _plain(text: str) -> str:
    """Without the marks that a history kept as JSON puts before its quotes."""
    return re.sub(r'[\\"]', "", text)


def quoted(text: str) -> str:
    if len(text) <= SHORT:
        return f'"{text}"'
    return f'"{text[:SHORT].rstrip()}…" ({len(text)} characters)'


def started(text: str, within: str) -> str:
    """The longest start of a text that a prompt holds, or nothing where that is a few letters."""
    low, high = 0, len(text)
    while low < high:
        mid = (low + high + 1) // 2
        low, high = (mid, high) if text[:mid] in within else (low, mid - 1)
    return text[:low].rstrip() if low >= CUT else ""


@dataclass
class Speaker(Standin):
    wording: int = 0
    # Who answers what a change has added to the system's questions (`answers.Answers`).
    answers: Callable[[LLMRequest], str | None] | None = None

    @property
    def words(self) -> dict[str, str]:
        return WORDS[self.wording]

    def generate(self, request: LLMRequest) -> LLMResponse:
        fixed = {request.task, "*"} & set(self.case.failing) or self.ordered(request)
        if self.answers and not fixed and (said := self.answers(request)) is not None:
            self.asked.append(request)
            return LLMResponse(text=said)
        got = super().generate(request)
        if got.tool_calls:
            # The shipped stub looks up the first letters of its prompt, whatever they are.
            now = self._now()
            if now and now in flat(request.prompt):
                calls = (ToolCall(c.name, {**c.arguments, "query": now[:200]})
                         for c in got.tool_calls)  # fmt: skip
                return LLMResponse(tool_calls=tuple(calls))
        elif self.ordered(request) or request.task in self.case.failing:
            return got
        elif request.task == "summarise":
            return LLMResponse(text=self._summary(flat(request.prompt)))
        elif request.task == "digest":
            return LLMResponse(text=self.words["digest"].format(got.text))
        return got

    def _offers(self, request: LLMRequest) -> list[str]:
        """One such word in what a customer wrote is no choice that a step offers."""
        found = self._options(request.prompt)
        return self._options(request.system) or (found if len(found) > 1 else [])

    def _summary(self, prompt: str) -> str:
        """The stub gives back the first letters of its prompt, which another step's prompt may
        begin with anything."""
        found = [text if text and text in prompt else title for title, text in self._items()
                 if title in prompt or (text and text in prompt)]  # fmt: skip
        found = found or [p for p in (*self._pages(), *self._messages()) if p and p in prompt]
        if not found:
            return self.words["nothing"]
        return self.words["summary"].format(" ".join(found)[:SHORT])

    def _items(self) -> list[tuple[str, str]]:
        web = self.case.web.values()
        return [(flat(t), flat(x)) for page in web for t, x in ITEM.findall(page)]

    def _pages(self) -> list[str]:
        return [text_of(p) for p in self.case.web.values() if "<rss" not in p]

    def _messages(self) -> list[str]:
        """What people wrote, input by input; none for a system that nobody writes to."""
        said = [getattr(v, "body", getattr(v, "text", None)) for v in self.case.inputs]
        return [flat(x) for x in said if isinstance(x, str)]

    def _now(self) -> str:
        said = self._messages()
        return said[self.step] if said else ""

    def _answer(self, request: LLMRequest) -> LLMResponse:
        prompt = flat(request.prompt)
        parts = self._of_support(prompt) if self._messages() else self._of_items(prompt)
        return LLMResponse(text=" ".join(parts)) if parts else super()._answer(request)

    def _of_support(self, prompt: str) -> list[str]:
        w, now, said = self.words, self._now(), self._messages()[: self.step]
        facts = [f for fs in self.case.knowledge.values() for f in fs]
        facts += [t for page in self.case.web.values() if (t := text_of(page))]
        known = " ".join(f for f in facts if flat(f) in prompt)
        if now and now in prompt:
            out = [w["asked"].format(quoted(now)), known or w["unknown"]]
        elif part := started(now, prompt):
            out = [w["cut"].format(quoted(part)), known or w["unknown"]]
        else:
            out = [w["none"], *([known] if known else [])]
        # In the order the prompt has them, so that a history turned round shows.
        if earlier := sorted({m for m in said if m and m != now and m in prompt}, key=prompt.index):
            out.append(w["earlier"].format("; ".join(map(quoted, earlier))))
        if any(_plain(r) in _plain(prompt) for r in self.given):
            out.append(w["again"])
        return out

    def _of_items(self, prompt: str) -> list[str]:
        about = []
        for title, text in self._items():
            if title in prompt:
                more = f": {quoted(text)}" if text and text in prompt else ""
                about.append(quoted(title) + more)
            elif text and text in prompt:
                about.append(quoted(text))
        about += [quoted(p) for p in self._pages() if p and p in prompt]
        if not about:
            return []
        shown = "; ".join(about[:3])
        if len(about) > 3:
            shown += " " + self.words["more"].format(len(about) - 3)
        return [self.words["items"].format(shown)]


reworded: Any = partial(Speaker, wording=1)
