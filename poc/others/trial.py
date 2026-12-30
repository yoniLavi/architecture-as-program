"""The promises, tried on n8n's own published code (state-more-of-the-steps, D5).

    python -m poc.others.trial        # → poc/others/records/trial.json; no network, no model
    python -m poc.others.trial gmail  # one kind, to look at

Each step's own `execute` runs under Node, in n8n's own execution context, on items of ours and with
answers of ours in place of the services. It needs the published packages under `var/others/run`, so
it is no build step. The record holds what came in and what came out, and a test holds the table of
promises to it."""

from __future__ import annotations

import base64
import gzip
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import astuple, dataclass, field
from itertools import product
from pathlib import Path
from typing import Any

from . import definitions, promises
from .promises import CODE, EMPTY, FILE, KEPT, Promise
from .sample import RECORDS, VAR, write
from .workflow import Computed, Step, Workflow, read

RUN = VAR / "run"
RECORD = RECORDS / "trial.json"
BASE, CHAIN = "n8n-nodes-base", "@n8n/n8n-nodes-langchain"
WORKERS = 4
# The settings that a promise may rest on. No other is kept, since their defaults are n8n's.
READ = ("resource", "operation", "options", "columns", "binaryPropertyName", "destinationKey",
        "dataPropertyName", "binaryPropertyOutput", "outputFormat", "sourceData", "simplify",
        "enableResponseOutput", "hasOutputParser", "workflowInputs", "resume")  # fmt: skip

PNG = ("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5Erk"
       "Jggg==")  # fmt: skip


def _pdf() -> str:
    objects = [
        "<</Type/Catalog/Pages 2 0 R>>",
        "<</Type/Pages/Kids[3 0 R]/Count 1>>",
        "<</Type/Page/Parent 2 0 R/MediaBox[0 0 99 99]/Contents 4 0 R/Resources<<>>>>",
        "<</Length 0>>stream\n\nendstream",
    ]
    out, at = "%PDF-1.4\n", []
    for i, o in enumerate(objects, 1):
        at.append(len(out))
        out += f"{i} 0 obj{o}endobj\n"
    table = "".join(f"{n:010d} 00000 n \n" for n in at)
    out += f"xref\n0 5\n0000000000 65535 f \n{table}trailer<</Size 5/Root 1 0 R>>\n"
    out += f"startxref\n{out.index('xref')}\n%%EOF"
    return base64.b64encode(out.encode()).decode()


def _text(t: str) -> str:
    return base64.b64encode(t.encode()).decode()


CONTENT = {
    "text": (_text("some words"), "text/plain", "txt"),
    "json": (_text('{"q": [1, 2]}'), "application/json", "json"),
    "page": (_text("<p>one</p><p>two</p>"), "text/html", "html"),
    "rows": (_text("a,b\n1,2\n3,4\n"), "text/csv", "csv"),
    "zipped": (
        base64.b64encode(gzip.compress(b"some words", mtime=0)).decode(),
        "application/gzip",
        "gz",
    ),
    "image": (PNG, "image/png", "png"),
    "pdf": (_pdf(), "application/pdf", "pdf"),
}


def items(n: int, content: str = "text") -> list[dict]:
    """Items with fields and files that no step knows of, no two alike."""
    data, mime, ext = CONTENT[content]
    file = {"data": data, "mimeType": mime, "fileExtension": ext}
    return [
        {
            "json": {"a": f"a{i}", "n": i, "yes": i % 2 == 0, "deep": {"er": f"d{i}", "x": [i]},
                     "page": f"<p>{i}</p>", "pages": [f"<p>{i}</p>", "<p>z</p>"],
                     "coded": _text(f"c{i}"), "none": None,
                     "unsaid": f"unsaid-{i}"},  # no setting names it, so none may send it
            FILE: {"data": {**file, "fileName": f"f{i}.{ext}"},
                   "other": {**file, "fileName": f"unsaid-{i}.{ext}"}},
        }
        for i in range(n)
    ]  # fmt: skip


USUAL = {"id": "x1", "name": "made up", "ok": True}
FORMS: dict[str, Any] = {
    "usual": USUAL,
    "empty": {},
    "more": {**USUAL, "a": "theirs", "parts": [1, 2], "data": {"list": [{"q": 1}, {"q": 2}]}},
    # What an interface that answers with one object never sends: only `CODE` is held to these.
    "list": [{"q": 1}, {"q": 2}],
    "none": [],
}


@dataclass
class Case:
    kind: str
    params: dict
    answers: list[dict] = field(default_factory=list)  # for a request that asks for something else
    usual: dict | None = None  # where the service's answer has a form that the step takes apart
    content: str = "text"
    versions: tuple[float, ...] = ()  # all that the promise is made for, if none are named
    lists: bool = True  # whether a `CODE` promise is also tried on answers that are a list
    shows: str = ""  # for settings that a condition leaves out: what then goes wrong
    package: str = BASE
    parser: bool = False
    fails: bool = False  # whether it may fail on the usual answer, which breaks no promise

    @property
    def type(self) -> str:
        return f"{self.package}.{self.kind}"


def _ref(v: str) -> dict:
    return {"__rl": True, "mode": "id", "value": v}


