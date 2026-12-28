"""The proof of a new or changed node that acts outside (measure-change-review 2.2a, R3).

The developer writes a node's **core**, plain Rust that reaches the world through one trait, and
a Lean proof that it meets its statement. Everything else is made here by code from the changed
copy, so that none of it is a model's to get wrong:

- the core's types, one for each record and enum the node handles, whole;
- the trait: every operation its grants allow. The recorder logs the one outside that its
  contract speaks of, and the trait says of the others that nothing is stated of them;
- the shell: the component around the core, which reads and writes the JSON of the boundary;
- the statement, by `poc/statements.py`, from the contract's own lines. The words of the graph
  and no others: nothing is added by hand, as the shipped nodes' supplements were.

It is a project of its own, with one node in it, in the layout `poc/developer.py` expects, so
the gate is the one the shipped proofs pass. What differs is stated: there is no hand-written
second copy of the statement here (`Reference.lean`), which guards the renderer and not a node.

A contract that the statement's renderer has no form for (a guard, a comparison of texts, calls
to two operations) leaves the node with no statement. No body can then be accepted, and the
change is counted as one without a proof, with that as the reason."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import contract_language as cl
import graph_obligations as go
import outward_calls
from type_parser import TApp, TName, Type, parse_type, sum_roles, sum_variant_type

from .. import contracts, statements
from .. import developer as dev
from ..sandbox import interfaces as wit
from .architect import ROOT, System
from .boundary import node_of

PROOFS = ROOT / "proofs"


class NoStatement(ValueError):
    """The contract, or a type, is past what a statement can be made of."""


# ── The host's operations ────────────────────────────────────────────


@dataclass(frozen=True)
class Op:
    """One function of an interface, as a core sees it. `call` is its Rust in the shell, over
    text arguments; `back` turns what it answers into the core's type, `Ret`."""

    interface: str
    name: str
    args: tuple[str, ...]
    ret: str
    lean: str
    call: str
    back: str = "{}"
    noun: str = "call"


TEXT, TEXTS = "Vec<u32>", "Vec<Vec<u32>>"
_V = "alloc.vec.Vec Std.U32"

OPS = {
    ("LLMClient", "infer"): Op(
        wit.INFERENCE_LLM, "infer", ("system", "prompt", "task"), TEXT, _V,
        "inference_llm::infer", "units(&{})",
    ),
    ("DBHandle", "lookup"): Op(
        wit.KB_READ, "lookup", ("query",), TEXTS, f"alloc.vec.Vec ({_V})",
        "kb_read::lookup", "{}.iter().map(|s| units(s)).collect()",
    ),
    ("ResponseChannel", "send"): Op(
        wit.RESPONSE_CHANNEL, "send", ("text",), "ChannelAnswer", "ChannelAnswer",
        "response_channel::send",
        "{{ let a = {}; cores::ChannelAnswer {{ session: units(&a.session), "
        "delivered: a.delivered }} }}", "message",
    ),
    ("EventEmitter", "emit"): Op(
        wit.EVENT_EMITTER, "emit", ("event",), "bool", "Bool", "event_emitter::emit", noun="event",
    ),
    ("Notifier", "notify"): Op(
        wit.NOTIFIER, "notify", ("message",), "bool", "Bool", "notifier::notify", noun="message",
    ),
    ("HTTPClient", "fetch"): Op(
        wit.HTTP_CLIENT, "fetch", ("url",), f"Result<{TEXT}, {TEXT}>",
        f"core.result.Result ({_V}) ({_V})", "http_client::fetch",
        "{}.map(|s| units(&s)).map_err(|s| units(&s))", "fetch",
    ),
    ("HTTPClient", "get"): Op(
        wit.HTTP_CLIENT, "get", ("url",), TEXT, _V, "http_client::get", "units(&{})", "fetch",
    ),
    ("Clock", "now"): Op(
        wit.CLOCK, "now", (), "u64", "Std.U64", "wall_clock::now", "{}.seconds",
    ),
    ("StateHandle", "stored"): Op(
        wit.STATE_READ, "stored", ("key",), f"Option<{TEXT}>", f"Option ({_V})",
        "state_read::get", "{}.map(|s| units(&s))",
    ),
    ("StateHandle", "put"): Op(
        wit.STATE_RW, "put", ("key", "value"), "()", "", "state_rw::put", noun="write",
    ),
    ("StateHandle", "delete"): Op(
        wit.STATE_RW, "delete", ("key",), "()", "", "state_rw::delete", noun="deletion",
    ),
}  # fmt: skip
READS = {"LLMClient": "infer", "DBHandle": "lookup", "Clock": "now", "StateHandle": "stored"}


