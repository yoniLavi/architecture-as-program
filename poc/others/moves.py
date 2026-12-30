"""What a step uses of what comes in, and whether what it gives is what a service answered
(shorten-lists-by-two-statements, D7). Neither can be said in our language yet: this is for
measuring what they would be worth, by what n8n's settings and code say.

In doubt a step is said to use everything, and to have made up what it gives. Each kind is tried on
n8n's own code (`trial_moves.py`): all that a step is not said to use is changed, and what it sends
and gives must stay as it was. Only what was tried so may be said here."""

from __future__ import annotations

import hashlib
import inspect
import json
import re
from functools import cache
from typing import Any

from . import definitions, kinds, promises
from .promises import FILE, KEPT
from .sample import RECORDS
from .stated import Mended
from .translate import _Translation
from .workflow import _REFERS, _ROOT, Computed, Fields, Path, Step, _name, expression, settings

Read = tuple[str | None, Fields]  # a field of what comes in (None), or of what a named step gave

# As `workflow._FIELD`, but a name that is called is a method, and no part of it is a field.
_FIELD = re.compile(
    r"\s*(?:\?\.\s*(?=\[))?(?:\??\.\s*(?P<name>[A-Za-z_$][\w$]*)(?![\w$]|\s*\()"
    r"|\[\s*(?P<q>['\"`])(?P<text>[^'\"`]*)(?P=q)\s*\]|\[\s*(?P<n>\d+)\s*\])"
)
# What an expression may name that is no part of any item: the clock, the run, what is configured,
# n8n's own functions, and what a model asked a tool for.
GIVEN = {"now", "today", "execution", "workflow", "vars", "env", "secrets", "runIndex",
         "itemIndex", "if", "ifEmpty", "max", "min", "fromAI", "fromAi", "fromai"}  # fmt: skip
_OTHER = re.compile(r"\$(\w+|\()")

CONSTANT = re.compile(r"\s*(true|false|null|-?\d+(\.\d+)?|'[^'{}$]*'|\"[^\"{}$]*\")\s*")


def pieces(v: Any) -> list[str]:
    """The expressions in a setting. Some of n8n's code takes them out of a text that is not marked
    as one, so the mark is not asked for."""
    return re.split(r"\{\{(.*?)\}\}", v, flags=re.S)[1::2] if isinstance(v, str) else []


def used(text: str) -> set[Read] | None:
    """Every field that an expression names. None if it may use what it does not name."""
    found: set[Read] = set()
    left, at = [], 0
    while m := _ROOT.search(text, at):
        left.append(text[at : m.start()])
        at, fields = m.end(), [] if "json" in (m["here"], m["in"], m["of"]) else [FILE]
        while f := _FIELD.match(text, at):
            if f["name"] == "length":
                break
            fields.append(f["name"] or f["text"] or f["n"] or "")
            at = f.end()
        found.add((_name(m), tuple(fields)))
    rest = "".join([*left, text[at:]])
    found |= {(_name(m) or m["n3"], ()) for m in _REFERS.finditer(rest)}
    if any(m[1] not in GIVEN for m in _OTHER.finditer(_REFERS.sub("", rest))):
        return None
    return found


def form(s: Step) -> list:
    """The settings by which a step does one thing or another, as the trial's record keeps them.
    The last asks a service for more than one thing: who the sender is (`GmailV2.node.js`), or to
    take a picture first (`LinkedIn.node.js`)."""
    p = s.params
    more = promises._options(p)
    asks = {"gmail": more is None or bool(more.get("senderName")),
            "linkedIn": p.get("shareMediaCategory", "NONE") != "NONE"}  # fmt: skip
    options = promises._options(p, "options", "response", "response") or {}
    simple = p.get("simplify", p.get("simple"))
    return [str(p[k]) if k in p else None for k in ("resource", "operation")] + [
        simple if isinstance(simple, bool) or simple is None else "worked out",
        str(options.get("responseFormat", "")), str(options.get("fullResponse", "")),
        asks.get(s.short, False),
    ]  # fmt: skip


def _hands_on(s: Step) -> bool:
    """The steps whose code puts what it gives beside what came in: `RespondToWebhook.node.js`,
    `ReadWriteFile/actions`, `Google/Drive`, and `HttpRequestV3.node.js`, which does so whenever
    the answer is a file, and finds that out by itself where no format is set."""
    if s.short == "httpRequest":
        how = promises._options(s.params, "options", "response", "response") or {}
        return s.version < 3 or how.get("responseFormat") not in ("json", "text")
    return s.short in ("respondToWebhook", "readWriteFile") or (
        (s.short, s.params.get("operation")) == ("googleDrive", "download")
    )


