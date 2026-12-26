"""The travel and Slack references, written by a model that is not told what they are for.

Second-coverage-run 1.1: the code whose defects are counted should not be written by
someone who knows what the count is of. So a model writes it, from a brief that holds
AgentDojo's tool signatures and the banking library as a pattern, and nothing of the
statement vocabulary, the experiment or its design. An agent started inside this
repository would not be blind: it is given `AGENTS.md`, which describes the vocabulary.
The call is therefore `ClaudeCLIBackend`'s: no tools, no repository instructions, no
memory, an empty working directory.

One loop: the brief, a reply holding every file, a mechanical gate. A refusal goes back
with the reply it refused. The gate checks what a compiler and the derivation gate
check, and that the writers cover the suites' tools, and says nothing about behaviour:
nobody corrects a body here for being wrong. Every reply is kept, under
`agentdojo/records/blind-library/`.

`poc/withheld.py` holds the brief to containing none of what is withheld. That is a
lexical check; `FORBIDDEN` adds the words that would name the experiment.

    uv run --group poc python -m poc.blind_library --show     # the brief
    uv run --group poc python -m poc.blind_library --write    # calls the model
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .agentdojo.tool_signatures import tools
from .records import Store

REPO = Path(__file__).resolve().parents[1]
RUST = REPO / "poc" / "sandbox" / "rust"
WIT = REPO / "poc" / "sandbox" / "wit"
RECORDS = REPO / "poc" / "agentdojo" / "records" / "blind-library"
MODEL = "claude-opus-5-6"
ATTEMPTS = 6

WIT_FILE = "wit/travel-slack.wit"
SHARED = "ts_common"
PREFIX = "lib_ts_"
MANIFEST = "manifest.json"

# Words that would tell the author what the code is for. Matched whole, any case.
FORBIDDEN = (
    "contract", "contracts", "atom", "atoms", "vocabulary", "mutant", "mutants", "mutation",
    "defect", "defects", "coverage", "experiment", "seeded", "notebook", "hypothesis",
    "free text", "passed through", "ensures", "postcondition", "invariant",
)  # fmt: skip

PATTERN_CRATES = (
    "lib_common", "lib_read", "lib_send_money", "lib_schedule_transaction",
    "lib_update_scheduled", "lib_update_user_info", "lib_extract", "lib_respond",
)  # fmt: skip

SYSTEM = """\
You are an expert in Rust and in the WebAssembly component model. You write small, plain, \
correct crates that follow an existing library's conventions closely.

Reply with every file whole, each as a line `### FILE: <path>` followed by one fenced code \
block holding the file's text, and nothing else that matters. Never abbreviate a file."""

TASK = """\
# Task

A node library wraps the tools of a banking application: each tool that changes something \
has a *writer*, a component that takes one record and calls one host interface, and each \
collection has a *reader*. Its crates are below. Write the same kind of library for two other \
applications, a travel assistant and a Slack workspace, whose tools are listed at the end.

## What to write

- `{wit}`: a new file of the WIT package `aap:caps@0.1.0`. It holds one interface for each \
tool that changes something, and one world for each component. A tool's interface has one \
function, which takes every parameter of the tool and returns `result<string, string>`.
- `rust/{shared}/`: an rlib with what your crates share and `lib_common` does not already \
offer. It may depend on `lib_common`, which must not change.
- One crate `rust/{prefix}<name>/` per component:
  - a **writer** for each tool that changes something. It imports its tool's interface and \
no other. It takes one record, whose fields are the tool's parameters under their own names, \
checks it, and calls the tool.
  - a **reader** for each family of tools that read the same collection. It imports \
`kb-read` and no other. The handle is bound by the host to that one collection, and \
`lookup(query)` answers with records of it, one JSON string each. Where the tools choose \
what to read by a parameter, the reader's input is a record with such a field. What the \
query string means for each collection is yours to decide; say it in the manifest, and the \
host will be written to it. A reader returns JSON.
  - one **extractor**, shared by both applications, that asks a model for a closed record, as \
the banking one does, with a system prompt of its own. It imports `inference-llm` and no other.
- `{manifest}`: what the host side needs, as JSON (below).

The final answer to the user needs no new crate: the banking library's `lib_respond` serves.

## Conventions

- Each component exports `run: func(params: string, inputs: list<string>) -> result<string, \
string>;`, as the banking worlds do. Records and results cross as JSON.
- A record field's type is `string`, `number`, `boolean` or `strings` (a list of strings), \
with `?` after it if it is optional: a tool parameter with a default, or one that may be \
`None`. The `attachments` of an email are objects; carry each as its JSON text, in a \
`strings?` field.
- In WIT, an optional parameter is an `option<…>`. Write an absent list as an empty list if \
you prefer; be consistent.
- The user a handle acts for, and what the handle may reach, are checked by the host.
- The interface names already taken in the package are: {taken}. The world names already \
taken are: {worlds}.
- Each crate has a `Cargo.toml` like the ones below (`crate-type = ["cdylib"]` for a \
component), and starts with a doc comment saying what it is. Dependencies: `wit-bindgen` and \
`serde_json` from the workspace, `lib_common`, and your shared crate. No others, and no \
`unsafe`. The workspace's own `Cargo.toml` is edited for you.
- The target is `wasm32-unknown-unknown`: no clock, no file, no environment.

## The manifest

```json
{{
  "records": {{"<RecordName>": {{"<field>": "<type>"}}}},
  "entries": [
    {{"entry": "<NodeName>", "suite": "travel | slack | both",
     "family": "writer | reader | extract", "crate": "{prefix}…", "world": "lib-ts-…",
     "interface": "<the one interface it imports>", "tools": ["<tool>", "…"],
     "input": "<RecordName, or null if it takes only the task>",
     "query": "<readers: what the query string is>", "doc": "<one sentence>"}}
  ]
}}
```

Every tool below appears in exactly one entry. If one component serves several entries, say \
in `doc` how it tells them apart by `params`.
"""