def _op(resource: str, operation: str, **more: Any) -> dict:
    return {"resource": resource, "operation": operation, **more}


A = "={{ $json.a }}"


def _cases() -> list[Case]:
    own = {"authentication": "oAuth2"}
    who = _ref("c@x.example")

    def web(how: dict | None, **more: Any) -> dict:
        options = {"response": {"response": how}} if how is not None else {}
        return {"url": "http://x.example/", "options": {**options, **more}}

    page = {"at": ".", "headers": {"content-type": "application/json"}}
    whole = [{**page, "gives": [{"q": 1}, {"q": 2}]}]
    sheet = {"documentId": _ref("d1"), "sheetName": {**_ref("gid=0"), "mode": "list", "value": 0}}

    def rows(mode: str, op: str, **more: Any) -> dict:
        value = {"a": A, "b": "b"} if mode == "defineBelow" else {}
        schema = [{"id": c, "displayName": c, "type": "string", "required": False, "display": True,
                   "canBeUsedToMatch": True} for c in ("a", "b")]  # fmt: skip
        columns = {"mappingMode": mode, "value": value, "schema": schema, "matchingColumns": ["a"]}
        return _op("sheet", op, **sheet, columns=columns, options=more)

    meta = {"at": r"GET .*spreadsheets/d1(\?|$)",
            "gives": {"sheets": [{"properties": {"sheetId": 0, "title": "S",
                      "gridProperties": {"rowCount": 9, "columnCount": 9}}}]}}  # fmt: skip
    full = [
        meta,
        {"at": "GET .*values", "gives": {"values": [["a", "b"], ["a0", "z"], ["q", "r"]]}},
    ]
    bare = [meta, {"at": "GET .*values", "gives": {}}]
    notion = [{"at": "GET .*/databases", "gives": {"properties": {"Name": {"type": "title"}}}}]
    page_ = {
        "object": "page",
        "id": "p1",
        "parent": {"type": "database_id"},
        "url": "http://p/",
        "properties": {"Name": {"id": "t", "type": "title", "title": [{"plain_text": "n"}]}},
    }
    slack = {"ok": True, "channel": "C1", "ts": "1", "message": {"text": "t"}}
    gemini = {"candidates": [{"content": {"parts": [{"text": "t"}]}}]}
    chat = {"id": "c", "choices": [{"index": 0, "message": {"role": "assistant", "content": "t"}}]}
    said = {
        "id": "r",
        "status": "completed",
        "output": [
            {
                "type": "message",
                "role": "assistant",
                "content": [{"type": "output_text", "text": "t"}],
            }
        ],
    }
    two = {**chat, "choices": chat["choices"] * 2}
    to = {"chatId": "1", "additionalFields": {"appendAttribution": False}}
    drive = {"fileId": _ref("f1"), "driveId": _ref("My Drive"), "folderId": _ref("root")}
    one = {**_ref("1"), "mode": "list"}
    issue = {"project": one, "issueType": one, "summary": A}
    repo = {"owner": _ref("o"), "repository": _ref("r")}
    air = {"base": _ref("b"), "table": _ref("t")}
    guild = {"guildId": _ref("1"), "channelId": _ref("2"), "sendTo": "channel"}
    cond = {"options": {"caseSensitive": True, "version": 2, "typeValidation": "strict"},
            "combinator": "and", "conditions": [{"id": "1", "leftValue": A, "rightValue": "a0",
             "operator": {"type": "string", "operation": "equals"}}]}  # fmt: skip
    table = {"dataTableId": _ref("t1")}
    row = {"mappingMode": "defineBelow", "value": {"a": A}, "matchingColumns": [],
           "schema": [{"id": "a", "displayName": "a", "type": "string", "required": False,
                       "display": True, "defaultMatch": False}]}  # fmt: skip
    ask = {"content": "q", "role": "user"}

    def c(kind: str, params: dict, **more: Any) -> Case:
        return Case(kind, params, **more)

    def m(kind: str, params: dict, **more: Any) -> Case:
        return Case(kind, params, package=CHAIN, **more)

    return [
        c("httpRequest", web({"responseFormat": "file"})),
        c("httpRequest", web({"responseFormat": "file", "outputPropertyName": "got"})),
        c("httpRequest", web({"responseFormat": "file", "neverError": True})),
        c("httpRequest", web({"responseFormat": "file", "fullResponse": True})),
        c("httpRequest", web({"responseFormat": "text"})),
        c("httpRequest", web({"responseFormat": "text", "outputPropertyName": "got"})),
        c("httpRequest", web({"responseFormat": "text", "fullResponse": True})),
        c("httpRequest", web({"fullResponse": True}), answers=whole),
        c("httpRequest", web({"fullResponse": True, "responseFormat": "json"}), answers=whole),
        c("httpRequest", web(None), answers=whole, versions=(3, 4.2),
          shows="a list that is answered is taken apart"),
        c("httpRequest", web({"responseFormat": "json"}), answers=whole, versions=(4.2,),
          shows="a list that is answered is taken apart"),
        *[c("googleSheets", rows(mode, op, **more), answers=held, lists=False, fails=held is bare)
          for mode in ("defineBelow", "autoMapInputData") for op in ("append", "appendOrUpdate")
          for held in (full, bare)
          for more in ({}, {"handlingExtraData": "ignoreIt"}, {"useAppend": True})],
        c("googleSheets", rows("defineBelow", "update"), answers=full, versions=(4.5,),
          shows="a row that is not found gives nothing"),
        *[c("gmail", {**_op("message", op), "messageId": "m1", "sendTo": "a@x.example",
                      "subject": A, "message": "m", "labelIds": ["L"], "toList": ["a@x.example"],
                      "includeHtml": False, "emailType": "text"},
            usual={"id": "m1", "threadId": "t1", "labelIds": ["L"], "payload": {"headers": [
                {"name": "From", "value": "a@x.example"}, {"name": "Message-ID", "value": "1"}]}},
            answers=[{"at": "GET .*/labels", "gives": {"labels": [{"id": "L", "name": "l"}]}},
                     {"at": "GET .*/profile", "gives": {"emailAddress": "me@x.example"}}])
          for op in ("send", "reply", "addLabels", "removeLabels", "markAsRead", "markAsUnread",
                     "delete", "get")],
        c("gmail", {**_op("draft", "create"), "subject": A, "message": "m", "includeHtml": False}),
        *[c("telegram", _op("message", op, **to, text=A, file="f", messageId="1", action="typing",
                            messageType="message"),
            usual={"ok": True, "result": {"message_id": 1}})
          for op in ("sendMessage", "sendPhoto", "sendAudio", "sendVideo", "sendDocument",
                     "sendChatAction", "deleteMessage", "editMessageText")],
        c("telegram", _op("file", "get", fileId="f1", download=False),
          usual={"ok": True, "result": {"file_id": "f1", "file_path": "p/q.txt"}}),
        c("telegram", _op("file", "get", fileId="f1", download=True),
          usual={"ok": True, "result": {"file_id": "f1", "file_path": "p/q.txt"}}),
        c("telegram", _op("chat", "administrators", chatId="1"), versions=(1.2,),
          usual={"ok": True, "result": [{"q": 1}, {"q": 2}]}, shows="gives one for each person"),
        c("slack", _op("message", "post", select="channel", channelId=_ref("C1"), text=A,
                       channel="C1", messageType="text", otherOptions={}), usual=slack),
        c("slack", _op("message", "update", channelId=_ref("C1"), text=A, ts="1",
                       messageType="text", updateFields={}, otherOptions={}), usual=slack),
        *[c("respondToWebhook", {"respondWith": how, "responseBody": '{"q": 1}', "options": {},
                                 "redirectURL": "http://x/"})
          for how in ("firstIncomingItem", "allIncomingItems", "json", "text", "noData",
                      "redirect", "binary")],
        c("googleDrive", _op("file", "download", **drive),
          answers=[{"at": r"GET .*files/f1", "gives": {"mimeType": "text/plain", "name": "f"}}]),
        c("googleDrive", _op("file", "download", **drive, options={"binaryPropertyName": "got"}),
          answers=[{"at": r"GET .*files/f1", "gives": {"mimeType": "text/plain", "name": "f"}}]),
        *[c("googleDrive", _op("file", op, **drive, inputDataFieldName="data", name=A, options={}))
          for op in ("upload", "copy", "move", "deleteFile")],
        c("googleDrive", _op("folder", "create", **drive, name=A, options={})),
        c("googleDrive", _op("fileFolder", "search", queryString="q", filter={}, options={}),
          usual={"files": [{"q": 1}, {"q": 2}]}, versions=(3,), shows="gives one for each found"),
        c("dataTable", _op("row", "insert", **table, columns=row, options={})),
        c("dataTable", _op("row", "insert", **table, columns=row, options={"optimizeBulk": True}),
          versions=(1.1,), shows="gives one count for all rows"),
        c("dataTable", _op("table", "create", tableName=A, options={},
                           columns={"column": [{"name": "a", "type": "string"}]})),
        c("emailSend", _op("email", "send", fromEmail="a@x.example", toEmail="b@x.example",
                           subject=A, emailFormat="text", text="t", options={})),
        *[c("extractFromFile", {"operation": op, "binaryPropertyName": "data",
                                "destinationKey": key,
                                "options": {"keepSource": keep} if keep else {}}, content=content)
          for op, content in (("text", "text"), ("binaryToPropery", "text"), ("fromJson", "json"),
                              ("xml", "page"), ("pdf", "pdf"))
          for key in (("data", "to.here") if op != "pdf" else ("data",))
          for keep in (None, "json", "binary", "both")],
        c("extractFromFile", {"operation": "csv", "binaryPropertyName": "data", "options": {}},
          content="rows", versions=(1,), shows="gives one for each row"),
        *[c("convertToFile", {"operation": op, "sourceProperty": prop, "binaryPropertyName": name,
                              "options": {}})
          for op, prop in (("toText", "a"), ("toBinary", "coded")) for name in ("data", "got")],
        c("convertToFile", {"operation": "csv", "binaryPropertyName": "data", "options": {}},
          versions=(1.1,), shows="gives one file for all"),
        c("readWriteFile", {"operation": "write", "fileName": "/x/f", "dataPropertyName": "data",
                            "options": {}}),
        *[c("notion", {**_op("databasePage", op), "databaseId": _ref("a" * 32), "title": A,
                       "pageId": _ref("b" * 32), "simple": simple, "propertiesUi": {},
                       "options": {}}, answers=notion, usual=page_)
          for op in ("create", "update", "get") for simple in (True, False)],
        *[c("notion", {**_op("page", op), "pageId": _ref("b" * 32), "title": A, "simple": simple,
                       "options": {}}, usual=page_)
          for op in ("create", "archive") for simple in (True, False)],
        c("hubspot", _op("contact", "upsert", email="a@x.example", additionalFields={}, options={}),
          usual={"vid": 1, "isNew": True}),
        *[c("hubspot", _op("deal", op, stage="s", dealId=_ref("1"), additionalFields={},
                           updateFields={}), usual={"dealId": 1}) for op in ("create", "update")],
        c("hubspot", _op("engagement", "create", type="task", metadata={"subject": "s"},
                           additionalFields={}),
          usual={"engagement": {"id": 1}}),
        c("jira", _op("issue", "create", **issue, additionalFields={}), usual={"id": "1"},
          answers=[{"at": "GET .*issuetype", "gives": []}]),
        c("jira", _op("issueComment", "add", issueKey="K-1", comment=A, options={})),
        c("googleDocs", {**own, **_op("document", "create", title=A, folderId="root",
                                                   driveId="d")}),
        c("googleDocs", {**_op("document", "get", documentURL="d1", simple=False), **own}),
        *[c("googleDocs", {**own, **_op("document", "update", documentURL="d1", simple=simple,
                              updateFields={}, actionsUi={"actionFields": [{
                                "object": "text", "action": "insert",
                                "locationChoice": "endOfSegmentLocation", "insertSegment": "body",
                                "text": A}]})},
            usual={"replies": [{}], "documentId": "d1"}) for simple in (True, False)],
        *[c("googleCalendar", _op("event", op, calendar=who, eventId="e", additionalFields={},
                                  start="2026-01-01T00:00:00Z", end="2026-01-01T01:00:00Z",
                                  updateFields={"summary": A}, options={}))
          for op in ("create", "update", "delete")],
        c("googleCalendar", _op("calendar", "availability", calendar=who, options={},
                                timeMin="2026-01-01T00:00:00Z", timeMax="2026-01-01T01:00:00Z"),
          usual={"calendars": {"c@x.example": {"busy": []}}}, lists=False),
        c("twilio", _op("sms", "send", **{"from": "1", "to": "2"}, message=A)),
        c("twilio", _op("call", "make", **{"from": "1", "to": "2"}, message=A)),
        c("github", _op("file", "create", **repo, filePath="p", fileContent=A, commitMessage="m")),
        c("github", _op("file", "edit", **repo, filePath="p", fileContent=A, commitMessage="m"),
          usual={"sha": "s"}),
        c("github", _op("issue", "create", **repo, title=A, body="b", labels=[], assignees=[])),
        c("github", _op("issue", "createComment", **repo, issueNumber=1, body=A)),
        c("airtable", _op("record", "create", **air, options={}, columns=row),
          usual={"id": "r", "fields": {"a": "q"}}),
        c("airtable", _op("record", "get", **air, id="r", options={}),
          usual={"id": "r", "fields": {"a": "q"}}),
        c("discord", {"authentication": "webhook", "operation": "sendLegacy", "content": A,
                      "options": {}}),
        c("discord", _op("channel", "create", **guild, name=A, type="0", options={})),
        c("discord", _op("message", "send", **guild, content=A, options={}),
          usual={"id": "1"}, answers=[{"at": "GET .*/channels", "gives": {"id": "2",
                                                                          "guild_id": "1"}}]),
        c("wordpress", _op("post", "create", title=A, additionalFields={})),
        c("wordpress", _op("post", "update", postId="1", updateFields={"title": A})),
        c("linkedIn", _op("post", "create", postAs="person", person="p", text=A,
                          shareMediaCategory="NONE", additionalFields={})),
        c("html", {"operation": "generateHtmlTemplate", "html": "<p>x</p>"}),
        c("html", {"operation": "extractHtmlContent", "sourceData": "binary", "content": "page",
                   "dataPropertyName": "data", "options": {}, "extractionValues": {"values": [
                       {"key": "k", "cssSelector": "p", "returnValue": "text"}]}}, content="page"),
        c("html", {"operation": "extractHtmlContent", "sourceData": "json", "options": {},
                   "dataPropertyName": "pages", "extractionValues": {"values": [
                       {"key": "k", "cssSelector": "p", "returnValue": "text"}]}},
          versions=(1, 1.2), shows="gives one for each page of a list"),
        c("html", {"operation": "convertToHtmlTable", "options": {}}, versions=(1.2,),
          shows="gives one for all"),
        *[c("markdown", {"mode": mode, "html": "={{ $json.page }}", "markdown": A,
                         "destinationKey": key, "options": {}})
          for mode in ("htmlToMarkdown", "markdownToHtml") for key in ("data", "to.here", "a")],
        *[c("compression", {"operation": "compress", "binaryPropertyName": "data",
                            "outputFormat": how, "fileName": "f", "binaryPropertyOutput": "got"})
          for how in ("zip", "gzip")],
        c("compression", {"operation": "decompress", "binaryPropertyName": "data",
                          "outputPrefix": "got_"}, content="zipped"),
        *[c("editImage", {"operation": op, "dataPropertyName": "data", "width": 2, "height": 2,
                          "blur": 1, "sigma": 1, "rotate": 90, "borderWidth": 1, "borderHeight": 1,
                          "options": more}, content="image")
          for op in ("resize", "border", "rotate", "information")
          for more in ({}, {"destinationKey": "got"})],
        *[c("executeWorkflow", {"source": "database", "workflowId": _ref("w2"), "mode": mode,
                                "options": {"waitForSubWorkflow": False}})
          for mode in ("once", "each")],
        *[c("executeWorkflow", {"source": "database", "workflowId": _ref("w2"), "mode": mode,
                                "options": {"waitForSubWorkflow": False}, "workflowInputs": {
                                    "mappingMode": "defineBelow", "value": {"a": "over"},
                                    "schema": [{"id": "a", "type": "string"}]}})
          for mode in ("once", "each")],
        c("executeWorkflow", {"source": "database", "workflowId": _ref("w2"), "mode": "once",
                              "options": {}}, versions=(1.2,),
          shows="gives what the other workflow gives"),
        c("limit", {"maxItems": 2, "keep": "firstItems"}),
        c("limit", {"maxItems": 2, "keep": "lastItems"}),
        c("removeDuplicates", {"operation": "removeDuplicateInputItems", "compare": "allFields",
                               "options": {}}),
        c("removeDuplicates", {"operation": "removeDuplicateInputItems", "options": {},
                               "compare": "selectedFields", "fieldsToCompare": "yes"}),
        c("removeDuplicates", {"operation": "removeDuplicateInputItems", "fieldsToCompare": "yes",
                               "compare": "selectedFields", "options": {"removeOtherFields": True}},
          versions=(1.1, 2), shows="hands on the compared fields alone"),
        c("removeDuplicates", {"compare": "selectedFields", "fieldsToCompare": "yes",
                               "options": {}}, versions=(1, 1.1)),
        c("removeDuplicates", {"operation": "removeItemsSeenInPreviousExecutions", "options": {},
                               "logic": "removeItemsWithAlreadySeenKeyValues", "dedupeValue": A},
          versions=(2,)),
        # ── Kinds of which `RULES.md` already spoke ──
        c("set", {"assignments": {"assignments": [
            {"id": "1", "name": "q", "value": A, "type": "string"}]}, "options": {}}),
        c("set", {"fields": {"values": [{"name": "q", "stringValue": A}]}, "options": {}}),
        c("set", {"values": {"string": [{"name": "q", "value": A}]}, "options": {}}),
        c("if", {"conditions": cond, "options": {}}, versions=(2, 2.2, 2.3)),
        c("if", {"conditions": {"string": [{"value1": A, "value2": "a0"}]}}, versions=(1,)),
        c("filter", {"conditions": cond, "options": {}}, versions=(2, 2.2, 2.3)),
        c("switch", {"rules": {"values": [{"conditions": cond}]}, "options": {}},
          versions=(3, 3.2, 3.4)),
        c("wait", {"resume": "timeInterval", "amount": 0, "unit": "seconds"}),
        c("noOp", {}),
        c("crypto", {"action": "hash", "type": "MD5", "value": A, "dataPropertyName": "q"}),
        c("crypto", {"action": "generate", "dataPropertyName": "q", "encodingType": "uuid"}),
        c("dateTime", {"operation": "getCurrentDate", "outputFieldName": "q", "options": {}},
          versions=(2,)),
        c("dateTime", {"action": "format", "value": "={{ $json.gone }}", "dataPropertyName": "q",
                       "toFormat": "YYYY", "options": {}}, versions=(1,),
          shows="gives nothing for a value that is not there"),
        c("httpRequest", web({"responseFormat": "file", "outputPropertyName": "got.it"})),
        c("httpRequest", web({"responseFormat": "text", "outputPropertyName": "got.it"})),
        c("convertToFile", {"operation": "toText", "sourceProperty": "a", "options": {},
                            "binaryPropertyName": "got.it"}),
        c("extractFromFile", {"operation": "text", "binaryPropertyName": "data",
                              "destinationKey": "a.b", "options": {}}),
        c("renameKeys", {"keys": {"key": [{"currentKey": "a", "newKey": "q"}]}}),
        c("xml", {"mode": "xmlToJson", "dataPropertyName": "page", "options": {}}),
        c("xml", {"mode": "jsonToxml", "dataPropertyName": "q", "options": {}}),
        c("jwt", {"operation": "sign", "claims": {"q": 1}, "options": {"algorithm": "HS256"}}),
        c("executionData", {"operation": "save", "dataToSave": {"values": [
            {"key": "k", "value": A}]}}),
        # ── Steps that hold a model, whose words are made up here ──
        *[m("openAi", {**_op("text", "message"), "modelId": _ref("m"), "simplify": simple,
                       "messages": {"values": [ask]}, "jsonOutput": False, "options": {}},
            usual=chat, versions=FIRST) for simple in (True, False)],
        m("openAi", {**_op("text", "message"), "modelId": _ref("m"), "simplify": True,
                     "messages": {"values": [ask]}, "options": {"n": 2}}, usual=two,
          versions=(1.8,), shows="gives as many as it was asked to write"),
        *[m("openAi", {**_op("text", "response"), "modelId": _ref("m"), "simplify": simple,
                       "responses": {"values": [ask]}, "options": {}, "builtInTools": {}},
            usual=said, versions=LATER) for simple in (True, False)],
        *[m("openAi", {**_op("image", "analyze"), "modelId": _ref("m"), "text": A,
                       "inputType": how, "imageUrls": "http://x/i.png", "options": {},
                       "binaryPropertyName": "data", "simplify": simple},
            usual=chat, content="image", versions=FIRST) for simple in (True, False)
          for how in ("url", "base64")],
        *[m("openAi", {**_op("image", "analyze"), "modelId": _ref("m"), "text": A,
                       "inputType": how, "imageUrls": "http://x/i.png", "options": {},
                       "binaryPropertyName": "data", "simplify": simple},
            usual=said, content="image", versions=LATER) for simple in (True, False)
          for how in ("url", "base64")],
        m("openAi", {**_op("audio", "generate"), "model": "tts-1", "input": A, "voice": "alloy",
                     "options": {}}, answers=[{"at": ".", "bytes": "sound"}]),
        m("openAi", {**_op("audio", "transcribe"), "binaryPropertyName": "data", "options": {}}),
        *[m("googleGemini", {**_op("text", "message"), "modelId": _ref("models/m"), "options": {},
                             "simplify": simple, "messages": {"values": [ask]}}, usual=gemini)
          for simple in (True, False)],
        m("googleGemini", {**_op("text", "message"), "modelId": _ref("models/m"), "simplify": True,
                           "messages": {"values": [ask]}, "options": {"candidateCount": 2}},
          usual={"candidates": gemini["candidates"] * 2}, versions=(1,),
          shows="gives as many as it was asked to write"),
        m("chainLlm", {"promptType": "define", "text": A, "prompt": A}),
        m("chainLlm", {"promptType": "define", "text": A, "prompt": A, "hasOutputParser": True},
          versions=(1.5, 1.7), parser=True, shows="gives one for each thing that the model wrote"),
        m("informationExtractor", {"text": A, "schemaType": "fromAttributes", "options": {},
                                   "attributes": {"attributes": [{"name": "q", "type": "string",
                                                                  "description": "d"}]}}),
        m("chainSummarization", {"operationMode": "nodeInputJson", "options": {}},
          versions=(2, 2.1)),
        m("agent", {"promptType": "define", "text": A, "options": {}}),
    ]  # fmt: skip