# ── What a node needs ────────────────────────────────────────────────


@dataclass(frozen=True)
class Plan:
    """A node as its project is made from it."""

    system: System
    graph: str
    node: dict
    data: tuple[str, ...]
    grants: tuple[str, ...]
    reads: tuple[Op, ...]
    logged: Op | None  # the one operation outside that its contract speaks of, if it acts
    others: tuple[Op, ...]  # those it may call and the contract says nothing of
    withheld: tuple[Op, ...] = ()  # those the contract rules out, which its host does not offer

    @property
    def name(self) -> str:
        return self.node["name"]

    @property
    def entry(self) -> str:
        return re.sub(r"(?<!^)(?=[A-Z][a-z])|(?<=[a-z0-9])(?=[A-Z])", "_", self.name).lower()

    @property
    def ops(self) -> tuple[Op, ...]:
        return (*self.reads, *([self.logged] if self.logged else ()), *self.others)


def needs_proof(system: System, graph: str, name: str) -> bool:
    """A node that acts outside, in a graph under obligation."""
    g = system.graphs[graph]
    node = node_of(g, name)
    return bool(g.get("obligations")) and any(
        statements.acts_outside(i) for i in node["inputs"] if i in g["capabilities"]
    )


def plan(system: System, graph: str, name: str) -> Plan:
    g = system.graphs[graph]
    node = node_of(g, name)
    grants = tuple(i for i in node["inputs"] if i in g["capabilities"])
    data = tuple(i for i in node["inputs"] if i not in g["capabilities"])
    if any("[" in i for i in grants if i.startswith("LLMClient<")):
        raise NoStatement("a model with tools, beside an act outside, has no statement here")
    can = [(kind, op) for kind, op, _ in outward_calls.of(list(grants))]
    spoken = {
        (kind, op)
        for line in map(cl.parse, node.get("ensures") or [])
        if line.calls is not None
        for kind, op, _ in _named(line.calls, grants)
    }
    if can and not spoken:  # the shipped nodes' rule (`poc/statements.py`, "sent-silent")
        raise NoStatement(
            f"{name} acts outside, and its contract does not speak of what is sent "
            f"(it may {', '.join(f'{k}.{op}' for k, op in can)})"
        )
    if strange := [f"{k}.{op}" for k, op in can if (k, op) not in OPS]:
        raise NoStatement(f"no core here can be given {', '.join(strange)}")
    withheld: set[tuple[str, str]] = set()
    if len(spoken) > 1:
        # `len(sent) == 1` beside `each sent.put: …`, on a store that can also delete. The core is
        # given no `delete`, so all its calls are the writes, and the line can be proved as it is.
        said = {
            (kind, op)
            for line in map(cl.parse, node.get("ensures") or [])
            if line.calls is not None and line.calls.operation and not _of_none(line)
            for kind, op, _ in _named(line.calls, grants)
        }
        rest = spoken - said
        one = {OPS[c].interface for c in spoken}
        if len(said) != 1 or len(one) != 1:
            both = ", ".join(sorted(f"{k}.{op}" for k, op in spoken))
            raise NoStatement(
                f"the contract speaks of calls to several operations at once: {both}. It can be "
                "stated if its lines name one of them, as `each sent.put: …` does, and the "
                "others are of the same capability"
            )
        spoken, withheld = said, rest
    reads = []
    for grant in grants:
        head = outward_calls.granted(grant)[0] or grant.partition("<")[0]
        if head in READS and not (head == "DBHandle" and "read>" not in grant):
            read = OPS[head, READS[head]]
            if head == "StateHandle" and "read-write" in grant:
                read = replace(read, interface=wit.STATE_RW, call="state_rw::get")
            reads.append(read)
    if len({op.name for op in reads}) < len(reads):
        raise NoStatement("two grants of one kind, which a core could not tell apart")
    others = tuple(OPS[c] for c in can if c not in spoken | withheld)
    never = tuple(OPS[c] for c in can if c in withheld)
    logged = OPS[spoken.pop()] if spoken else None
    return Plan(system, graph, node, data, grants, tuple(reads), logged, others, never)


def _of_none(line: cl.Line) -> bool:
    """`len(sent.delete) == 0`: a line that names an operation to rule it out."""
    a = line.atom
    return isinstance(a, cl.Length) and (a.op, a.n) == ("==", 0)


