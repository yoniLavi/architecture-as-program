"""Cases for what a request asks, by a model that sees no code (measure-change-review 5.1;
design C1).

    shown = prompt(system, request, edit, had)
    cases, unusable = read(reply, system, had)

The cases of `cases.py` were written for the trial's requests. None reaches a limit of twenty
messages an hour, or a paper that comes back revised, and a mistake that no case brings out is not
counted: a change would then look safe for want of a case. So for each change one more call writes
some, from the architect's edit and before any alteration exists. It is shown what the checks'
author is, and what the changed system can reach by name, since a store's name is the
architect's to choose. A case that cannot be used is dropped, and kept with the reason."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any
from xml.sax.saxutils import escape

from ..feed_values import Tick
from ..values import HTTPRoute
from . import accept
from .architect import Edit
from .blind import PURPOSES
from .run import DAY, NOW, Case, Step
from .voice import TOLD

COUNT, MOST_INPUTS = 8, 25
KINDS = {"customer-support": ("classify", "moderate", "respond"),
         "feed-triage": ("triage", "summarise", "digest")}  # fmt: skip
INPUT = {
    "customer-support": '{"at": "2026-10-09T09:00:00Z", "session_id": "k-1", "body": "…"}',
    "feed-triage": '{"at": "2026-10-09T06:00:00Z"}',
}
SUBSCRIPTIONS = {
    "customer-support": "",
    "feed-triage": "The list of feeds is made of the addresses under `feeds`, unless `state` gives "
    "one: store `subscriptions`, key `feeds`, one address a line. An item's `id` is a digest that "
    "the system works out, so no case can know it: bring an item into a store by an earlier input, "
    "and not by writing it into `state`.",
}


def prompt(system: str, request: str, edit: Edit, cases: Sequence[Case], count: int = COUNT) -> str:
    grants = sorted({c for g in edit.after.graphs.values() for c in g["capabilities"]})
    fields = {
        "purpose": PURPOSES[system], "request": request,
        "decisions": "\n".join(f"{i}. {d}" for i, d in enumerate(edit.decisions, 1)),
        "records": json.dumps({k: edit.after.records.get(k, {}) for k in ("records", "enums")},
                              indent=1, ensure_ascii=False),
        "reaches": "\n".join(f"- `{c}`" for c in grants),
        "cases": json.dumps([accept.case_as_dict(c) for c in cases], indent=1, ensure_ascii=False),
        "input": INPUT[system], "kinds": ", ".join(f"`{k}`" for k in KINDS[system]),
        "standin": TOLD, "subscriptions": SUBSCRIPTIONS[system], "count": str(count),
    }  # fmt: skip
    return accept._filled("scenarios.md", fields)


def feed(items: Sequence[Mapping[str, str]]) -> str:
    rows = "".join(
        f"<item><title>{escape(i['title'])}</title><link>{escape(i['link'])}</link>"
        f"<guid>{escape(i['link'])}</guid><description>{escape(i['text'])}</description></item>"
        for i in items
    )
    channel = f"<channel><title>A feed</title>{rows}</channel>"
    return f'<?xml version="1.0"?><rss version="2.0">{channel}</rss>'


def _texts(value: Any, what: str) -> dict[str, str]:
    if not isinstance(value, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in value.items()
    ):
        raise ValueError(f"{what} is to be texts by name")
    return value


def _web(row: Mapping[str, Any]) -> dict[str, str]:
    feeds = row.get("feeds", {})
    if not isinstance(feeds, dict) or not all(
        isinstance(i, dict) and all(isinstance(i.get(k), str) for k in ("title", "link", "text"))
        for items in feeds.values() for i in items
    ):  # fmt: skip
        raise ValueError("a feed's item has a title, a link and a text")
    return {**_texts(row.get("pages", {}), "pages"), **{u: feed(i) for u, i in feeds.items()}}


def case(row: Mapping[str, Any], system: str, taken: set[str]) -> Case:
    """One case as it was written, or a `ValueError` that says why it cannot be used."""
    name, inputs = row.get("name"), row.get("inputs")
    if not isinstance(name, str) or not name or name in taken:
        raise ValueError("a case needs a name that no other has")
    if not isinstance(inputs, list) or not 0 < len(inputs) <= MOST_INPUTS:
        raise ValueError(f"a case has from one to {MOST_INPUTS} inputs")
    steps, values = [], []
    for i in inputs:
        # Where none is given: what the author is told of the cases there are, a day after the last.
        at = datetime.fromtimestamp(steps[-1].at + DAY if steps else NOW, UTC)
        at = datetime.fromisoformat(i["at"]) if "at" in i else at
        at = at if at.tzinfo else at.replace(tzinfo=UTC)
        fails = i.get("fails", [])
        fails = [fails] if isinstance(fails, str) else fails
        if not set(fails) <= {*KINDS[system], "*"}:
            raise ValueError(f"no such kind of question: {fails}")
        steps.append(Step(int(at.timestamp()), _web(i), tuple(fails)))
        if system == "feed-triage":
            values.append(Tick())
        elif all(isinstance(i.get(k), str) for k in ("session_id", "body")):
            values.append(HTTPRoute("/support", i["session_id"], i["body"]))
        else:
            raise ValueError("an input has a session and a body")
    if [s.at for s in steps] != sorted(s.at for s in steps):
        raise ValueError("an input comes before the one it follows")
    state = {k: _texts(v, f"store {k}") for k, v in row.get("state", {}).items()}
    if system == "feed-triage" and "feeds" not in state.get("subscriptions", {}):
        urls = dict.fromkeys(u for r in (row, *inputs) for u in r.get("feeds", {}))
        if not urls:
            raise ValueError("no feed is read")
        state["subscriptions"] = {"feeds": "".join(f"{u}\n" for u in urls)}
    knowledge = row.get("knowledge", {})
    if not isinstance(knowledge, dict) or not all(
        isinstance(v, list) and all(isinstance(x, str) for x in v) for v in knowledge.values()
    ):
        raise ValueError("what is known is lists of texts by key")
    choice = row.get("choice", 0)
    if choice not in (0, 1, 2):
        raise ValueError("a choice is 0, 1 or 2")
    return Case(name, system, tuple(values), web=_web(row), knowledge=knowledge, state=state,
                choice=choice, steps=tuple(steps))  # fmt: skip


def read(
    reply: Any, system: str, had: Sequence[Case], count: int = COUNT
) -> tuple[list[Case], list[dict]]:
    """The cases of a reply that can be used, and those that cannot, each with its reason."""
    rows = reply.get("cases") if isinstance(reply, dict) else None
    if not isinstance(rows, list) or not rows:
        raise accept.Unusable("the reply lists no cases")
    good: list[Case] = []
    bad: list[dict] = []
    for row in rows[:count]:
        try:
            good.append(case(row, system, {c.name for c in (*had, *good)}))
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            bad.append({"entry": row, "why": f"{type(e).__name__}: {e}"})
    if not good:
        raise accept.Unusable(f"no case can be used: {bad[0]['why']}")
    return good, bad