def _step(c: Case, version: float) -> Step:
    return _flow(c, version).steps["Step"]


def _flow(c: Case, version: float) -> Workflow:
    """The step as we read it from an export, so that the same defaults are filled in."""
    node = {"type": c.type, "typeVersion": version, "name": "Step", "parameters": c.params}
    start = {"type": f"{BASE}.manualTrigger", "typeVersion": 1, "name": "Go", "parameters": {}}
    joined = [{"node": "Step", "type": "main", "index": 0}]
    flow = {"nodes": [start, node], "connections": {"Go": {"main": [joined]}}}
    return read(flow)


def _stated(c: Case, version: float) -> bool:
    """Whether we say that all it sends is what its settings name."""
    from .stated import Mended

    w = _flow(c, version)
    parts = Mended(w, fields=False).grants(w.steps["Step"])[1]
    return parts is not None and not any(isinstance(p, Computed) for p in parts)


def told(p: Promise) -> list:
    """A promise as the record keeps it."""
    return json.loads(json.dumps(astuple(p)[:4]))


def offered(kinds_: Any) -> dict[str, list[dict]]:
    """The versions of each kind, and every resource and operation that n8n lets one choose."""
    out: dict[str, list[dict]] = {}
    for package in (BASE, CHAIN):
        at = RUN / "node_modules" / package / "dist/types/nodes.json"
        for d in json.loads(at.read_text()):
            name = d["name"].rpartition(".")[2]
            if name not in kinds_:
                continue
            pairs = set()
            for q in d["properties"]:
                shown = q.get("displayOptions", {}).get("show", {}).get("resource", [None])
                if q["name"] == "operation":
                    pairs |= {(of, o["value"]) for of in shown for o in q.get("options", ())}
            versions = d["version"] if isinstance(d["version"], list) else [d["version"]]
            ways = sorted(pairs, key=str) or [(None, None)]
            out.setdefault(name, []).append({"versions": versions, "pairs": ways})
    return json.loads(json.dumps(out))


