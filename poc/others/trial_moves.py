"""What a step uses, and what it gives, tried on n8n's own code (shorten-lists-by-two-statements,
D7). It runs as `trial.py` does: no network, no model, and no build step.

    python -m poc.others.trial_moves         # → poc/others/records/trial-moves.json
    python -m poc.others.trial_moves gmail   # one kind, to look at
    python -m poc.others.trial_moves --sample  # → …/trial-settings.json; needs `var/`

The last runs every set of settings that something is said of in the 118 workflows, with values of
ours in place of what is worked out. Its record holds counts alone.

**What a step uses.** Each run is made again with everything changed that `moves.reads` does not
name, and again with all of it gone. What the step sends must stay as it was, and what it gives
too, but for what is promised to be handed on.

**Whether what it gives is the answer.** One request for each item, and each field of what comes
out found at one place in the answer, the same place whatever is answered."""

from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from collections.abc import Callable, Collection, Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from unittest import mock

from . import definitions, moves, trial
from .promises import FILE, KEPT, Promise
from .sample import RECORDS, write
from .translate import _Translation
from .trial import CHAIN, A, Case, _op, _ref
from .workflow import Step

RECORD = RECORDS / "trial-moves.json"
CHANGED, GONE, AGAIN = "changed", "gone", "again"
SAME, OTHER, FAILS = "same", "other", "fails"


def c_model(kind: str, params: dict, **more: Any) -> Case:
    return Case(kind, params, package=CHAIN, **more)


# An answer that is a file, which `httpRequest` finds out by itself.
A_FILE = [{"at": ".", "headers": {"content-type": "application/pdf"}, "gives": "a file"}]


SHEET = {"at": r"GET .*spreadsheets/d1(\?|$)",
            "gives": {"sheets": [{"properties": {"sheetId": 0, "title": "S",
                      "gridProperties": {"rowCount": 9, "columnCount": 9}}}]}}  # fmt: skip


def _more() -> list[Case]:
    """Settings of steps that have no promise, so that `trial.py` had no reason to try them."""
    sheet = {"documentId": _ref("d1"), "sheetName": {**_ref("gid=0"), "mode": "list", "value": 0}}
    rows = [SHEET, {"at": "GET .*values", "gives": {"values": [["a", "b"], ["a0", "z"]]}}]
    keys = {"conditions": [{"keyName": "a", "condition": "eq", "keyValue": A}]}
    row = {"mappingMode": "defineBelow", "value": {"a": A}, "matchingColumns": [],
           "schema": [{"id": "a", "displayName": "a", "type": "string", "required": False,
                       "display": True, "defaultMatch": False}]}  # fmt: skip
    body = {"method": "POST", "url": "http://x.example/", "sendBody": True, "options": {}}
    return [
        Case("httpRequest", {**body, "specifyBody": "json", "jsonBody": '={"q": "{{ $json.a }}"}'}),
        Case(
            "httpRequest",
            {**body, "bodyParameters": {"parameters": [{"name": "q", "value": A}]}},
        ),
        Case("httpRequest", {"url": "=http://x.example/{{ $json.a }}", "options": {}}),
        Case("httpRequest", {"url": A, "options": {}}, answers=A_FILE),
        *[Case("httpRequest", {**body, "jsonBody": '={"q": "{{ $json.a }}"}', "specifyBody": "json",
                               "options": {"response": {"response": {"responseFormat": how}}}},
               answers=a)
          for how in ("json", "text") for a in ([], A_FILE)],
        Case("gmail", _op("message", "send", sendTo="a@x.example", subject=A, message=A,
                          options={"senderName": A}),
             answers=[{"at": "GET .*/profile", "gives": {"emailAddress": "b@x.example"}}]),
        Case("linkedIn", _op("post", "create", person="p", text=A, shareMediaCategory="IMAGE",
                             binaryPropertyName="data", additionalFields={}),
             answers=[{"at": "initializeUpload", "gives": {
                 "value": {"uploadUrl": "http://x.example/up", "image": "urn:i"}}}]),
        Case("googleSheets", _op("sheet", "read", **sheet, options={}, filtersUI={
            "values": [{"lookupColumn": "a", "lookupValue": A}]}), answers=rows),
        Case("googleSheets", _op("sheet", "read", **sheet, options={}, filtersUI={}), answers=rows),
        *[Case("dataTable", _op("row", op, dataTableId=_ref("t1"), matchType="allConditions",
                                filters=keys, columns=row, options={}))
          for op in ("get", "update", "deleteRows")],
        Case("gmail", _op("message", "getAll", simple=True, limit=2, filters={"q": A}, options={}),
             usual={"messages": [{"id": "m1"}], "id": "m1", "threadId": "t1", "labelIds": [],
                    "payload": {"headers": []}},
             answers=[{"at": "GET .*/labels", "gives": {"labels": []}}]),
        Case("notion", _op("databasePage", "getAll", databaseId=_ref("a" * 32), returnAll=False,
                           limit=2, simple=False, filterType="none", options={}),
             usual={"results": [{"id": "p"}], "properties": {}}),
        c_model("agent", {"options": {}}, content="image"),
        c_model("agent", {"promptType": "define", "text": A, "options": {}}, content="image"),
        c_model("chainLlm", {}),
    ]  # fmt: skip