def _named(calls: cl.Calls, grants: tuple[str, ...]) -> list:
    made = outward_calls.named(calls, list(grants))
    if isinstance(made, str):
        raise NoStatement(made)
    return made


# ── Types ────────────────────────────────────────────────────────────

_RESERVED = {
    "as", "break", "const", "continue", "crate", "else", "enum", "extern", "false", "fn", "for",
    "if", "impl", "in", "let", "loop", "match", "mod", "move", "mut", "pub", "ref", "return",
    "self", "static", "struct", "super", "trait", "true", "type", "unsafe", "use", "where",
    "while", "async", "await", "dyn", "abstract", "box", "do", "final", "macro", "override",
    "priv", "try", "typeof", "unsized", "virtual", "yield", "gen",
    # and Lean's, for a field's name after translation
    "by", "def", "end", "from", "fun", "have", "instance", "namespace", "open", "show", "then",
    "theorem", "variable", "with",
}  # fmt: skip
_TAKEN = {"Host", "ChannelAnswer", "Node", "World", "Value", "Vec", "Option", "Result", "String"}


def camel(value: str) -> str:
    """An enum's value or a role, as its Rust variant: as `statements` names it in Lean."""
    made = statements._constructor(value)[1:]
    if not re.fullmatch(r"[A-Z][A-Za-z0-9]*", made):
        raise NoStatement(f"{value!r} is no name for a variant")
    return made


@dataclass
class Types:
    """The Rust types of a node's values, each named once, in the order they are needed."""

    shapes: go.Shapes
    output: str  # what an output of several roles is called

    def __post_init__(self) -> None:
        self.made: dict[str, tuple[str, dict[str, Any]]] = {}

    def rust(self, t: Type) -> str:
        if roles := sum_roles(t):
            of = {r: sum_variant_type(t, r) for r in roles}
            self._add(self.output, "sum", {r: (v, self.rust(v)) for r, v in of.items()})
            return self.output
        if isinstance(t, TApp) and t.head in ("Untrusted", "List") and len(t.args) == 1:
            inner = self.rust(t.args[0])
            return inner if t.head == "Untrusted" else f"Vec<{inner}>"
        if not isinstance(t, TName):
            raise NoStatement("a type that no core has")
        if t.name in ("String", "Int", "Bool"):
            return {"String": TEXT, "Int": "i64", "Bool": "bool"}[t.name]
        if t.name in self.shapes.enums:
            self._add(t.name, "enum", {v: camel(v) for v in self.shapes.enums[t.name]})
        elif t.name in self.shapes.records:
            fields = {f: parse_type(s) for f, s in self.shapes.records[t.name].items()}
            if bad := [f for f in fields if f in _RESERVED or not re.fullmatch(r"[a-z]\w*", f)]:
                raise NoStatement(f"{t.name}: no core can have a field called {bad[0]!r}")
            self._add(t.name, "record", {f: (v, self.rust(v)) for f, v in fields.items()})
        else:
            raise NoStatement(f"the record {t.name} has no shape")
        return t.name

    def _add(self, name: str, form: str, parts: dict[str, Any]) -> None:
        if name in _TAKEN or not re.fullmatch(r"[A-Z]\w*", name):
            raise NoStatement(f"no core can have a type called {name!r}")
        if self.made.get(name, (form, parts)) != (form, parts):
            raise NoStatement(f"two types are called {name!r}")
        self.made.setdefault(name, (form, parts))

    def declarations(self) -> str:
        out = []
        for name, (form, parts) in self.made.items():
            if form == "record":
                rows = [f"    pub {f}: {r}," for f, (_, r) in parts.items()]
                out.append(f"#[derive(Clone)]\npub struct {name} {{\n" + "\n".join(rows) + "\n}")
            elif form == "enum":
                rows = [f"    {v}," for v in parts.values()]
                out.append(
                    f"#[derive(Clone, Copy)]\npub enum {name} {{\n" + "\n".join(rows) + "\n}"
                )
            else:
                rows = [f"    {camel(r)}({rust})," for r, (_, rust) in parts.items()]
                out.append(f"pub enum {name} {{\n" + "\n".join(rows) + "\n}")
        return "\n\n".join(out) + "\n"


# ── The core crate ───────────────────────────────────────────────────


def _shared_text() -> str:
    """The text helpers of the shipped cores, which `Proofs/Text.lean` is about, as they are."""
    lib = (PROOFS / "cores" / "src" / "lib.rs").read_text()
    a, b = dev.section_span(lib, "Shared by the feed nodes")
    return lib[lib.index("/// `char::is_whitespace`", a) : b].strip() + "\n"