def untried(rows: list[dict], offers: dict[str, list[dict]]) -> set[tuple]:
    """Each kind, version, resource and operation that has a promise under settings that were
    tried of its kind, and was not itself tried."""
    seen = {(r["kind"], v, r["settings"].get("resource"), r["settings"].get("operation"))
            for r in rows if r["out"] is not None and "shows" not in r
            for v in r["versions"]}  # fmt: skip
    base = {json.dumps([r["kind"], r["type"], r["settings"]]) for r in rows}
    left = set()
    for kind, type_, settings in map(json.loads, base):
        if kind not in promises.KINDS:
            continue
        for d in offers[kind]:
            for v, (of, op) in product(d["versions"], d["pairs"]):
                more = {k: x for k, x in (("resource", of), ("operation", op)) if x is not None}
                here = {k: x for k, x in settings.items() if k not in ("resource", "operation")}
                if promises.of(Step("S", type_, v, {**here, **more}, {})):
                    left.add((kind, v, of, op))
    return left - seen


def _old(s: Step) -> Promise:
    """What `RULES.md` already takes a step of another kind to do."""
    from .translate import _Translation

    if s.short in ("if", "filter", "switch"):
        return promises._all(None)
    if s.short == "dateTime" and s.version < 2:
        return Promise(why="gives nothing for a value that is not there")
    if s.short in ("wait", "noOp"):
        return promises._all(CODE)
    if s.short == "set":
        rows, keeps = _Translation._assigned(s)
        files = _Translation.keeps_files(s, keeps)
        named = tuple(f for f, _ in rows)
        return Promise(CODE, KEPT if keeps else EMPTY, KEPT if files else EMPTY, named)
    return Promise(CODE)