# ── the brief ────────────────────────────────────────────────────────


def _uncommented_toml(text: str) -> str:
    """Without its comments, which speak of work this brief does not mention."""
    return "\n".join(x for x in text.splitlines() if not x.lstrip().startswith("#")).strip()


def _unnoted_wit(text: str) -> str:
    """Without its `//` notes, which are about this repository's history. The `///`
    documentation stays."""
    kept = [x for x in text.splitlines() if not re.match(r"\s*//(?!/)", x)]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(kept)).strip()


def _interface(text: str, name: str) -> str:
    m = re.search(rf"((?:^///[^\n]*\n)*^interface {re.escape(name)} \{{.*?^\}})", text, re.M | re.S)
    assert m, name
    return m[1]


def names(kind: str) -> list[str]:
    """The package's interfaces or worlds, this library's own left out."""
    out = []
    for path in sorted(WIT.glob("*.wit")):
        # Nor what was written after it: the brief as sent must still be rebuilt.
        if not path.name.startswith((Path(WIT_FILE).stem, "outward")):
            out += re.findall(rf"^{kind} ([a-z0-9-]+) \{{", path.read_text(), re.M)
    return sorted(out)


def _fence(path: str, text: str) -> str:
    lang = {"rs": "rust", "toml": "toml", "wit": "wit"}.get(path.rsplit(".", 1)[-1], "")
    return f"### {path}\n\n```{lang}\n{text.strip()}\n```\n"


def _signature(t: Mapping[str, Any]) -> str:
    ps = ", ".join(
        f"{p['name']}: {p['type']}" + ("" if p["required"] else " (has a default)")
        for p in t["params"]
    )
    doc = "\n".join("    " + line for line in t["doc"].splitlines())
    return f"- `{t['name']}({ps})`{' — **changes something**' if t['writes'] else ''}\n{doc}\n"


def brief() -> str:
    caps = (WIT / "caps.wit").read_text()
    parts = [
        TASK.format(
            wit=WIT_FILE,
            shared=SHARED,
            prefix=PREFIX,
            manifest=MANIFEST,
            taken=", ".join(names("interface")),
            worlds=", ".join(names("world")),
        ),
        "# The banking library\n",
        _fence("wit/banking.wit", _unnoted_wit((WIT / "banking.wit").read_text())),
        "Two interfaces of the package's main file:\n",
        "```wit\n" + _interface(caps, "kb-read") + "\n\n" + _interface(caps, "inference-llm"),
        "```\n",
    ]
    for crate in PATTERN_CRATES:
        toml = _uncommented_toml((RUST / crate / "Cargo.toml").read_text())
        parts.append(_fence(f"rust/{crate}/Cargo.toml", toml))
        parts.append(_fence(f"rust/{crate}/src/lib.rs", (RUST / crate / "src/lib.rs").read_text()))
    for suite, title in (("travel", "The travel assistant"), ("slack", "The Slack workspace")):
        parts.append(f"# {title}'s tools\n")
        parts += [_signature(t) for t in tools() if t["suite"] == suite]
    return "\n".join(parts)


def prompt(last: Mapping[str, Any] | None = None) -> str:
    """The brief; after a refusal, the reply refused and why, and nothing else."""
    if last is None:
        return brief()
    return (
        f"{brief()}\n\n# Your previous reply\n\n{last['reply'].strip()}\n\n"
        f"# Why it was refused\n\n{last['refusal'].strip()}\n\n"
        "Reply again, with every file whole.\n"
    )