def _named(s: Step) -> set[moves.Read] | str:
    return moves.reads(s, [])


def altered(items: list[dict], named: set[moves.Read], how: str) -> list[dict]:
    """The items, with all but the named fields changed, or gone. A field that is there and not
    named has another value of its own type, so that nothing stops for its form."""
    paths = [f for step, f in named if step is None]

    def go(v: Any, at: tuple[str, ...]) -> Any:
        if any(at[: len(p)] == p for p in paths):
            return v
        inside = any(p[: len(at)] == at for p in paths)
        if isinstance(v, dict) and (inside or how == CHANGED):
            left = {k: go(x, (*at, k)) for k, x in v.items()}
            return {k: x for k, x in left.items() if x is not None or how == CHANGED}
        if how == GONE:
            return None
        if isinstance(v, list):
            return [go(x, (*at, str(i))) for i, x in enumerate(v)] + v[:1]
        if isinstance(v, bool):
            return not v
        return v + 7 if isinstance(v, int) else "else" if v is None else f"other{v}"

    def file(name: str, v: dict) -> dict | None:
        if (FILE, name) in paths or (FILE,) in paths:
            return v
        return None if how == GONE else {**v, "data": trial._text("other"), "fileName": "other"}

    out = []
    for i in items:
        files = {k: x for k, v in i[FILE].items() if (x := file(k, v)) is not None}
        out.append({"json": go(i["json"], ()) or {}, FILE: files})
    return out


def _left(p: Promise, out: list[list[dict]] | None) -> Any:
    """What a step gave, without what it is promised to hand on."""

    def of(i: dict, part: str, how: str | None) -> Any:
        v = i.get(part) or {}
        if part == FILE:  # where n8n keeps it has a name made by chance
            v = {k: {x: y for x, y in f.items() if x not in ("id", "directory")}
                 for k, f in v.items()}  # fmt: skip
        if how != KEPT:
            return v
        names = [
            f[1:] if part == FILE else f for f in p.changed if (f[0] == FILE) == (part == FILE)
        ]
        return [_at(v, n) for n in names]

    return out and [[[of(i, "json", p.json), of(i, FILE, p.files)] for i in way or []]
                    for way in out]  # fmt: skip


def _at(v: Any, path: tuple[str, ...]) -> Any:
    for k in path:
        v = v.get(k) if isinstance(v, dict) else None
    return v


def verdict(p: Promise, first: dict, twin: dict) -> str:
    if "error" in first:
        return FAILS
    if "error" in twin or first["sent"] != twin["sent"]:
        return OTHER
    return SAME if _left(p, first["out"]) == _left(p, twin["out"]) else OTHER


# ── Whether what comes out is the answer ──


def _places(v: Any, at: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], Any]]:
    yield at, v
    if isinstance(v, dict):
        for k, x in v.items():
            yield from _places(x, (*at, k))


def _read(v: Any) -> Any:
    if isinstance(v, str):
        try:
            return json.loads(v)
        except ValueError:
            return v
    return v


def places(out: dict, gave: Any) -> dict[str, set[str]] | None:
    """For each field that came out, where in the answer it stands; `*` is all of them at once.
    None if one stands nowhere."""
    found = [*_places(gave), *((("read", *at), v) for at, v in _places(_read(gave)))]
    whole = {".".join(at) for at, v in found if v == out}
    if whole:
        return {"*": whole}
    by = {k: {".".join(at) for at, v in found if v == x} for k, x in out.items()}
    return by if by and all(by.values()) else None