def promised(s: Step) -> Promise:
    return _old(s) if s.short in promises.OLD else promises.of(s)


def broken(p: Promise, given: list[dict], ways: list[list[dict]]) -> list[str]:
    """What of a promise does not hold of what came out."""
    out = [i for way in ways or [] for i in way or []]
    wrong = []
    if p.one and not (len(ways) == 1 and len(out) == len(given)):
        wrong.append(f"{len(out)} for {len(given)}")
    for part, how in (("json", p.json), (FILE, p.files)):
        if how is None:
            continue
        names = [
            f[1:] if part == FILE else f for f in p.changed if (f[0] == FILE) == (part == FILE)
        ]
        before = [_without(i.get(part) or {}, names) for i in given]
        for k, i in enumerate(out):
            left = _without(i.get(part) or {}, names)
            fits = left == {} if how == EMPTY else (
                left == before[k] if p.one and k < len(before) else left in before)  # fmt: skip
            if not fits:
                wrong.append(f"{part} of result {k}")
    return wrong


def _without(of: dict, names: list[tuple[str, ...]]) -> dict:
    out = json.loads(json.dumps(of))
    for path in names:
        at, above = out, []
        for n in path[:-1]:
            above.append((at, n))
            at = at.get(n) if isinstance(at, dict) else None
        if isinstance(at, dict):
            at.pop(path[-1], None)
            for parent, n in reversed(above):  # a field that only held the changed one
                if parent.get(n) == {}:
                    del parent[n]
    return out


