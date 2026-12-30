"""What n8n's own code makes true of its steps, beyond what `RULES.md` says
(state-more-of-the-steps, D1 to D4). Two promises, and no others: that a step gives one result for
each item that comes in, and what of that item it hands on unchanged.

Read from `n8n-nodes-base` and `@n8n/n8n-nodes-langchain` 3.7.5, each kind from the file it names.
In doubt there is no promise. A promise that says too much makes a list too short, so all are tried
on n8n's own code (`trial.py`), and a test holds each to what was seen.

Known, and left: where an item has a field that is itself called `json`, `markdown` hands on that
field alone. No setting shows it."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from . import kinds
from .workflow import Fields, Step, Workflow, field_path

CODE = "code"  # n8n's code gives one, whatever a service answers
SERVICE = "service"  # it gives what the service answers, which is one object by its interface
KEPT, EMPTY = "kept", "empty"
FILE = "binary"


@dataclass(frozen=True)
class Promise:
    """`json` and `files`: whether the item's fields and its files are handed on (`KEPT`), or are
    gone (`EMPTY`), but for those `changed`. None says nothing."""

    one: str | None = None
    json: str | None = None
    files: str | None = None
    changed: tuple[Fields, ...] = ()
    why: str = ""  # for having no more

    def __bool__(self) -> bool:
        return bool(self.one or self.json or self.files)


Says = Callable[[dict, Step], Promise | str]


@dataclass(frozen=True)
class Kind:
    source: str
    says: Says


def _all(one: str | None, *changed: Fields) -> Promise:
    return Promise(one, KEPT, KEPT, changed)


def _options(p: dict, *names: str) -> dict | None:
    """A group of settings; None if it is worked out, so that nothing is known of it."""
    at: Any = p
    for n in names or ("options",):
        at = at.get(n, {}) if isinstance(at, dict) else None
        if at in ("", None):
            at = {} if at == "" else at
    return at if isinstance(at, dict) else None


def _fixed(v: Any) -> bool:
    return not (isinstance(v, str) and v.startswith("="))


def _names(*of: Any) -> tuple[Fields, ...] | None:
    """The fields of these names; None if one is worked out, or cannot be read."""
    found = []
    for v in of:
        at = field_path(v) if isinstance(v, str) and v and _fixed(v) else None
        if at is None or not all(at):
            return None
        found.append(at)
    return tuple(found)


def _literal(name: Any) -> tuple[Fields, ...] | None:
    """For the steps that write a name as it stands, where others take its dots apart."""
    found = _names(name)
    return found if found and len(found[0]) == 1 else None


def _file(name: Any) -> tuple[Fields, ...] | None:
    found = _literal(name)
    return found and ((FILE, *found[0]),)


def _called(ops: dict[str, dict[str, str]], why: str) -> Says:
    """By resource and operation, for steps that hand on nothing known of what came in."""

    def says(p: dict, _: Step) -> Promise | str:
        sort = ops.get(str(p.get("resource") or ""), {}).get(str(p.get("operation") or ""))
        return Promise(sort) if sort else why

    says.ops = ops  # type: ignore[attr-defined]  # for the test that each was tried
    return says


def _none(why: str) -> Says:
    def says(p: dict, _: Step) -> str:
        return why

    says.never = True  # type: ignore[attr-defined]
    return says


MANY = "gives as many as the service answers"


def _http(p: dict, s: Step) -> Promise | str:
    options = _options(p)
    if s.version < 3 or options is None or options.get("pagination"):
        return "an old version, or settings that ask for page after page"
    response = _options(options, "response", "response")
    if response is None or not all(map(_fixed, response.values())):
        return "how the answer is taken is worked out"
    how, name = response.get("responseFormat"), response.get("outputPropertyName", "data")
    whole = response.get("fullResponse") is True
    if how == "file":
        out = _file(name)
        if out is None:
            return Promise(CODE)
        return Promise(CODE, None if whole else KEPT, KEPT, out)
    if how == "text":
        out = _literal(name)
        return Promise(CODE) if whole or out is None else Promise(CODE, EMPTY, None, out)
    return Promise(CODE) if whole else "takes a list that is answered apart"


def _sheets(p: dict, s: Step) -> Promise | str:
    if s.version < 4 or p.get("resource", "sheet") != "sheet":
        return "an old version, or no rows"
    if p.get("operation") not in ("append", "appendOrUpdate"):
        return "gives the rows that it finds or changes, which may be none"
    columns = _options(p, "columns")
    mode = columns and columns.get("mappingMode")
    if mode == "defineBelow":
        return Promise(CODE)
    return _all(CODE) if mode == "autoMapInputData" else "how the row is filled is not known"


def _gmail(p: dict, s: Step) -> Promise | str:
    of, op = p.get("resource"), p.get("operation")
    if of == "message" and op == "delete":
        return Promise(CODE)
    sent = {"message": ("send", "reply"), "draft": ("create",)}
    more = {"message": ("get", "addLabels", "removeLabels", "markAsRead", "markAsUnread")}
    if op in sent.get(str(of), ()) or (s.version >= 2 and op in more.get(str(of), ())):
        return Promise(SERVICE)
    return "waits for a person's answer, and may hand that on" if op == "sendAndWait" else MANY


def _respond(p: dict, s: Step) -> Promise | str:
    if s.version == 1.3 or p.get("enableResponseOutput") not in (None, False):
        return "has a second way out"
    return _all(CODE)


def _drive(p: dict, s: Step) -> Promise | str:
    of, op = p.get("resource"), p.get("operation")
    if s.version < 3:
        return "an old version"
    if of == "file" and op == "download":
        options = _options(p)
        name = _file(options.get("binaryPropertyName") or "data") if options is not None else None
        return Promise(CODE, KEPT, KEPT, name) if name else Promise(CODE, KEPT)
    if (of, op) == ("file", "deleteFile"):
        return Promise(CODE)
    if (of == "file" and op in ("upload", "copy", "move")) or (of, op) == ("folder", "create"):
        return Promise(SERVICE)
    return MANY


def _data_table(p: dict, s: Step) -> Promise | str:
    if (p.get("resource"), p.get("operation")) == ("table", "create"):
        return Promise(SERVICE)
    if (p.get("resource"), p.get("operation")) != ("row", "insert"):
        return "gives the rows that it finds, changes or removes"
    options = _options(p)
    if options is None or options.get("optimizeBulk") not in (None, False):
        return "gives one count for all rows"
    return Promise(SERVICE)


def _notion(p: dict, s: Step) -> Promise | str:
    of, op = p.get("resource"), p.get("operation")
    once = (of, op) in (
        ("databasePage", "create"), ("page", "create"), ("databasePage", "update"))  # fmt: skip
    if s.version >= 2:
        once = once or (of, op) in (("databasePage", "get"), ("page", "archive"))
    if s.version >= 3:
        return "a version that was not read"
    return Promise(SERVICE) if once else MANY


def _telegram(p: dict, s: Step) -> Promise | str:
    of, op = p.get("resource"), p.get("operation")
    if op == "sendAndWait":
        return "waits for a person's answer, and may hand that on"
    sent = ("sendMessage", "sendPhoto", "sendAudio", "sendVideo", "sendDocument", "sendChatAction",
            "deleteMessage", "editMessageText")  # fmt: skip
    if (of == "message" and op in sent) or (of, op) == ("file", "get"):
        return Promise(SERVICE)
    return MANY


def _extract(p: dict, s: Step) -> Promise | str:
    op, options = p.get("operation"), _options(p)
    if op not in ("text", "binaryToPropery", "fromJson", "xml", "pdf"):
        return "gives one for each row of the file"
    if options is None or not _fixed(options.get("keepSource")):
        return Promise(CODE)
    keep = options.get("keepSource")
    file, to = _file(p.get("binaryPropertyName")), _names(p.get("destinationKey"))
    files = (KEPT, () if keep in ("binary", "both") else file)
    if files[1] is None:
        files = (None, ())
    json = None if op == "pdf" or to is None else KEPT if keep in ("json", "both") else EMPTY
    return Promise(CODE, json, files[0], (*files[1], *(to if json else ())))


def _convert(p: dict, s: Step) -> Promise | str:
    if p.get("operation") not in ("toText", "toBinary"):
        return "gives one file for all"
    to = _file(p.get("binaryPropertyName"))
    return Promise(CODE, EMPTY, EMPTY, to) if to else Promise(CODE, EMPTY)


def _calendar(p: dict, s: Step) -> Promise | str:
    of, op = p.get("resource"), p.get("operation")
    if of == "event" and op in ("create", "update"):
        return Promise(SERVICE)
    if (of, op) == ("event", "delete"):
        return Promise(CODE)
    options = _options(p)
    if (of, op) == ("calendar", "availability") and options is not None and (
        options.get("outputFormat", "availability") == "availability"
    ):  # fmt: skip
        return Promise(CODE)
    return MANY


def _html(p: dict, s: Step) -> Promise | str:
    if p.get("operation") == "generateHtmlTemplate":
        return Promise(CODE)
    if p.get("operation") == "extractHtmlContent" and p.get("sourceData") == FILE:
        return Promise(CODE)
    return "gives one for each page of a list, or one for all"


def _compression(p: dict, s: Step) -> Promise | str:
    if p.get("operation") == "decompress":
        return Promise(CODE, KEPT)
    how, to = p.get("outputFormat"), _file(p.get("binaryPropertyOutput"))
    if p.get("operation") != "compress" or how not in ("zip", "tar", "targz", "gzip"):
        return "what it does is worked out"
    return Promise(CODE, KEPT, EMPTY, to) if to and how != "gzip" else Promise(CODE, KEPT)


def _image(p: dict, s: Step) -> Promise | str:
    options = _options(p)
    if s.version < 2 or options is None:
        return "an old version"
    if p.get("operation") not in ("resize", "rotate", "border", "information"):
        return "not read"
    if p.get("operation") == "information":
        return Promise(CODE)  # it hands on what it found out of the image
    file = _file(options.get("destinationKey", p.get("dataPropertyName")))
    return Promise(CODE, KEPT, KEPT if file else None, file or ())


def _markdown(p: dict, s: Step) -> Promise | str:
    to = _names(p.get("destinationKey"))
    return Promise(CODE, KEPT, EMPTY, to) if to else Promise(CODE)


def _duplicates(p: dict, s: Step) -> Promise | str:
    options = _options(p)
    if s.version >= 2 and p.get("operation") not in (
        "removeDuplicateInputItems", "removeItemsSeenInPreviousExecutions"
    ):  # fmt: skip
        return "not read"
    if options is None or options.get("removeOtherFields") not in (None, False):
        return "hands on the compared fields alone"
    return _all(None)


def _workflow(p: dict, s: Step) -> Promise | str:
    options = _options(p)
    if options is not None and options.get("waitForSubWorkflow") is False:
        inputs = _options(p, "workflowInputs")  # these are written over what came in
        plain = inputs is not None and not inputs.get("value") and not inputs.get("schema")
        return _all(CODE) if s.version < 1.2 or plain else Promise(CODE, None, KEPT)
    return "gives what the other workflow gives"


def _disk(p: dict, s: Step) -> Promise | str:
    if p.get("operation") != "write":
        return "gives one for each file that it finds"
    return _all(CODE, ("fileName",))


# ── Steps that hold a model ──


def _parsed(s: Step) -> bool:
    return any(h.short.startswith("outputParser") for h in s.helpers)


def _agent(p: dict, s: Step) -> Promise | str:
    return Promise(CODE) if s.version >= 2 else "an old version"


def _chain(p: dict, s: Step) -> Promise | str:
    if _parsed(s) or p.get("hasOutputParser") not in (None, False):
        return "gives one for each thing in a list that the model wrote"
    return Promise(CODE)


def _openai(p: dict, s: Step) -> Promise | str:
    of, op, options = p.get("resource"), p.get("operation"), _options(p)
    if (of, op) in (("image", "analyze"), ("audio", "transcribe"), ("audio", "generate")):
        return Promise(CODE)
    if (of, op) == ("text", "response") and s.version >= 2:
        return Promise(SERVICE)
    if (of, op) == ("text", "message") and s.version < 2 and options is not None and (
        options.get("n") in (None, 1) or p.get("simplify") is False
    ):  # fmt: skip
        return Promise(SERVICE)
    return "gives as many as it was asked to write"


def _gemini(p: dict, s: Step) -> Promise | str:
    options = _options(p)
    if (p.get("resource"), p.get("operation")) != ("text", "message") or options is None:
        return "not read"
    if p.get("simplify") is False:
        return Promise(CODE)
    one = options.get("candidateCount") in (None, 1)
    return Promise(SERVICE) if one else "gives as many as it was asked to write"


_BASE = "n8n-nodes-base/dist/nodes/"
_CHAIN = "@n8n/n8n-nodes-langchain/dist/nodes/"
_ROWS = "gives the rows that the database answers with"
_ONCE = {"create": SERVICE, "update": SERVICE}

KINDS: dict[str, Kind] = {
    k: Kind((_CHAIN if chain else _BASE) + source, says)
    for chain, of in (
        (False, {
            "httpRequest": ("HttpRequest/V3/HttpRequestV3.node.js", _http),
            "googleSheets": ("Google/Sheet/v2/actions/router.js", _sheets),
            "gmail": ("Google/Gmail/v2/GmailV2.node.js", _gmail),
            "telegram": ("Telegram/Telegram.node.js", _telegram),
            "slack": ("Slack/V2/SlackV2.node.js", _called(
                {"message": {"post": SERVICE, "update": SERVICE}}, MANY)),
            "respondToWebhook": ("RespondToWebhook/RespondToWebhook.node.js", _respond),
            "googleDrive": ("Google/Drive/v2/actions/router.js", _drive),
            "dataTable": ("DataTable/actions/router.js", _data_table),
            "emailSend": ("EmailSend/v2/send.operation.js", lambda p, s: (
                Promise(CODE) if s.version >= 2 and p.get("operation") == "send" else
                "waits for a person's answer, or an old version")),
            "extractFromFile": ("Files/ExtractFromFile/actions/moveTo.operation.js", _extract),
            "convertToFile": ("Files/ConvertToFile/ConvertToFile.node.js", _convert),
            "readWriteFile": ("Files/ReadWriteFile/actions/write.operation.js", _disk),
            "notion": ("Notion/v2/NotionV2.node.js", _notion),
            "hubspot": ("Hubspot/V2/HubspotV2.node.js", _called(
                {"contact": {"upsert": SERVICE}, "deal": _ONCE, "engagement": {"create": SERVICE}},
                MANY)),
            "jira": ("Jira/Jira.node.js", _called(
                {"issue": {"create": SERVICE}, "issueComment": {"add": SERVICE}}, MANY)),
            "googleDocs": ("Google/Docs/GoogleDocs.node.js", _called(
                {"document": {**_ONCE, "get": SERVICE}}, MANY)),
            "googleCalendar": ("Google/Calendar/GoogleCalendar.node.js", _calendar),
            "twilio": ("Twilio/Twilio.node.js", _called(
                {"sms": {"send": CODE}, "call": {"make": CODE}}, MANY)),
            "github": ("Github/Github.node.js", _called(
                {"file": {"create": SERVICE, "edit": SERVICE},
                 "issue": {"create": SERVICE, "createComment": SERVICE}}, MANY)),
            "airtable": ("Airtable/v2/actions/record/create.operation.js", lambda p, s: (
                Promise(SERVICE) if s.version >= 2 and p.get("resource") == "record"
                and p.get("operation") in ("create", "get") else MANY)),
            "discord": ("Discord/v2/DiscordV2.node.js", lambda p, s: (
                Promise(SERVICE) if s.version >= 2 and (p.get("operation") == "sendLegacy" or (
                    p.get("resource"), p.get("operation")) in (
                    ("channel", "create"), ("message", "send"))) else MANY)),
            "wordpress": ("Wordpress/Wordpress.node.js", _called({"post": _ONCE}, MANY)),
            "linkedIn": ("LinkedIn/LinkedIn.node.js", _called(
                {"post": {"create": SERVICE}}, MANY)),
            "html": ("Html/Html.node.js", _html),
            "markdown": ("Markdown/Markdown.node.js", _markdown),
            "compression": ("Compression/Compression.node.js", _compression),
            "editImage": ("EditImage/v2/actions/router.js", _image),
            "executeWorkflow": (
                "ExecuteWorkflow/ExecuteWorkflow/ExecuteWorkflow.node.js", _workflow),
            "limit": ("Transform/Limit/Limit.node.js", lambda p, s: _all(None)),
            "removeDuplicates": ("Transform/RemoveDuplicates/utils.js", _duplicates),
            "form": ("Form/Form.node.js", _none(
                "waits for a visitor, whose request it is resumed by")),
            "merge": ("Merge/v3/actions/router.js", _none(
                "mixes several streams, or drops what has no match")),
            "splitOut": ("Transform/SplitOut/SplitOut.node.js", _none("gives one for each part")),
            "aggregate": ("Transform/Aggregate/Aggregate.node.js", _none("gives one for all")),
            "summarize": ("Transform/Summarize/Summarize.node.js", _none("gives one for a group")),
            "supabase": ("Supabase/Supabase.node.js", _none(_ROWS)),
            "postgres": ("Postgres/v2/actions/router.js", _none(_ROWS)),
            "rssFeedRead": ("RssFeedRead/RssFeedRead.node.js", _none("gives one for each entry")),
        }),
        (True, {
            "agent": ("agents/Agent/Agent.node.js", _agent),
            "chainLlm": ("chains/ChainLLM/ChainLlm.node.js", _chain),
            "openAi": ("vendors/OpenAi/OpenAi.node.js", _openai),
            "informationExtractor": (
                "chains/InformationExtractor/InformationExtractor.node.js",
                lambda p, s: Promise(CODE)),
            "chainSummarization": (
                "chains/ChainSummarization/V2/ChainSummarizationV2.node.js",
                lambda p, s: Promise(CODE) if s.version >= 2 else "an old version"),
            "googleGemini": ("vendors/GoogleGemini/actions/router.js", _gemini),
            "vectorStoreSupabase": (
                "vector_store/VectorStoreSupabase/VectorStoreSupabase.node.js",
                _none("gives one for each piece of a document")),
        }),
    )
    for k, (source, says) in of.items()
}  # fmt: skip

# Kinds that `RULES.md` already speaks for, read again by entry 09's authors. They are tried like
# the rest, and keep their old promises. `html` had one that gave too much, and is above.
OLD = {"set", "if", "switch", "filter", "wait", "stopAndError", "noOp"} | kinds.EACH - set(KINDS)


def _otherwise_run(s: Step) -> bool:
    """Whether n8n changes what a step gives: it goes on after an error, gives something always, or
    takes the first item alone (D2)."""
    return bool(
        s.flag("onError") not in (None, "stopWorkflow")
        or any(map(s.flag, ("continueOnFail", "alwaysOutputData", "executeOnce")))
    )


def of(s: Step, w: Workflow | None = None) -> Promise:
    """What may be said of a step, and if nothing, why."""
    if s.off or s.short not in KINDS or not s.type.startswith(("n8n-nodes-base.", "@n8n/n8n-")):
        return Promise(why="not read")
    if _otherwise_run(s):
        return Promise(why="n8n changes what it gives: after an error, always, or once")
    if w is not None and w.files_within:
        return Promise(why="the workflow keeps its files among the fields")
    chat = w is not None and any(t.short == "chatTrigger" for t in w.steps.values())
    if chat and s.short == "respondToWebhook":
        return Promise(why="may wait for the next message of a chat")
    said = KINDS[s.short].says(s.params, s)
    return Promise(why=said) if isinstance(said, str) else said