def _header(section: str, artifact: str) -> str:
    return f"// ── {section}: {artifact} ".ljust(72, "─")


def _trait(p: Plan) -> str:
    rows = []
    for op in p.ops:
        args = "".join(f", {a}: &{TEXT}" for a in op.args)
        ret = "" if op.ret == "()" else f" -> {op.ret}"
        if op in p.others:
            rows.append(f"    /// The statement says nothing of a call to `{op.name}`.")
        rows.append(f"    fn {op.name}(&mut self{args}){ret};")
    return "pub trait Host {\n" + "\n".join(rows) + "\n}\n"


def core_crate(p: Plan) -> tuple[str, Types]:
    types = Types(p.system.shapes, f"{p.name}Output")
    ins = [types.rust(parse_type(i)) for i in p.data]
    out = types.rust(parse_type(p.node["output"]))
    args = "".join(f", in{i}: {t}" for i, t in enumerate(ins))
    answer = (
        "pub struct ChannelAnswer {\n    pub session: Vec<u32>,\n    pub delivered: bool,\n}\n\n"
    )
    lib = "\n".join([
        "//! One node's core, with the types and the host that code made for it. Text is\n"
        "//! `Vec<u32>` of Unicode code points: Aeneas has no model of `str`.\n",
        _header("Shared by every core", "text"), "", _shared_text(),
        _header("Shared by this change", "records"), "", types.declarations(),
        _header("Shared by this node", "host"), "",
        (answer if any(op.ret == "ChannelAnswer" for op in p.ops) else "") + _trait(p),
        _header(p.name, f"node_{p.entry}"), "",
        f"pub fn {p.entry}<H: Host>(host: &mut H{args}) -> {out} {{\n    todo!()\n}}\n",
    ])  # fmt: skip
    return lib, types


# ── The shell ────────────────────────────────────────────────────────


def _reader(rust: str, v: str) -> str:
    """Rust that reads JSON `v: &Value` as an `Option` of a core type."""
    if rust == TEXT:
        return f"{v}.as_str().map(units)"
    if rust in ("i64", "bool"):
        return f"{v}.as_{rust}()"
    if rust.startswith("Vec<"):
        each = _reader(rust[4:-1], "x")
        return f"{v}.as_array().and_then(|l| l.iter().map(|x| {each}).collect::<Option<Vec<_>>>())"
    return f"read_{rust}({v})"


def _writer(rust: str, v: str) -> str:
    """Rust that writes `v`, a reference to a core value, as a JSON `Value`."""
    if rust == TEXT:
        return f"Value::from(words({v}))"
    if rust in ("i64", "bool"):
        return f"Value::from(*{v})"
    if rust.startswith("Vec<"):
        return f"Value::Array({v}.iter().map(|x| {_writer(rust[4:-1], 'x')}).collect())"
    return f"write_{rust}({v})"


def _conversions(types: Types) -> str:
    out = []
    for name, (form, parts) in types.made.items():
        full = f"cores::{name}"
        if form == "record":
            reads = [f"        {f}: {_reader(r, f'(&v[{json.dumps(f)}])')}?,"
                     for f, (_, r) in parts.items()]  # fmt: skip
            writes = [f"        {json.dumps(f)}: {_writer(r, f'(&x.{f})')},"
                      for f, (_, r) in parts.items()]  # fmt: skip
            read = f"    Some({full} {{\n" + "\n".join(reads) + "\n    })"
            write = "    json!({\n" + "\n".join(writes) + "\n    })"
        elif form == "enum":
            reads = [f"        {json.dumps(v)} => {full}::{c}," for v, c in parts.items()]
            writes = [f"        {full}::{c} => {json.dumps(v)}," for v, c in parts.items()]
            read = ("    Some(match v.as_str()? {\n" + "\n".join(reads)
                    + "\n        _ => return None,\n    })")  # fmt: skip
            write = "    Value::from(match x {\n" + "\n".join(writes) + "\n    })"
        else:
            reads = [f"        {json.dumps(r)} => {full}::{camel(r)}({_reader(t, 'v')}?),"
                     for r, (_, t) in parts.items()]  # fmt: skip
            writes = [f'        {full}::{camel(r)}(y) => json!({{"role": {json.dumps(r)}, '
                      f'"value": {_writer(t, "y")}}}),' for r, (_, t) in parts.items()]  # fmt: skip
            read = ('    let role = v["role"].as_str()?;\n    let v = &v["value"];\n'
                    "    Some(match role {\n" + "\n".join(reads)
                    + "\n        _ => return None,\n    })")  # fmt: skip
            write = "    match x {\n" + "\n".join(writes) + "\n    }"
        out.append(f"fn read_{name}(v: &Value) -> Option<{full}> {{\n{read}\n}}\n\n"
                   f"fn write_{name}(x: &{full}) -> Value {{\n{write}\n}}")  # fmt: skip
    return "\n\n".join(out)