FIRST, LATER = (1, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8), (2, 2.1, 2.2, 2.3)  # of `openAi`
SAME = ("kind", "type", "settings", "content", "parser", "promise")  # of a row, and shared by many


def packed(rows: list[dict]) -> dict[str, list]:
    """The rows with each case and each item written once, since most are given many times."""
    cases: dict[str, int] = {}
    seen: dict[str, int] = {}

    def at(of: dict[str, int], value: Any) -> int:
        return of.setdefault(json.dumps(value), len(of))

    small = [{**{k: v for k, v in r.items() if k not in SAME},
              "case": at(cases, {k: r[k] for k in SAME}),
              "out": r["out"] and [[at(seen, i) for i in way] for way in r["out"]]}
             for r in rows]  # fmt: skip
    return {"cases": [json.loads(c) for c in cases], "seen": [json.loads(i) for i in seen],
            "rows": small}  # fmt: skip


def unpacked(record: dict[str, Any]) -> list[dict]:
    cases, seen = record["cases"], record["seen"]
    return [{**cases[r["case"]], **{k: v for k, v in r.items() if k != "case"},
             "out": r["out"] and [[seen[i] for i in way] for way in r["out"]]}
            for r in record["rows"]]  # fmt: skip


def _short(all_: list[dict]) -> list[dict]:
    """Files by a hash, so that the record stays small."""
    return [
        {**i, **({FILE: {k: hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()[:8]
                         for k, v in i[FILE].items()}} if i.get(FILE) else {})}
        for i in all_
    ]  # fmt: skip