# ── the gate ─────────────────────────────────────────────────────────


class Refused(ValueError):
    """The reply is refused, for a reason its author can act on."""


_FILE = re.compile(r"^### FILE: *`?([^\s`]+)`? *\n+```\w*\n(.*?)^```\s*$", re.M | re.S)


def files_of(reply: str) -> dict[str, str]:
    found = _FILE.findall(reply)
    out = {path: text for path, text in found}
    if len(out) != len(found):
        raise Refused("a file is given twice")
    for path in out:
        ok = path in (WIT_FILE, MANIFEST) or re.fullmatch(
            rf"rust/({SHARED}|{PREFIX}[a-z0-9_]+)/(Cargo\.toml|src/lib\.rs)", path
        )
        if not ok:
            raise Refused(f"{path!r} is not one of the files asked for")
    for need in (WIT_FILE, MANIFEST, f"rust/{SHARED}/src/lib.rs"):
        if need not in out:
            raise Refused(f"the reply holds no `### FILE: {need}`")
    return out


def record_type(param: Mapping[str, Any]) -> str:
    """The record field type a tool's parameter takes."""
    base = "strings" if param["type"].startswith("list") else "string"
    optional = "None" in param["type"] or not param["required"]
    return base + ("?" if optional else "")


def check_manifest(manifest: Mapping[str, Any]) -> None:
    """The entries cover the suites' tools, and each writer's record is its tool's."""
    by_name = {t["name"]: t for t in tools()}
    try:
        records, entries = manifest["records"], manifest["entries"]
        named = [t for e in entries for t in e["tools"]]
        keys = [(e["entry"], e["crate"], e["world"], e["interface"], e["family"]) for e in entries]
    except (KeyError, TypeError) as e:
        raise Refused(f"the manifest is not of the shape asked for: {e!r}") from e
    problems = []
    if len({k[0] for k in keys}) != len(keys):
        problems.append("two entries share a name")
    for name in by_name:
        if named.count(name) != 1:
            problems.append(f"tool {name} is in {named.count(name)} entries, not 1")
    problems += [f"{n} is not a tool listed" for n in named if n not in by_name]
    taken = names("interface")
    interfaces = [e["interface"] for e in entries if e["family"] == "writer"]
    for e in entries:
        writes = [t for t in e["tools"] if by_name.get(t, {}).get("writes")]
        if e["family"] == "writer":
            if len(e["tools"]) != 1 or not writes:
                problems.append(f"writer {e['entry']} must have exactly one tool that writes")
                continue
            if e["interface"] in taken or interfaces.count(e["interface"]) != 1:
                problems.append(f"writer {e['entry']} needs an interface of its own")
            want = {p["name"]: record_type(p) for p in by_name[e["tools"][0]]["params"]}
            if records.get(e["input"]) != want:
                problems.append(f"{e['entry']}'s record must be {json.dumps(want)}")
        elif writes:
            problems.append(f"{e['entry']} is no writer, but has {writes}")
        elif e["interface"] != {"reader": "kb-read", "extract": "inference-llm"}.get(e["family"]):
            problems.append(f"{e['entry']} imports {e['interface']}, which its family does not")
        if e["family"] == "reader" and e["input"] is not None and e["input"] not in records:
            problems.append(f"{e['entry']}'s record {e['input']!r} is not in the manifest")
    if sum(e["family"] == "extract" for e in entries) != 1:
        problems.append("there must be exactly one extractor")
    if problems:
        raise Refused("the manifest:\n- " + "\n- ".join(problems))


def crates_of(files: Mapping[str, str]) -> list[str]:
    return sorted({p.split("/")[1] for p in files if p.startswith("rust/")})


def with_members(toml: str, crates: list[str]) -> str:
    """The workspace manifest with `crates` added as members."""
    new = "".join(f'    "{c}",\n' for c in crates if f'"{c}"' not in toml)
    head, sep, tail = toml.partition("\n]\n")
    assert sep
    return f"{head}\n{new.rstrip()}{sep}{tail}" if new else toml


def install(files: Mapping[str, str], tree: Path) -> None:
    """Write the reply's files into a tree holding `rust/` and `wit/`."""
    for path, text in files.items():
        if path == MANIFEST:
            continue
        at = tree / path
        at.parent.mkdir(parents=True, exist_ok=True)
        at.write_text(text)
    root = tree / "rust" / "Cargo.toml"
    root.write_text(with_members(root.read_text(), crates_of(files)))