def _imports(p: Plan) -> list[str]:
    return wit.interfaces_for_node(p.node, p.system.graphs[p.graph]["capabilities"])


def _world(p: Plan) -> str:
    # An interface of the world's own package goes by its bare name.
    own = f"{wit.WIT_PACKAGE}/"
    names = [i.removeprefix(own).split("@")[0] if i.startswith(own) else i for i in _imports(p)]
    rows = "\n".join(f"    import {i};" for i in names)
    return (
        "package aap:caps@0.1.0;\n\n// Made by poc/change/proved.py for one node of a change.\n"
        f"world change-node {{\n{rows}\n"
        "    export run: func(inputs: list<string>) -> result<string, string>;\n}\n"
    )


def shell(p: Plan, types: Types) -> str:
    uses = []
    for interface in _imports(p):
        package, _, rest = interface.partition("/")
        module = "::".join(package.split(":")) + "::" + rest.split("@")[0].replace("-", "_")
        uses.append(f"use crate::{module};")
    functions = []
    for op in p.ops:
        args = "".join(f", {a}: &{TEXT}" for a in op.args)
        call = f"{op.call}({', '.join(f'&words({a})' for a in op.args)})"
        ret = "" if op.ret == "()" else " -> " + re.sub(r"\bChannel", "cores::Channel", op.ret)
        functions.append(f"    fn {op.name}(&mut self{args}){ret} {{\n"
                         f"        {op.back.format(call)}\n    }}")  # fmt: skip
    read = [
        f'        let v{i}: Value = serde_json::from_str(inputs.get({i}).ok_or("an input is '
        f'missing")?).map_err(|e| e.to_string())?;\n'
        f"        let in{i} = {_reader(types.rust(parse_type(t)), f'(&v{i})')}"
        f'.ok_or("input {i} is off its shape")?;'
        for i, t in enumerate(p.data)
    ]
    given = "".join(f", in{i}" for i in range(len(p.data)))
    out = types.rust(parse_type(p.node["output"]))
    return "\n".join([
        f"//! `{p.name}`: its core, run in the world `change-node`. Made by code.",
        "#![allow(non_snake_case, dead_code, unused_parens)]", "",
        'wit_bindgen::generate!({ path: "../../../poc/sandbox/wit", world: "change-node", '
        "generate_all });", "", *uses, "use serde_json::{json, Value};", "",
        "fn units(s: &str) -> Vec<u32> {\n    s.chars().map(|c| c as u32).collect()\n}", "",
        "// A code point that is no character is a fault of the core, and stops the node.",
        "fn words(v: &[u32]) -> String {\n    v.iter().map(|c| char::from_u32(*c)"
        '.expect("a code point")).collect()\n}', "",
        _conversions(types), "", "struct World;", "", "impl cores::Host for World {",
        "\n\n".join(functions), "}", "", "struct Node;", "", "impl Guest for Node {",
        "    fn run(inputs: Vec<String>) -> Result<String, String> {", *read,
        f"        let out = cores::{p.entry}(&mut World{given});",
        f"        Ok({_writer(out, '(&out)')}.to_string())", "    }", "}", "", "export!(Node);", "",
    ])  # fmt: skip


# ── The statement ────────────────────────────────────────────────────


def _lean_type(rust: str) -> str:
    if rust in ("u32", "i64", "bool"):
        return {"u32": "Std.U32", "i64": "Std.I64", "bool": "Bool"}[rust]
    if rust.startswith("Vec<"):
        inner = _lean_type(rust[4:-1])
        return f"alloc.vec.Vec {f'({inner})' if ' ' in inner else inner}"
    return rust


def _size(rust: str, term: str) -> str | None:
    """A Lean term for how much text a value holds, or None for one that holds none."""
    if rust == TEXT:
        return f"{term}.val.length"
    if rust.startswith("Vec<"):
        inner = _size(rust[4:-1], "x")
        return f"({term}.val.map (fun x => {f'{inner} + 1' if inner else '1'})).sum"
    return None if rust in ("i64", "bool") else f"size_{rust} {term}"