def _own(v: Any) -> set[str]:
    """The texts of a step's settings."""
    if isinstance(v, dict | list):
        return set().union(*map(_own, v.values() if isinstance(v, dict) else v))
    return {v} if isinstance(v, str) and v else set()


def _theirs(v: Any, own: set[str]) -> Any:
    """An answer in which nothing is a text of the step's settings: or a setting that its code
    puts beside the answer would seem to be a part of it."""
    if isinstance(v, dict):
        return {k: _theirs(x, own) for k, x in v.items()}
    if isinstance(v, list):
        return [_theirs(x, own) for x in v]
    return f"their {v}" if isinstance(v, str) and v in own else v


def is_answer(runs: list[tuple[int, dict]]) -> str:
    """Of all runs of one step at one version: `""`, or why what it gives is not the answer."""
    fixed: dict[str, set[str]] = {}
    seen = 0
    for n, r in runs:
        if "error" in r:
            continue
        out = [i for way in r["out"] or [] for i in way or []]
        if len(r["gave"]) != n or len(r["sent"]) != n:
            return "not one request"
        if len(out) != n:
            return "not one result"
        for i, gave in zip(out, r["gave"], strict=True):
            if i.get(FILE):
                return "gives a file, which its code makes of the answer"
            here = places(i.get("json") or {}, gave)
            if here is None:
                return "gives something else than the answer"
            if ("*" in here) != ("*" in fixed) and fixed:
                return "gives something else than the answer"
            for k, v in here.items():
                fixed[k] = fixed.get(k, v) & v
                if not fixed[k]:
                    return "gives something else than the answer"
            seen += 1
    return "" if seen else "never ran"


def _versions(c: Case) -> list[float]:
    return sorted({v for d in definitions.table()[c.type] for v in d["versions"]})


def _tries(at: str, c: Case, s: Step) -> list[dict]:
    """The runs of one step: as it is, once more, and with what is not named changed and gone."""
    named, out, own = _named(s), [], _own(c.params)
    for form, usual in {
        "usual": c.usual or trial.USUAL,
        "more": {**(c.usual or trial.FORMS["more"]), "a": "theirs"},
    }.items():
        items = trial.items(3 if form == "usual" else 1, c.content)
        for i in items:
            i["json"] |= {"chatInput": "asked", "sessionId": "s1"}
        base = {"type": c.type, "version": s.version, "params": c.params, "answers": c.answers,
                "usual": _theirs(usual, own), "parser": c.parser, "look": True}  # fmt: skip
        out.append({**base, "id": f"{at}|{form}|first", "items": items})
        if isinstance(named, str):
            continue
        out.append({**base, "id": f"{at}|{form}|{AGAIN}", "items": items})
        for how in (CHANGED, GONE):
            out.append({**base, "id": f"{at}|{form}|{how}", "items": altered(items, named, how)})
    return out


def _judged(at: str, c: Case, s: Step, got: dict[str, dict]) -> tuple[str, str]:
    """What the runs of a step say of what it uses, and of whether it gives what was answered."""
    named, p = _named(s), trial.promised(s)
    first = {form: got[f"{at}|{form}|first"] for form in ("usual", "more")}
    answer = is_answer([(3, first["usual"]), (1, first["more"])]) or "the answer"
    if isinstance(named, str):
        return named, answer
    uses = {(form, how): verdict(p, first[form], got[f"{at}|{form}|{how}"])
            for form in first for how in (AGAIN, CHANGED, GONE)}  # fmt: skip
    if OTHER in {x for (_, how), x in uses.items() if how == AGAIN}:
        return "differs by itself", answer
    if OTHER in uses.values():
        return OTHER, answer
    return SAME if uses["usual", CHANGED] == SAME else FAILS, answer


Tried = dict[Any, tuple[str, str]]


def tried(of: dict[Any, tuple[Case, Step]]) -> Tried:
    """Both verdicts for each step, all of them run together."""
    started = time.monotonic()
    named = {str(n): key for n, key in enumerate(of)}
    runs = [r for n, key in named.items() for r in _tries(n, *of[key])]
    parts = [part for i in range(trial.WORKERS * 4) if (part := runs[i :: trial.WORKERS * 4])]
    got: dict[str, dict] = {}
    with ThreadPoolExecutor(trial.WORKERS) as pool:
        for part in pool.map(trial._node, parts):
            got.update({r["id"]: r for r in part})
            print(f"{time.monotonic() - started:5.0f}s  {len(got)} of {len(runs)}", flush=True)
    return {key: _judged(n, *of[key], got) for n, key in named.items()}