def _unasked(s: Step) -> set[Read]:
    """What a step with a model takes that no setting names: the question of a chat
    (`utils/helpers.js`), and the pictures that came in (`agents/Agent`, `chains/ChainLLM`)."""
    return {(None, (FILE,)), (None, ("chatInput",))} if kinds.is_model(s) else set()


def _files(parts: list) -> set[Read]:
    """The files that are named, though no expression says so."""
    return {(p.step, p.fields) for p in parts if getattr(p, "fields", ())[:1] == (FILE,)}


ALL_OF_IT = {"chainSummarization"}  # to sum it up, and no setting says so


def reads(s: Step, helped: list[Step]) -> set[Read] | str:
    """All that a step uses of what it is given; or, if that cannot be said, why."""
    if s.short not in promises.KINDS and s.short not in promises.OLD:
        return "code, or a kind that was not read"
    if definitions.of(s.type, s.version) is None:
        return "not published by n8n"
    if promises._otherwise_run(s):
        return "n8n changes what it gives: after an error, always, or once"
    if s.short in kinds.MANY | kinds.OTHER_WORKFLOWS | {"merge", "form"}:
        return "works on all that comes in"
    if s.short in kinds.EACH:
        return "works on fields that it is told of by name"
    if s.short in ALL_OF_IT:
        return "takes all that comes in"
    if s.params.get("promptType", "auto") not in ("auto", "define"):
        return "asks a model what another step prepared"
    if any(not h.short.startswith("lm") for h in helped):
        return "has a tool, a memory or a parser, and was not tried with one"
    p = promises.of(s)
    if _hands_on(s) and not p.json == p.files == KEPT:
        return "hands on what comes in, and nothing states it"
    if s.short == "set" and any(not f for f, _ in _Translation._assigned(s)[0]):
        return "sets fields by names that are worked out"
    found = _unasked(s)
    for h in [s, *helped]:
        if definitions.of(h.type, h.version) is None:
            return "has a helper that n8n does not publish"
        parts = Mended.call(h)
        if parts == [Computed(frozenset())]:
            return "takes all that comes in"
        found |= _files(parts)
        for _, v in settings(h.params):
            for piece in pieces(v):
                of = used(piece)
                if of is None:
                    return "an expression that may use what it does not name"
                found |= of
    return found


def conditions() -> str:
    """A mark of all that decides what is said, so that a record of another is seen to be one."""
    of = (used, pieces, form, _hands_on, _unasked, _files, reads)
    text = "".join(map(inspect.getsource, of)) + repr((sorted(ALL_OF_IT), sorted(GIVEN)))
    return hashlib.sha256(text.encode()).hexdigest()


# ── What was tried ──

RECORD = RECORDS / "trial-moves.json"
SAME, ANSWER, RAN = "same", "the answer", "never ran"


@cache
def tried() -> dict[str, set[str]]:
    """By a kind, version and form of step: every verdict that the trial came to."""
    out: dict[str, set[str]] = {SAME: set(), ANSWER: set()}
    no: dict[str, set[str]] = {SAME: set(), ANSWER: set()}
    for r in json.loads(RECORD.read_text())["rows"]:
        for v in r["versions"]:
            at = json.dumps([r["kind"], float(v), r["form"]])
            for what, said in ((SAME, r["uses"]), (ANSWER, r["answer"])):
                if said == what:
                    out[what].add(at)
                elif said in ("other", "differs by itself") or (what == ANSWER and said != RAN):
                    no[what].add(at)
    return {k: out[k] - no[k] for k in out}


def _tried(s: Step, what: str) -> bool:
    return json.dumps([s.short, float(s.version), form(s)]) in tried()[what]


def says_uses(s: Step, helped: list[Step]) -> set[Read] | str:
    """`reads`, where the trial has shown it of such a step."""
    found = reads(s, helped)
    return found if isinstance(found, str) or _tried(s, SAME) else "not tried"


def says_answer(s: Step, helped: list[Step], one: bool) -> str:
    """Why what it gives cannot be said to be what was answered, or nothing if it can (D5, D6):
    one request, its whole question stated by the settings, and the answer given as it came."""
    if not one:
        return "may give none, or several"
    found = says_uses(s, helped)
    if isinstance(found, str):
        return found
    if s.flag("retryOnFail"):
        return "may ask again"
    if not _tried(s, ANSWER):
        return "its code asks several times, or makes something of the answer"
    for h in [s, *helped]:
        for _, v in settings(h.params):
            for piece in pieces(v):
                if not CONSTANT.fullmatch(piece) and not (
                    isinstance(at := expression(piece), Path) and at.fields
                ):
                    return "a question that is worked out"
    return ""