def _sizes(types: Types) -> str:
    out = []
    for name, (form, parts) in types.made.items():
        if form == "record":
            terms = [s for f, (_, r) in parts.items() if (s := _size(r, f"x.{f}"))]
            out.append(f"@[simp] def size_{name} (x : {name}) : Nat := "
                       + (" + ".join(terms) or "0"))  # fmt: skip
        elif form == "enum":
            out.append(f"@[simp] def size_{name} (_ : {name}) : Nat := 0")
    return "\n\n".join(out)


def _logged_type(op: Op) -> str:
    return " \u00d7 ".join(["List Std.U32"] * len(op.args))


def hosts(p: Plan, types: Types) -> str:
    """The recorder over the node's host: the one operation is logged, the rest passed on. A node
    that does not act has none, and its statement is of its output alone."""
    head = (
        "/-\nMade by poc/change/proved.py for one node: how its statement observes its host.\n"
        "-/\nimport Cores\n\nopen Aeneas Aeneas.Std Result\nopen cores\n\nnamespace Statements\n\n"
    )
    sizes = "/-! How much text a value holds. -/\n\n" + _sizes(types) + "\n\nend Statements\n"
    if p.logged is None:
        return head + sizes
    rows = []
    for op in p.ops:
        args = " ".join(op.args)
        noted = ", ".join(f"{a}.val" for a in op.args)
        noted = f"({noted})" if len(op.args) > 1 else noted
        log = f"st.2 ++ [{noted}]" if op is p.logged else "st.2"
        call = f"inst.{op.name} st.1 {args}".rstrip()
        bind, give = ("h'", f"ok (h', {log})") if op.ret == "()" else (
            "(res, h')", f"ok (res, (h', {log}))")  # fmt: skip
        rows.append(f"  {op.name} := fun st{' ' + args if args else ''} => do\n"
                    f"    let {bind} ← {call}\n    {give}")  # fmt: skip
    return (
        head
        + f"/-- The host, wrapped: each `{p.logged.name}` is logged whole, and then answered by "
        "`inst`. -/\n"
        "def logging {H : Type} (inst : Host H) :\n"
        f"    Host (H \u00d7 List ({_logged_type(p.logged)})) where\n"
        + "\n".join(rows)
        + "\n\n"
        + sizes
    )


def _paths(root: str, term: str, t: Type, types: Types) -> Iterator[tuple[str, str, str]]:
    """(path, Lean term, Rust type) of everything a contract may name under one value."""
    if isinstance(t, TApp) and t.head == "Untrusted" and len(t.args) == 1:
        # A core is given the value and not its mark; a contract goes through `value` to it.
        [(_, whole, rust), *_] = found = list(_paths(f"{root}.value", term, t.args[0], types))
        yield root, whole, rust
        yield from found
        return
    rust = types.rust(t)
    yield root, f"{term}.val" if rust == "i64" or rust.startswith("Vec<") else term, rust
    form, parts = types.made.get(rust, ("", {}))
    if form == "record":
        for f, (inner, _) in parts.items():
            yield from _paths(f"{root}.{f}", f"{term}.{f}", inner, types)