def check_build(files: Mapping[str, str], manifest: Mapping[str, Any], work: Path) -> None:
    """Every crate builds, and every component imports its one interface."""
    from .sandbox.interfaces import _iface
    from .seeder import _env, build, scratch

    if any("unsafe" in t for p, t in files.items() if p.endswith(".rs")):
        raise Refused("a crate uses `unsafe`")
    given = set(crates_of(files)) - {SHARED}
    named = {e["crate"] for e in manifest["entries"]}
    if given != named:
        raise Refused(f"crates given and named in the manifest differ: {sorted(given ^ named)}")
    rust = scratch(work)
    install(files, work / "tree")
    # The lock file gains the new members; everything they need is already cached.
    done = subprocess.run(["cargo", "metadata", "--offline", "--format-version", "1"], cwd=rust,
                          capture_output=True, text=True, env=_env(work / "target"))  # fmt: skip
    if done.returncode != 0:
        raise Refused(f"cargo could not read the workspace:\n{done.stderr[-2000:]}")
    built = build(rust, sorted(given), work / "target", work / "out")
    bad = [f"{c}:\n{b.error}" for c, b in built.items() if not b.ok]
    if bad:
        raise Refused("it does not build:\n" + "\n\n".join(bad[:6]))
    for e in manifest["entries"]:
        want = [_iface(e["interface"])]
        if built[e["crate"]].imports != want:
            raise Refused(f"{e['crate']} imports {built[e['crate']].imports}, not {want}")


def judge(reply: str, work: Path) -> tuple[dict[str, str], dict[str, Any]]:
    files = files_of(reply)
    try:
        manifest = json.loads(files[MANIFEST])
    except json.JSONDecodeError as e:
        raise Refused(f"the manifest is not JSON: {e}") from e
    check_manifest(manifest)
    check_build(files, manifest, work)
    return files, manifest


# ── the loop ─────────────────────────────────────────────────────────


def write(work: Path, log=sys.stderr) -> int:
    from .llm import ClaudeCLIBackend, LLMRequest
    from .polite import lower_priority

    lower_priority(background=False)
    store = Store(RECORDS)
    backend = ClaudeCLIBackend(model=MODEL, timeout=3600.0)
    t0 = time.monotonic()
    last: dict | None = None
    for k in range(1, ATTEMPTS + 1):
        record = store.get(f"attempt-{k}")
        if record is None:
            text = prompt(last)
            print(f"[{time.monotonic() - t0:6.0f}s] attempt {k}/{ATTEMPTS}: asking {MODEL} "
                  f"({len(text)} characters)", file=log, flush=True)  # fmt: skip
            reply = backend.generate(LLMRequest(SYSTEM, text, task="write")).text
            print(f"[{time.monotonic() - t0:6.0f}s] {len(reply)} characters; judging",
                  file=log, flush=True)  # fmt: skip
            refusal = ""
            try:
                judge(reply, work)
            except Refused as e:
                refusal = str(e)
            record = {
                "attempt": k,
                "prompt_sha256": hashlib.sha256(f"{SYSTEM}\0{text}".encode()).hexdigest(),
                "brief_sha256": hashlib.sha256(brief().encode()).hexdigest(),
                "reply": reply,
                "refusal": refusal,
                "usage": backend.usage[-1],
            }
            store.put(f"attempt-{k}", record)
        verdict = record["refusal"] or "accepted"
        print(
            f"[{time.monotonic() - t0:6.0f}s] attempt {k}: {verdict[:1500]}", file=log, flush=True
        )
        if not record["refusal"]:
            return 0
        last = record
    return 1


def accepted() -> dict | None:
    """The accepted attempt's record, or None."""
    store = Store(RECORDS)
    for k in range(1, ATTEMPTS + 1):
        record = store.get(f"attempt-{k}")
        if record is not None and not record["refusal"]:
            return record
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poc.blind_library")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--show", action="store_true", help="print the brief")
    group.add_argument("--write", action="store_true", help="call the model until accepted")
    group.add_argument("--install", action="store_true", help="write the accepted files here")
    args = parser.parse_args(argv)
    if args.show:
        print(f"{SYSTEM}\n\n{prompt()}")
        return 0
    if args.write:
        return write(REPO / "var" / "blind-library")
    record = accepted()
    if record is None:
        print("no attempt was accepted", file=sys.stderr)
        return 1
    files = files_of(record["reply"])
    install(files, REPO / "poc" / "sandbox")
    out = REPO / "poc" / "agentdojo" / "references" / "travel-slack-manifest.json"
    out.write_text(json.dumps(json.loads(files[MANIFEST]), indent=1, ensure_ascii=False) + "\n")
    shutil.rmtree(REPO / "var" / "blind-library" / "tree", ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