def _cases(only: Collection[str]) -> dict[Any, tuple[Case, Step]]:
    return {(k, v): (c, trial._step(c, v)) for k, c in enumerate([*trial._cases(), *_more()])
            if not only or c.kind in only for v in _versions(c)}  # fmt: skip


# ── Conditions made wrong on purpose, which the trial has to see ──

FAULTS: dict[str, tuple[Callable[[], Any], tuple[str, ...]]] = {
    "the row that is added to an empty sheet": (
        lambda: mock.patch.object(moves.Mended, "call", _Translation.call), ("googleSheets",)),
    "all that is summed up": (
        lambda: mock.patch.object(moves, "ALL_OF_IT", set()), ("chainSummarization",)),
    "what is handed on": (
        lambda: mock.patch.object(moves, "_hands_on", lambda s: False),
        ("respondToWebhook", "googleDrive")),
    "an answer that is a file": (
        lambda: mock.patch.object(moves, "_hands_on", lambda s: False), ("httpRequest",)),
    "what a model is given unasked": (
        lambda: mock.patch.object(moves, "_unasked", lambda s: set()), ("agent", "chainLlm")),
    "files that are named": (
        lambda: mock.patch.object(moves, "_files", lambda parts: set()), ("googleDrive",)),
    "nothing": (lambda: mock.patch.object(moves, "RAN", moves.RAN), ("googleDrive", "agent")),
}  # fmt: skip


def faults() -> dict[str, int]:
    """For each, how many steps the trial then finds to use more than is said."""
    out = {}
    for name, (made, only) in FAULTS.items():
        with made():
            out[name] = sum(uses == OTHER for uses, _ in tried(_cases(only)).values())
        print(f"without {name}: {out[name]}", flush=True)
    return out


# ── The settings of the 118 workflows ──

DATES = ("start", "end", "date", "datetime", "timemin", "timemax")
MAILS = ("sendto", "toemail", "fromemail", "cclist", "bcclist", "replyto")
FILES = ("binaryPropertyName", "inputDataFieldName", "binaryProperty", "property")


def ours(v: Any, name: str = "") -> Any:
    """A setting with values of ours for all that is worked out, so that no code of theirs runs,
    and for every address, so that a step that was typed in is asked for nothing of theirs."""
    if isinstance(v, dict):
        return {k: ours(x, k) for k, x in v.items()}
    if isinstance(v, list):
        return [ours(x, name) for x in v]
    if not isinstance(v, str):
        return v
    at = name.lower()
    if at == "url":
        return "=http://x.example/{{ $json.a }}"
    if name in FILES and v and not v.startswith("="):
        return "data"
    if at in MAILS:
        return "={{ $json.a }}@x.example"
    if not v.startswith("="):
        return v
    if at in DATES:
        return "={{ $json.a ? '2026-01-01T00:00:00Z' : '' }}"
    return '={"q": "{{ $json.a }}"}' if "json" in at or "blocks" in at else A


def _loose(v: Any) -> Any:
    """Conditions that take a text of ours where they compare numbers or dates."""
    if isinstance(v, list):
        return [_loose(x) for x in v]
    if not isinstance(v, dict):
        return v
    out = {k: _loose(x) for k, x in v.items()}
    if "typeValidation" in out:
        out["typeValidation"] = "loose"
    how = out.get("operator")
    if isinstance(how, dict) and how.get("type") not in ("string", "boolean"):
        out["operator"] = {"type": "string", "operation": "equals"}
    return out