def binding(p: Plan, types: Types) -> dict:
    """What `poc/statements.py` needs to know to write the node's contract in Lean."""
    paths, pools, kinds_of = {}, {}, {}
    ins = [parse_type(i) for i in p.data]
    for i, t in enumerate(ins):
        for path, term, rust in _paths(f"in{i}", f"in{i}", t, types):
            paths[path], kinds_of[path] = term, rust
            if rust == TEXTS:
                pools[path] = f"{term}.map (·.val)"
    for path, term, rust in _paths("out", "out.1", parse_type(p.node["output"]), types):
        paths[path], kinds_of[path] = term, rust
    for line in map(cl.parse, p.node.get("ensures") or []):
        right = str(line.atom.right) if line.calls and isinstance(line.atom, cl.Equal) else ""
        if kinds_of.get(right, TEXT) != TEXT:
            raise NoStatement(
                f"`{line.source}` compares what a call is given, which is text, with `{right}`, "
                "which is not. A node before it can write the value out as a text, for this one "
                "to hand on"
            )
    scopes = {
        "HTTPClient": {"form": "allowlist"},
        "DBHandle": {"form": "mode", "mode": "read"},
        "StateHandle": {
            "form": "mode",
            "mode": "read-write"
            if any(g.startswith("StateHandle") and "read-write" in g for g in p.grants)
            else "read",
        },
    }
    kinds = {g.partition("<")[0] for g in p.grants}
    held = {k: {"inst": "inst", "scope": scopes.get(k, {"form": "instance"})} for k in kinds}
    held |= {k: {"inst": "inst"} for k in kinds & {"LLMClient", "Clock"}}
    returns = [
        "(∀ h" + "".join(f" a{i}" for i in range(len(op.args))) + f", ∃ res, inst.{op.name} h"
        + "".join(f" a{i}" for i in range(len(op.args))) + " = ok res)"
        for op in p.ops
    ]  # fmt: skip
    rust = [types.rust(t) for t in ins]
    total = " + ".join(s for i, r in enumerate(rust) if (s := _named_size(r, f"in{i}"))) or "0"
    given = "".join(f" in{i}" for i in range(len(p.data)))
    if p.logged is None:
        observed = {"run": f"{p.entry} inst host{given}"}
    else:
        args = p.logged.args
        fields = [("m" if len(args) == 1 else f"m.{_place(i, len(args))}")
                  for i in range(len(args))]  # fmt: skip
        observed = {
            "run": f"{p.entry} (Statements.logging inst) (host, []){given}",
            "sent": {
                "operation": p.logged.name, "log": "out.2.2", "var": "m", "noun": p.logged.noun,
                "fields": dict(zip(args, fields, strict=True)),
                "none": [op.name for op in p.withheld],
            },
        }  # fmt: skip
    return {
        "def": f"{p.entry}_spec",
        "binders": "{H : Type} (inst : Host H) (host : H)"
        + "".join(f" (in{i} : {_lean_type(r)})" for i, r in enumerate(rust)),
        "hosts": held,
        "assumptions": [
            *({"lean": r, "prose": f"a call to the host's `{op.name}`, if one is made, returns"}
              for op, r in zip(p.ops, returns, strict=True)),
            {"lean": f"16 * ({total}) + 65536 ≤ Std.Usize.max",
             "prose": "the text of the inputs, sixteen times over and 65,536 code points more, "
                      "fits in a machine word (running out of memory is not modelled)"},
        ],
        "paths": paths,
        "pools": pools,
        **observed,
    }  # fmt: skip


def _named_size(rust: str, term: str) -> str | None:
    size = _size(rust, term)
    return size and size.replace("size_", "Statements.size_")


def _place(i: int, n: int) -> str:
    return ".".join(["2"] * i + (["1"] if i < n - 1 else []))


def statement(p: Plan, types: Types, root: Path) -> tuple[statements.Statement, dict]:
    """The node's statement, made from the graph under `root`."""
    made = binding(p, types)
    spec = {"source": {"graph": f"graphs/{p.graph}.json"}}
    try:
        with contracts.tables(p.system.shapes.texts):
            st = statements.generate(p.name, spec, made, root)
            statements.render_lean_def(st, made)
    except statements.StatementError as e:
        raise NoStatement(str(e)) from e
    lines = [*(p.node.get("requires") or []), *(p.node.get("ensures") or [])]
    if missing := weaker(st, lines):
        raise AssertionError(f"{p.name}: the statement leaves out {missing}")
    return st, made


def weaker(st: statements.Statement, lines: list[str]) -> list[str]:
    """The contract's lines that a statement does not hold, each as the renderer reads it."""
    have = [(c.source, c.atom) for c in st.clauses if c.origin == statements.FROM_GRAPH]
    return [s for s in lines if (s, statements._atom(s)) not in have]


# ── The project ──────────────────────────────────────────────────────

_LIBS = ("Cores", "Hosts", "Statements", "Proofs")


def _lakefile() -> str:
    """The shipped lakefile, less the two libraries that hold the shipped nodes' statements to
    a second copy."""
    text = (PROOFS / "lean" / "lakefile.toml").read_text()
    text = re.sub(r"defaultTargets = \[.*\]", f"defaultTargets = {json.dumps(list(_LIBS))}", text)
    parts = re.split(r"(?=^\[\[lean_lib\]\])", text, flags=re.M)
    kept = [x for x in parts if not re.search(r'^name = "(Reference|Agree)"', x, re.M)]
    return "".join(kept)


@dataclass(frozen=True)
class Project:
    root: Path
    target: dev.Target
    statement: statements.Statement
    lean: str
    prose: tuple[str, ...]