def _versions(c: Case) -> list[float]:
    known = sorted({v for d in definitions.table()[c.type] for v in d["versions"]})
    return list(c.versions) or [v for v in known if promised(_step(c, v))]


def _runs(cases: list[Case]) -> Iterator[dict]:
    for k, c in enumerate(cases):
        for v in _versions(c):
            p = promised(_step(c, v))
            if bool(p) == bool(c.shows) and not (c.shows and p):
                raise SystemExit(f"stopped: case {k} ({c.kind} {v}) has {p}")
            forms = {"usual": c.usual or USUAL}
            if not c.shows:
                if c.usual is None:
                    forms.update({f: FORMS[f] for f in ("empty", "more")})
                else:
                    forms["more"] = {**c.usual, "a": "theirs", "parts": [1, 2]}
                if p.one == CODE and c.usual is None and c.lists:
                    forms.update({f: FORMS[f] for f in ("list", "none")})
            for form, usual in forms.items():
                for n in (3, 1) if form == "usual" else (2,):
                    yield {"id": f"{k}|{v}|{form}|{n}", "type": c.type, "version": v,
                           "params": c.params, "answers": c.answers, "usual": usual,
                           "items": items(n, c.content), "parser": c.parser}  # fmt: skip


def _node(runs: list[dict]) -> list[dict]:
    home = RUN / "home"
    home.mkdir(exist_ok=True)
    rules = (f'(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* '
             f'(subpath "{home}")(literal "/dev/null")(literal "/dev/dtracehelper"))')  # fmt: skip
    with tempfile.NamedTemporaryFile("w", suffix=".sb") as profile:
        profile.write(rules)
        profile.flush()
        done = subprocess.run(
            ["sandbox-exec", "-f", profile.name, "node", str(Path(__file__).with_suffix(".cjs"))],
            input=json.dumps({"root": str(RUN), "cases": runs}), text=True, capture_output=True,
            env={"PATH": os.environ["PATH"], "N8N_USER_FOLDER": str(home), "HOME": str(home)},
        )  # fmt: skip
    found = [json.loads(line[2:]) for line in done.stdout.splitlines() if line.startswith("@@")]
    if len(found) != len(runs):
        raise SystemExit(f"stopped: {len(found)} of {len(runs)} runs\n{done.stderr[-2000:]}")
    return found