def _answers(kind: str, params: dict, like: Case) -> list[list[dict]]:
    """What the services answer, for a step to run at all; and the settings that name a thing of
    theirs, as things of ours."""
    p = params
    if kind == "googleSheets":
        p |= {"documentId": _ref("d1"), "sheetName": {**_ref("gid=0"), "mode": "list", "value": 0}}
        columns = p.get("columns")
        of = columns.get("schema") or [] if isinstance(columns, dict) else []
        names = [x["id"] for x in of if x["id"] != "row_number"] or ["a", "b"]
        rows = [names, ["a0"] * len(names), ["q"] * len(names)]
        return [[SHEET, {"at": "GET .*values", "gives": x}] for x in ({"values": rows}, {})]
    if kind in ("if", "filter", "switch"):
        p.update(_loose(p), looseTypeValidation=True)
    if kind == "set" and isinstance(p.setdefault("options", {}), dict):
        p["options"]["ignoreConversionErrors"] = True
    if kind == "dataTable":
        p["dataTableId"] = _ref("t1")
    if kind == "respondToWebhook":
        p["responseBody"] = '={"q": "{{ $json.a }}"}'
    if kind == "slack" and "user" in p:
        p["user"] = _ref("U1")
    if kind == "wait":
        p |= {"amount": 0, "unit": "seconds"}
    if kind == "informationExtractor":
        p |= {"inputSchema": '{"type": "object", "properties": {"q": {"type": "string"}}}',
              "jsonSchemaExample": '{"q": "w"}'}  # fmt: skip
    return [like.answers, *([A_FILE] if kind == "httpRequest" else [])]


def _sampled() -> tuple[dict[str, tuple[Case, Step]], dict[str, int], dict[str, int]]:
    """Every set of settings of which something is said, as a case; and how many steps have it, of
    what they use and of what was answered."""
    from . import measure
    from .after import _data
    from .stated import Stated
    from .workflow import read

    by: dict[tuple, Case] = {}
    for c in [*trial._cases(), *_more()]:
        by.setdefault((c.kind, c.params.get("resource"), c.params.get("operation")), c)
        by.setdefault((c.kind, None, None), c)
    cases: dict[str, tuple[Case, Step]] = {}
    uses: dict[str, int] = defaultdict(int)
    answers: dict[str, int] = defaultdict(int)
    drawn = json.loads((RECORDS / "sample.json").read_text())["drawn"]
    for r in drawn:
        if "destinations" not in r:
            continue
        w = read(_data(r["number"]))
        rules = Stated(w, fields=False)
        for s in measure.steps(w):
            helped = rules.helped(s)
            if isinstance(moves.says_uses(s, helped), str):
                continue
            params = ours(json.loads(json.dumps(s.params)))
            like = by.get((s.short, params.get("resource"), params.get("operation")))
            like = like or by[s.short, None, None]
            for more in _answers(s.short, params, like):
                at = json.dumps([s.short, s.version, params, more], sort_keys=True)
                c = Case(s.short, params, answers=more, usual=like.usual, content=like.content,
                         package=like.package)  # fmt: skip
                cases[at] = (c, trial._step(c, s.version))
                uses[at] += 1
                answers[at] += not moves.says_answer(s, helped, bool(rules.promise(s).one))
    return cases, uses, answers


def sample() -> None:
    cases, uses, answers = _sampled()
    got = tried(cases)
    of: dict[str, dict[str, int]] = {"uses": defaultdict(int), "answer": defaultdict(int)}
    kinds_: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for at, (said, answer) in got.items():
        of["uses"][said] += uses[at]
        kinds_[cases[at][0].kind][said] += uses[at]
        if answers[at]:
            of["answer"][answer] += answers[at]
        if said not in (SAME, FAILS) or (answers[at] and answer not in ("the answer", "never ran")):
            print("LOOK", cases[at][0].kind, cases[at][1].version, said, answer, flush=True)
    out = {"conditions": moves.conditions(), "settings": len(cases), **of, "kinds": kinds_}
    write(RECORDS / "trial-settings.json", json.loads(json.dumps(out)))
    print(json.dumps(out, indent=1), flush=True)


def main(only: list[str]) -> None:
    if only == ["--sample"]:
        return sample()
    of = _cases(only)
    got = tried(of)
    rows: dict[str, dict] = {}
    for (k, v), (c, s) in of.items():
        said, answer = got[k, v]
        row = {"kind": c.kind, "case": k, "form": moves.form(s), "uses": said, "answer": answer}
        at = json.dumps(row, sort_keys=True)
        rows.setdefault(at, {**row, "versions": []})["versions"].append(v)
        if said == OTHER or only:
            print(c.kind, v, k, said, answer, json.dumps(c.params)[:150], flush=True)
    counts: dict[str, dict[str, int]] = {"uses": defaultdict(int), "answer": defaultdict(int)}
    for r in rows.values():
        for what in counts:
            counts[what][r[what]] += len(r["versions"])
    print(json.dumps(counts, indent=1), flush=True)
    if not only:
        seen = faults()
        write(RECORD, {"conditions": moves.conditions(), "faults": seen,
                       "rows": list(rows.values())})  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1:])