def project(system: System, graph: str, name: str, root: Path) -> Project:
    """Write a node's project under `root`. Raises `NoStatement` if there can be none."""
    p = plan(system, graph, name)
    lib, types = core_crate(p)
    if root.exists():
        shutil.rmtree(root)
    lean = root / "proofs" / "lean"
    for d in ("graphs", "poc/sandbox/rust", "proofs/cores/src", f"proofs/shells/{p.entry}/src",
              "proofs/lean/Proofs"):  # fmt: skip
        (root / d).mkdir(parents=True)
    (root / "graphs" / f"{graph}.json").write_text(json.dumps(system.graphs[graph]))
    st, made = statement(p, types, root)
    with contracts.tables(system.shapes.texts):
        text = statements.render_lean([st], {"nodes": {name: made}})
        record = statements.as_json([st], {"nodes": {name: made}})
    shutil.copytree(PROOFS / "gate", root / "proofs" / "gate",
                    ignore=shutil.ignore_patterns("__pycache__"))  # fmt: skip
    shutil.copytree(ROOT / "poc" / "sandbox" / "wit", root / "poc" / "sandbox" / "wit")
    (root / "poc" / "sandbox" / "wit" / "change.wit").write_text(_world(p))

    cores = root / "proofs" / "cores"
    manifest = (PROOFS / "cores" / "Cargo.toml").read_text()
    (cores / "Cargo.toml").write_text(manifest[: manifest.index("# The writers' shells")])
    (cores / "src" / "lib.rs").write_text(lib)
    shells = root / "proofs" / "shells"
    workspace = (PROOFS / "shells" / "Cargo.toml").read_text()
    workspace = re.sub(r"members = \[.*?^\]", f'members = ["{p.entry}"]', workspace,
                       flags=re.M | re.S)  # fmt: skip
    workspace = "\n".join(x for x in workspace.splitlines() if not x.startswith("lib_common"))
    (shells / "Cargo.toml").write_text(workspace + "\n")
    shutil.copy2(PROOFS / "shells" / "Cargo.lock", shells / "Cargo.lock")
    (shells / p.entry / "Cargo.toml").write_text(
        f'[package]\nname = "shell_{p.entry}"\nversion = "0.1.0"\nedition = "2021"\n\n'
        '[lib]\ncrate-type = ["cdylib"]\n\n[dependencies]\nwit-bindgen = { workspace = true }\n'
        'cores = { workspace = true }\nserde_json = "1"\n'
    )
    (shells / p.entry / "src" / "lib.rs").write_text(shell(p, types))

    for f in ("lean-toolchain", "lake-manifest.json", "deps.sha256"):
        shutil.copy2(PROOFS / "lean" / f, lean / f)
    shutil.copy2(PROOFS / "lean" / "Proofs" / "Text.lean", lean / "Proofs" / "Text.lean")
    (lean / "lakefile.toml").write_text(_lakefile())
    (lean / "Hosts.lean").write_text(hosts(p, types))
    (lean / "Statements.lean").write_text(text)
    (lean / "Cores.lean").write_text("-- made by the gate from the core\n")
    (root / "proofs" / "statements.json").write_text(json.dumps(record, ensure_ascii=False))
    pinned = ("Hosts.lean", "Statements.lean", "Cores.lean", "lakefile.toml", "lean-toolchain",
              "lake-manifest.json", "deps.sha256")  # fmt: skip
    (root / "proofs" / "statements.sha256").write_text(
        "".join(f"{hashlib.sha256((lean / f).read_bytes()).hexdigest()}  {f}\n" for f in pinned)
    )
    (lean / ".lake").mkdir()
    packages = (PROOFS / "lean" / ".lake" / "packages").resolve()
    if packages.is_dir():
        (lean / ".lake" / "packages").symlink_to(packages)
    target = dev.Target(
        node=name, graph=graph, section=name, artifact=f"node_{p.entry}", shell=p.entry,
        entry=p.entry, proof=f"Proofs/{name}.lean", theorem=f"Proofs.{p.entry}_holds",
        statement=f"Statements.{p.entry}_spec",
    )  # fmt: skip
    return Project(root, target, st, text, tuple(record["statements"][name]["prose"]))


# ── What the report needs to say of it ───────────────────────────────


def fixed_message(node: Mapping[str, Any]) -> bool:
    """Whether the contract gives the words of a message, with or without holes. The form was
    designed after the change made by hand, so such nodes are reported apart."""
    lines = map(cl.parse, node.get("ensures") or [])
    return any(
        isinstance(x.each, cl.Calls)
        and (
            (isinstance(x.atom, cl.Equal)
             and any(isinstance(s, cl.Text) for s in (x.atom.left, x.atom.right)))
            or (isinstance(x.atom, cl.Compare) and isinstance(x.atom.value, str))
        )
        for x in lines
    )  # fmt: skip