def _hashes(cases: list[Case]) -> dict[str, str]:
    files = {promises.KINDS[c.kind].source for c in cases if c.kind in promises.KINDS}
    return {f: hashlib.sha256((RUN / "node_modules" / f).read_bytes()).hexdigest()
            for f in sorted(files)}  # fmt: skip


def main(only: list[str]) -> None:
    """With kinds named, those alone are tried, and nothing is recorded."""
    cases, started = [c for c in _cases() if not only or c.kind in only], time.monotonic()
    runs = list(_runs(cases))
    print(f"{len(cases)} cases, {len(runs)} runs", flush=True)
    parts = [runs[i :: WORKERS * 2] for i in range(WORKERS * 2)]
    got: dict[str, dict] = {}
    with ThreadPoolExecutor(WORKERS) as pool:
        for part in pool.map(_node, parts):
            got.update({r["id"]: r for r in part})
            print(f"{time.monotonic() - started:5.0f}s  {len(got)} of {len(runs)}", flush=True)
    rows: dict[str, dict] = {}
    faults, amiss = 0, defaultdict(set)
    for r in runs:
        k, v, form, n = r["id"].split("|")
        c, seen = cases[int(k)], got[r["id"]]
        s = _step(c, r["version"])
        if seen["leaks"] and _stated(c, r["version"]):
            faults += 1
            amiss["SENDS", c.kind, k, "a field that no setting names"].add(f"{v}/{form}/{n}")
        if "error" in seen and (form != "usual" or c.fails):  # it fails, as a promise allows
            seen = {"given": [], "out": None, "leaks": seen["leaks"]}
        if "error" in seen:
            faults += 1
            amiss["FAILED", c.kind, k, seen["error"][:140], seen["where"][0][-90:]].add(f"{v}/{n}")
            continue
        wrong = [] if seen["out"] is None else broken(promised(s), seen["given"], seen["out"])
        if wrong and not c.shows:
            faults += 1
            amiss["BROKEN", c.kind, k, wrong[0], json.dumps(_short(seen["out"][0]))[:200]].add(
                f"{v}/{form}/{n}")  # fmt: skip
        out = seen["out"] and [_short(way or []) for way in seen["out"]]
        settings = {k: s.params[k] for k in READ if k in s.params}
        row = {"kind": c.kind, "type": c.type, "settings": settings, "content": c.content,
               "parser": c.parser, "form": form, "items": int(n), "out": out,
               "promise": told(promised(s)), **({"leaks": True} if seen["leaks"] else {}),
               **({"shows": c.shows} if c.shows else {})}  # fmt: skip
        rows.setdefault(json.dumps(row, sort_keys=True), {**row, "versions": []})
        rows[json.dumps(row, sort_keys=True)]["versions"].append(r["version"])
    for what, where in amiss.items():
        case = cases[int(what[2])]
        print(*what, sorted(where)[:6], json.dumps(case.params)[:110], flush=True)
    offers = offered(promises.KINDS)
    if not only and (left := untried(list(rows.values()), offers)):
        faults += len(left)
        print("NOT TRIED", *sorted(left, key=str), sep="\n  ", flush=True)
    if faults:
        raise SystemExit(f"stopped: {faults} of {len(runs)} runs failed or broke a promise")
    if only:
        return
    packages = {p: json.loads((RUN / "node_modules" / p / "package.json").read_text())["version"]
                for p in (BASE, CHAIN, "n8n-core", "n8n-workflow")}  # fmt: skip
    write(RECORD, {"packages": packages, "files": _hashes(cases), "runs": len(runs),
                   "offered": offers, **packed(list(rows.values()))})  # fmt: skip
    print(f"{time.monotonic() - started:5.0f}s  {len(rows)} rows", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
