"""Proved nodes' statements, generated from the graph (weave P1.2, design D20, D21).

The gate owns every proved node's statement: this module writes it, from the graph as
overlaid (`proofs/overlay.json`), so a contract edit changes the statement, its prose
and its hash, and the old proof is refused until it is redone.

**One shape** (D21, after Rattle's `partial allows pre run post`). A statement is

    total allows pre run post

read as: for every host the clause grants, under the assumptions and the `requires`,
the core *returns* (no panic, overflow or divergence) and the `allows` and `ensures`
clauses hold of what it returned and what it asked of its host. Its parts:

- **assumed**: what is assumed of the host and the machine (its calls return; the
  prompt's length fits a machine word). Written with the renderer's binding; never from the graph.
- **pre**: the node's `requires`, from the graph only (the overlay may not add one).
- **allows**: the capability clause, as the hosts the statement quantifies over (one
  per granted kind, checked against the binding), and each `Calls` budget.
- **post**: the node's `ensures`, from the graph and then the overlay: of its output, and of
  `sent`, the calls it made outside (`len(sent) == 1`, `each sent.send: it.text == in0.text`).
- **supplement**: the clauses the graph cannot state (D20), pinned with the binding
  and labelled "added at the gate".

**Prover-neutral first** (D21: keep the way open to Rattle). `generate` builds a tree of
`Clause`s that names graph paths, never Lean. `render_lean` turns it into Lean through
the binding (`proofs/lean/nodes.json`, whose `paths` read each graph path off the
core's terms); `render_prose` turns the same tree into English. Both read one tree, so
a clause's prose and its Lean cannot drift apart. Only the renderer, the binding, the
supplement's text and `Hosts.lean` are Lean-specific.

**Fail closed.** A path the binding does not map, a granted kind it does not model, a
scoped grant it cannot state, a predicate form it cannot render, or `requires` that
contradict each other, refuse generation with a reason. `MISLEADING` lists the ways a
generated statement can still say less than it reads; each has a test.

Stdlib-only, so the staleness check (5.3) can run in `make build`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import contract_language as cl
import outward_calls

from . import contracts

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "proofs" / "overlay.json"
BINDING = ROOT / "proofs" / "lean" / "nodes.json"
LEAN_OUT = ROOT / "proofs" / "lean" / "Statements.lean"
JSON_OUT = ROOT / "proofs" / "statements.json"

# Where a clause comes from: what the receipt says of it (5.1).
FROM_GRAPH = "from the graph"
# A line or budget the overlay adds: not in the graph, and never checked at run time
# (the runtime does not read the overlay). Labelled apart so a reader cannot take it for
# the graph's own (the 5.9 adversarial review: a budget such as `Calls<'1'>` is not in
# the graph at all).
AS_OVERLAID = "from the overlay, not the graph"
AT_GATE = "added at the gate"
ASSUMED = "stated at the gate"
# The parts of `total allows pre run post`, in the order they are rendered.
# The recorder's log, in every binding's `run`: what the body asked of its host.
SENT_LOG = "out.2.2"

PARTS = ("assumed", "pre", "allows", "post", "supplement")

_LEAN_OPS = {"==": "=", "!=": "≠", "<=": "≤", ">=": "≥", "<": "<", ">": ">"}
_PROSE_OPS = {"==": "exactly", "!=": "not", "<=": "at most", ">=": "at least",
              "<": "under", ">": "over"}  # fmt: skip
_CAPABILITY = re.compile(r"^([A-Z][A-Za-z]*)(?:<(.*)>)?$")


class StatementError(ValueError):
    """A statement could not be generated: the reason names the node and the cause."""


# ── The tree ────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Clause:
    """One conjunct (or, under `pre`/`assumed`, one hypothesis) of a statement.

    `atom` is prover-neutral: a tuple whose first element names its form, over graph
    paths (`in1.date`, `out.overview`, `sent.amount`) or a capability kind."""

    part: str
    origin: str
    source: str  # the contract line, the budget, or the supplement's prose
    atom: tuple

    def as_dict(self) -> dict:
        return {"part": self.part, "origin": self.origin, "source": self.source,
                "atom": list(self.atom)}  # fmt: skip


@dataclass
class Statement:
    node: str
    definition: str
    clauses: list[Clause] = field(default_factory=list)
    # "total": the core returns, and the clauses hold (Aeneas's `x ⦃ r => P r ⦄`).
    # "partial": if the core returns, the clauses hold; a receipt says "partial".
    correctness: str = "total"
    # What one entry of the binding's log of what is sent is called.
    sent_noun: str = "payment"

    def part(self, name: str) -> list[Clause]:
        return [c for c in self.clauses if c.part == name]


# ── Reading the graph as overlaid ───────────────────────────────────


def _kind(grant: str) -> tuple[str, str | None]:
    m = _CAPABILITY.match(grant.strip())
    if m is None:
        raise StatementError(f"not a capability type: {grant!r}")
    return m.group(1), m.group(2)


def node_source(name: str, spec: dict, root: Path = ROOT) -> dict:
    """The node as the graph declares it: its data inputs, its grants, its contract."""
    source = spec.get("source", {})
    if "graph" in source:
        graph = json.loads((root / source["graph"]).read_text())
        caps = set(graph.get("capabilities", []))
        node = next((n for n in graph["nodes"] if n["name"] == name), None)
        if node is None:
            raise StatementError(f"{name}: no node of that name in {source['graph']}")
        return {
            "where": source["graph"],
            "data": [i for i in node["inputs"] if i not in caps],
            "grants": [i for i in node["inputs"] if i in caps],
            "requires": list(node.get("requires", [])),
            "ensures": list(node.get("ensures", [])),
        }
    if "library" in source:
        from .agentdojo.library import CATALOGUE  # stdlib-only (AGENTS.md)

        entry = CATALOGUE.get(source["library"])
        if entry is None:
            raise StatementError(f"{name}: no library entry {source['library']!r}")
        # A library node is proved for every grant of its kind: the scope is the
        # graph's, enforced at the crossing, and not stated here.
        grants = [entry.capability] if entry.capability else []
        return {"where": f"library:{entry.name}", "data": list(entry.inputs or ()),
                "grants": grants, "requires": [], "ensures": []}  # fmt: skip
    raise StatementError(f"{name}: the overlay gives no source")


def _atom(text: str) -> tuple:
    """A contract line's tree form. Its paths are the graph's (`in0.x`, `out.x`), its lists of
    calls `sent…`, and a text is `("text", part, …)`, each part `("fixed", words)`, a path, or
    `("table", name, path)`."""
    line = cl.parse(text)
    a, each = line.atom, line.each
    if line.guard is not None:
        # Not rendered, and never dropped: a statement silently weaker than the contract
        # would let a proof stand for more than it proves (second-coverage-run 2.5).
        raise StatementError(f"no tree form for a guard yet: {text!r}")
    if line.answer is not None or (line.calls is not None and line.calls.side == "asked"):
        raise StatementError(f"no tree form for what was asked or answered yet: {text!r}")
    if isinstance(each, cl.Calls):
        if each.argument is not None:
            raise StatementError(f"no tree form for an `each` over an argument yet: {text!r}")
        if isinstance(a, cl.Equal):
            # One side is `it`, the call; a text is always on the right.
            mine, other = (a.left, a.right) if a.left.root == "it" else (a.right, a.left)
            assert isinstance(mine, cl.Path)
            return ("call-eq", str(each), ".".join(mine.rest), _value(other))
        if isinstance(a, cl.Compare) and a.op == "==" and isinstance(a.value, str):
            return ("call-eq", str(each), ".".join(a.path.rest), ("text", ("fixed", a.value)))
        if isinstance(a, cl.Among):
            return ("call-in", str(each), ".".join(a.path.rest), str(a.pool))
        raise StatementError(f"no tree form for this line on a call yet: {text!r}")
    if each is not None:
        if isinstance(a, cl.Among) and not a.path.rest and not each.rest:
            return ("each-in", "out", str(a.pool))
        raise StatementError(f"no tree form for this `each` yet: {text!r}")
    if isinstance(a, cl.Length):
        return ("count" if isinstance(a.of, cl.Calls) else "len", str(a.of), a.op, a.n)
    if isinstance(a, cl.Member):
        return ("in", str(a.path), list(a.values))
    if isinstance(a, cl.Compare):
        return ("cmp", str(a.path), a.op, a.value)
    if isinstance(a, cl.Equal):
        return ("eq", str(a.left), _value(a.right))
    raise StatementError(f"no tree form for {text!r}")


def _value(v: cl.Path | cl.Text) -> str | tuple:
    if isinstance(v, cl.Path):
        return str(v)
    parts = []
    for p in v.parts:
        if isinstance(p, cl.Lookup):
            parts.append(("table", p.table, str(p.path)))
        else:
            parts.append(str(p) if isinstance(p, cl.Path) else ("fixed", p))
    return ("text", *parts)


# The forms that speak of the calls a node makes.
OF_SENT = ("count", "call-eq", "call-in")


def _contradiction(atoms: list[tuple]) -> str | None:
    """`requires` on one length, integer or bool that no input meets: the statement
    would then hold of every body (MISLEADING's `vacuous-requires`). Integers and
    lengths take ==, !=, <, <=, >, >=; bools take == and !=; any literal, == and != and
    `in` (the 5.9 adversarial review: `len(x) == 10` beside `len(x) != 10` was let
    through)."""
    bounds: dict[str, list[float]] = {}
    excluded: dict[str, set] = {}
    bools: dict[str, set] = {}
    # Any literal: the values a path may take (None: unrestricted), and those it may not.
    allowed: dict[str, set | None] = {}
    for a in atoms:
        if a[0] == "in" or (a[0] == "cmp" and a[2] in ("==", "!=")):
            vals = {repr(v) for v in a[2]} if a[0] == "in" else {repr(a[3])}
            if a[0] == "cmp" and a[2] == "!=":
                excluded.setdefault(f"={a[1]}", set()).update(vals)
            else:
                was = allowed.get(a[1])
                allowed[a[1]] = vals if was is None else was & vals
        if a[0] == "cmp" and isinstance(a[3], bool) and a[2] in ("==", "!="):
            can = bools.setdefault(a[1], {True, False})
            can &= {a[3]} if a[2] == "==" else {not a[3]}
            continue
        if a[0] == "len" or (
            a[0] == "cmp" and isinstance(a[3], int) and not isinstance(a[3], bool)
        ):
            key = f"len({a[1]})" if a[0] == "len" else a[1]
            lo, hi = bounds.setdefault(key, [float("-inf"), float("inf")])
            if a[0] == "len":
                lo = max(lo, 0)
            op, n = a[2], a[3]
            if op == "==":
                lo, hi = max(lo, n), min(hi, n)
            elif op == "!=":
                excluded.setdefault(key, set()).add(n)
            elif op == ">=":
                lo = max(lo, n)
            elif op == ">":
                lo = max(lo, n + 1)
            elif op == "<=":
                hi = min(hi, n)
            elif op == "<":
                hi = min(hi, n - 1)
            bounds[key] = [lo, hi]
    for key, (lo, hi) in bounds.items():
        if lo > hi:
            return key
        if hi - lo < 1_000_000:  # a finite range: is every value in it excluded?
            gone = {n for n in excluded.get(key, ()) if lo <= n <= hi}
            if len(gone) == hi - lo + 1:
                return key
    for key, ok in bools.items():
        if not ok:
            return key
    for key, vals in allowed.items():
        if vals is not None and not (vals - excluded.get(f"={key}", set())):
            return key
    return None


_TOOLS = re.compile(r"^\[(.*)\]$")
_MODE = re.compile(r"^'([^']+)'\s*,\s*(read|read-write)$")


# The tools a model may be granted that only read. Any other is taken to act outside.
READING_TOOLS = frozenset({"lookup"})


def acts_outside(grant: str) -> bool:
    """Whether a grant lets a node do something outside the graph: an operation that
    writes, a fetch, whose URL carries data out, or a model's tool not known only to read."""
    kind, scope = _kind(grant)
    if kind == "LLMClient" and scope not in (None, "inference"):
        tools = {s.strip().strip("'") for s in scope.strip("[]").split(",")}
        return not tools <= READING_TOOLS
    if scope is None:
        return kind in outward_calls.OUTWARD
    return bool(outward_calls.granted(grant)[1])


def _reads_only(host: str | dict) -> bool:
    """The core is handed a host that offers reads only, so by its type it sends nothing,
    whatever the grant would allow."""
    scope = host.get("scope", {}) if isinstance(host, dict) else {}
    return scope.get("form") == "mode" and scope.get("mode") == "read"


def _scope_atom(name: str, kind: str, scope: str | None, host: str | dict) -> tuple:
    """A granted kind's place in the statement: a host quantified over, and its scope.

    - no scope, or `inference`: the host, and nothing more to state;
    - a tool list (`[lookup]`): stated by the binding's template, filled with the
      graph's list, so editing the list changes the statement;
    - an allowlist, or the instance a channel is routed to: the handle's to enforce or
      the shell's to route, and not stated, which the prose says;
    - a store's name and mode (`'seen', read`): the mode is stated by the host's
      interface (the quantified host offers only reads), checked here against the
      grant; the name is the shell's routing and is not stated (MISLEADING).
    """
    form = host.get("scope") if isinstance(host, dict) else None
    if form and form.get("form") == "instance" and scope is not None:
        return ("instance", kind, scope)
    if kind == "HTTPClient" and scope is not None:
        # Written like a tool list, and no such thing: it is enforced at the crossing.
        if not form or form.get("form") != "allowlist":
            raise StatementError(f"{name}: no rendering of the allowlist of {kind}<{scope}>")
        return ("allowlist", kind)
    if scope in (None, "inference"):
        return ("host", kind, scope or "")
    if (m := _TOOLS.match(scope)) is not None:
        if not form or form.get("form") != "tools" or "{tools}" not in form.get("lean", ""):
            raise StatementError(f"{name}: no rendering of the tool scope of {kind}<{scope}>")
        tools = [t.strip().strip("'\"") for t in m.group(1).split(",") if t.strip()]
        # Whether the template also states that every unlisted call is refused.
        return ("tools", kind, tools, "Statements.refuses" in form["lean"])
    if (m := _MODE.match(scope)) is not None:
        if not form or form.get("form") != "mode":
            raise StatementError(f"{name}: no rendering of the mode of {kind}<{scope}>")
        if form["mode"] != "read" and m.group(2) == "read":
            raise StatementError(f"{name}: the binding's {kind} host can write; the grant reads")
        return ("mode", kind, m.group(1), form["mode"])
    raise StatementError(f"{name}: no rendering of the scope of {kind}<{scope}>")


def _lean_text(text: str) -> str:
    """A text as the cores hold it: its code points, as a Lean `List Std.U32`."""
    return "[" + ", ".join(f"{ord(c):#x}#u32" for c in text) + "]"


def generate(name: str, spec: dict, binding: dict, root: Path = ROOT) -> Statement:
    """The statement of one proved node, as a prover-neutral tree."""
    src = node_source(name, spec, root)
    correctness = binding.get("correctness", "total")
    if correctness not in ("total", "partial"):
        raise StatementError(f"{name}: correctness is total or partial, not {correctness!r}")
    st = Statement(name, binding["def"], correctness=correctness,
                   sent_noun=binding.get("sent", {}).get("noun", "payment"))  # fmt: skip
    for a in binding.get("assumptions", []):
        st.clauses.append(Clause("assumed", ASSUMED, a["prose"], ("lean", a["lean"])))

    pre: list[tuple] = []
    if spec.get("requires"):
        # The runtime never reads the overlay, so an overlay `requires` would be assumed
        # by the proof and checked by nothing: an input outside it would then fail a
        # proved `ensures` and be classed a trusted-base fault (the 5.9 adversarial
        # review). A precondition belongs in the graph, where the runtime checks it.
        raise StatementError(f"{name}: the overlay may not add a `requires`; put it in the graph")
    for origin, lines in ((FROM_GRAPH, src["requires"]),):
        for line in lines:
            atom = _atom(line)
            if atom[0] == "eq":
                raise StatementError(f"{name}: a relational atom in `requires`: {line!r}")
            pre.append(atom)
            st.clauses.append(Clause("pre", origin, line, atom))
    if (bad := _contradiction(pre)) is not None:
        raise StatementError(f"{name}: its `requires` contradict each other on {bad}; "
                             f"the statement would hold of every body")  # fmt: skip

    # The capability clause: one quantified host per granted kind, as the binding has
    # them. A kind the core never sees would be stated of nothing (MISLEADING).
    kinds = {}
    for grant in src["grants"]:
        kind, scope = _kind(grant)
        kinds[kind] = scope
    modelled = set(binding.get("hosts", {}))
    if set(kinds) != modelled:
        raise StatementError(f"{name}: the clause grants {sorted(kinds)}, the binding "
                             f"quantifies over hosts for {sorted(modelled)}")  # fmt: skip
    library = src["where"].startswith("library:")
    for kind, scope in sorted(kinds.items()):
        grant = f"{kind}<{scope}>" if scope else kind
        atom = _scope_atom(name, kind, None if library else scope, binding["hosts"][kind])
        st.clauses.append(Clause("allows", FROM_GRAPH, grant, atom))
    for kind, n in sorted(spec.get("budget", {}).items()):
        if kind not in kinds:
            raise StatementError(f"{name}: a budget on {kind}, which the clause does not grant")
        st.clauses.append(Clause("allows", AS_OVERLAID, f"Calls<'{n}'> on {kind}",
                                 ("calls", kind, int(n))))  # fmt: skip

    for origin, lines in ((FROM_GRAPH, src["ensures"]), (AS_OVERLAID, spec.get("ensures", []))):
        for line in lines:
            st.clauses.append(Clause("post", origin, line, _atom(line)))
    for s in binding.get("supplement", []):
        st.clauses.append(Clause("supplement", AT_GATE, s["prose"], ("lean", s["lean"])))
    # A node that acts outside says what it sends: in the graph's own lines, or in a clause
    # added at the gate, marked by hand, which must name the log. Whether either says enough
    # is for review; the obligations report lists what the graph leaves unsaid.
    said = [s for s in binding.get("supplement", []) if s.get("sends")]
    if bad := [s["prose"] for s in said if SENT_LOG not in s["lean"]]:
        raise StatementError(f"{name}: marked as speaking of what is sent, without naming the "
                             f"log: {bad[0]!r}")  # fmt: skip
    for c in st.clauses:
        if c.atom[0] in OF_SENT:
            _one_log(name, binding, c.atom[1], src["grants"], library)
    if not (said or any(c.atom[0] in OF_SENT for c in st.clauses)) and any(
        acts_outside(g) and not _reads_only(binding["hosts"][_kind(g)[0]]) for g in src["grants"]
    ):
        raise StatementError(f"{name}: it acts outside the graph, and its statement does not "
                             f"speak of what is sent")  # fmt: skip
    return st


# ── Rendering: Lean ─────────────────────────────────────────────────


def _path(name: str, binding: dict, path: str) -> str:
    lean = binding.get("paths", {}).get(path)
    if lean is None:
        raise StatementError(f"{name}: the binding does not map the path {path!r}")
    return lean


def _paren(expr: str) -> str:
    return f"({expr})" if " " in expr else expr


def _one_log(
    name: str, binding: dict, calls: str, grants: list[str], library: bool = False
) -> None:
    """Refuse a line whose calls are more than the one operation, of one grant, that the
    binding logs: the statement would count some of them and be read as of all. A library
    node is proved for every grant of its kind, and each leaves it one operation, the
    binding's; so there the scope is not asked. An operation that the binding says the host
    does not offer (`none`) cannot be called, so every line about it is of no calls."""
    never = (binding.get("sent") or {}).get("none", ())
    if _split(calls)[1] in never:
        return
    logged = _log(name, binding, calls)["operation"]
    kinds = [outward_calls.granted(g)[0] for g in grants]
    if library and len(kinds) == 1 and logged in outward_calls.OUTWARD.get(kinds[0], {}):
        return
    made = outward_calls.named(cl.Calls(*_split(calls)), grants)
    if isinstance(made, str):
        raise StatementError(f"{name}: {made}")
    made = [c for c in made if c[1] not in never]
    if [op for _, op, _ in made] != [logged] or kinds.count(made[0][0]) != 1:
        raise StatementError(
            f"{name}: `{calls}` is of {', '.join(f'{k}.{op}' for k, op, _ in made)} on "
            f"{', '.join(grants)}, and the binding logs only `{logged}` of one"
        )


def _split(calls: str) -> tuple[str | None, str | None]:
    parts = calls.split(".")[1:]
    return (parts[-2] if len(parts) > 1 else None, parts[-1] if parts else None)


def _log(name: str, binding: dict, calls: str) -> dict:
    """The binding of the calls a line names. A binding logs one operation of one host, so
    `sent` and that operation's own list are the same log."""
    sent = binding.get("sent")
    if sent is None:
        raise StatementError(f"{name}: a line speaks of `sent`, and the binding logs no calls")
    if calls != "sent" and calls.split(".")[-1] != sent["operation"]:
        raise StatementError(f"{name}: the binding logs `{sent['operation']}`, not `{calls}`")
    return sent


def _call_field(name: str, sent: dict, f: str) -> str:
    if f not in sent["fields"]:
        raise StatementError(f"{name}: the log of calls has no field {f!r}")
    return sent["fields"][f]


def _constructor(value: str) -> str:
    """An enum's value as Charon names its constructor: `billing_question`, BillingQuestion."""
    return "." + "".join(w[:1].upper() + w[1:] for w in value.split("_"))


def _lean_value(name: str, binding: dict, value: str | tuple) -> str:
    """The right side of an equality: a path's term, or a text as its code points joined."""
    if isinstance(value, str):
        return _path(name, binding, value)
    joined = []
    for part in value[1:]:
        if isinstance(part, str):
            joined.append(_paren(_path(name, binding, part)))
        elif part[0] == "fixed":
            joined.append(_lean_text(part[1]))
        else:
            rows = contracts.texts().get(part[1])
            if rows is None:
                raise StatementError(f"{name}: there is no table of texts {part[1]!r}")
            of = _path(name, binding, part[2])
            cases = " ".join(f"| {_constructor(v)} => {_lean_text(w)}" for v, w in rows.items())
            joined.append(f"(match {of} with {cases})")
    return " ++ ".join(joined)


def _lean_atom(name: str, binding: dict, atom: tuple) -> str:
    form = atom[0]
    if form == "lean":
        return atom[1]
    if form == "len":
        return f"{_paren(_path(name, binding, atom[1]))}.length {_LEAN_OPS[atom[2]]} {atom[3]}"
    if form == "cmp":
        value = atom[3]
        if isinstance(value, bool):
            return f"{_path(name, binding, atom[1])} {_LEAN_OPS[atom[2]]} {str(value).lower()}"
        path = _path(name, binding, atom[1])
        if isinstance(value, int) and value >= 0 and path.endswith(".val"):
            # Of the number itself. An amount is mapped as its bits, with no `.val`, and a
            # comparison of those would be of another number: refused below.
            return f"{path} {_LEAN_OPS[atom[2]]} {value}"
        raise StatementError(f"{name}: no Lean rendering of a comparison with {value!r}")
    if form == "in":
        raise StatementError(f"{name}: no Lean rendering of set membership yet")
    if form == "each-in":
        return f"(∀ x ∈ {_path(name, binding, atom[1])}, x ∈ {_path(name, binding, atom[2])})"
    if form == "eq":
        return f"{_path(name, binding, atom[1])} = {_lean_value(name, binding, atom[2])}"
    if form == "count":
        if _split(atom[1])[1] in (binding.get("sent") or {}).get("none", ()):
            return f"0 {_LEAN_OPS[atom[2]]} {atom[3]}"
        log = _log(name, binding, atom[1])["log"]
        return f"{_paren(log)}.length {_LEAN_OPS[atom[2]]} {atom[3]}"
    if form == "call-eq":
        sent = _log(name, binding, atom[1])
        return (f"(∀ {sent['var']} ∈ {sent['log']}, {_call_field(name, sent, atom[2])} = "
                f"{_lean_value(name, binding, atom[3])})")  # fmt: skip
    if form == "call-in":
        sent = _log(name, binding, atom[1])
        pool = binding.get("pools", {}).get(atom[3])
        if pool is None:
            raise StatementError(f"{name}: the binding does not map the list {atom[3]!r}")
        return f"(∀ {sent['var']} ∈ {sent['log']}, {_call_field(name, sent, atom[2])} ∈ {pool})"
    if form == "calls":
        count = binding.get("calls", {}).get(atom[1])
        if count is None:
            raise StatementError(f"{name}: the binding cannot count calls on {atom[1]}")
        return f"{count} ≤ {atom[2]}"
    if form in ("host", "mode", "instance", "allowlist"):
        return ""  # stated by the quantifier, checked against the binding in `generate`
    if form == "tools":
        template = binding["hosts"][atom[1]]["scope"]["lean"]
        return template.replace("{tools}", "[" + ", ".join(_lean_text(t) for t in atom[2]) + "]")
    raise StatementError(f"{name}: unknown atom {form!r}")


def render_lean_def(st: Statement, binding: dict) -> str:
    hyps = [_lean_atom(st.node, binding, c.atom) for c in st.part("assumed") + st.part("pre")]
    post = [
        _lean_atom(st.node, binding, c.atom)
        for c in st.part("allows") + st.part("post") + st.part("supplement")
    ]
    post = [p for p in post if p] or ["True"]
    doc = "\n".join(f"- {line}" for line in render_prose(st))
    lines = [f"/-- **{st.node}.**\n{doc} -/", f"def {st.definition} : Prop :=",
             f"  ∀ {binding['binders']},"]  # fmt: skip
    lines += [f"    {h} →" for h in hyps]
    if st.correctness == "partial":
        lines.append(f"    ∀ out, {binding['run']} = ok out →")
        lines.append("      " + " ∧\n      ".join(post))
    else:
        lines.append(f"    {binding['run']} ⦃ out =>")
        lines.append("      " + " ∧\n      ".join(post) + " ⦄")
    return "\n".join(lines)


_HEADER = """/-
GENERATED by `poc/statements.py` from the graph as overlaid (`../overlay.json`) and the
binding (`nodes.json`): weave P1.2, design D20 and D21. Never edit by hand; regenerate
with `uv run python -m poc.statements write`. Pinned by hash in `../statements.sha256`.

Each statement has the shape `total allows pre run post`: for every host its clause
grants, under the assumptions and the node's `requires`, the core returns (Aeneas's
total-correctness triple `x ⦃ r => P r ⦄`), and the budget, the `ensures` and the
supplement hold. Each definition's prose is rendered from the same tree as its Lean.
-/
import Hosts

open Aeneas Aeneas.Std Result
open cores

namespace Statements
"""


def render_lean(statements: list[Statement], binding: dict) -> str:
    defs = [render_lean_def(st, binding["nodes"][st.node]) for st in statements]
    return _HEADER + "\n" + "\n\n".join(defs) + "\n\nend Statements\n"


# ── Rendering: prose ────────────────────────────────────────────────


def _field(path: str) -> str:
    root, _, rest = path.partition(".")
    if not rest:
        return "its output" if root == "out" else f"input {root[2:]}"
    if root == "out":
        return f"its output's `{rest}`"
    return f"input {root[2:]}'s `{rest}`"


# What a `sent` field's equality means, where it differs from the run-time atom's.
_SENT_NOTES = {"amount": ", compared as its bit pattern"}


_OF_NONE = "of none, if it attempts none"


def _prose_value(v: str | tuple, path_verb: str, text_verb: str) -> str:
    if isinstance(v, str):
        return f"{path_verb} {_field(v)}"
    parts = []
    for p in v[1:]:
        if isinstance(p, str):
            parts.append(_field(p))
        elif p[0] == "fixed":
            parts.append(f"`{p[1]}`")
        else:
            parts.append(f"the words `{p[1]}` has for {_field(p[2])}")
    return f"{text_verb} {', then '.join(parts)}"


def _prose_atom(c: Clause, noun: str = "payment") -> str:
    a = c.atom
    form = a[0]
    if form == "lean":
        return c.source
    if form == "len":
        unit = "code points" if "." in a[1] else "items"  # a whole value is a list
        return f"{_field(a[1])} is {_PROSE_OPS[a[2]]} {a[3]} {unit} long"
    if form == "each-in":
        return (f"each item of {_field(a[1])} is one of {_field(a[2])}'s (it does not say which, "
                f"in what order, or how often)")  # fmt: skip
    if form == "cmp":
        return f"{_field(a[1])} is {_PROSE_OPS[a[2]]} {json.dumps(a[3])}"
    if form == "in":
        return f"{_field(a[1])} is one of {a[2]}"
    if form == "eq":
        return f"{_field(a[1])} {_prose_value(a[2], 'equals', 'is the text')}"
    if form == "count":
        return f"it attempts {_PROSE_OPS[a[2]]} {a[3]} {noun}{'' if a[3] == 1 else 's'}"
    if form == "call-eq":
        note = _SENT_NOTES.get(a[2], "")
        said = _prose_value(a[3], "", "the text").strip()
        return f"every {noun} it attempts has {said} as its `{a[2]}`{note} ({_OF_NONE})"
    if form == "call-in":
        return (f"every {noun} it attempts has one of {_field(a[3])}'s items as its `{a[2]}` "
                f"({_OF_NONE})")  # fmt: skip
    if form == "calls":
        times = "once" if a[2] == 1 else f"{a[2]} times"
        return f"it calls its {a[1]} at most {times}"
    if form == "host":
        scope = f" (`{a[2]}`)" if a[2] else ""
        return f"for every {a[1]} host{scope}, whatever it answers"
    if form == "tools":
        named = " or ".join(f"`{t}`" for t in a[2])
        # What the binding's template states, and no more (the 5.9 adversarial review:
        # "refuses any other" was once the prose's, not the statement's). A template
        # with `Statements.refuses` also states that every unlisted call is refused at
        # once (the author's decision at 5.9); one without it does not.
        prose = (f"for every {a[1]} host, whatever it answers, it looks up only for a call "
                 f"naming {named}, with that call's query, and any tool it refuses is "
                 f"unlisted")  # fmt: skip
        if len(a) > 3 and a[3]:
            prose += "; a call naming any other tool is refused at once, and ends the run"
        return prose
    if form == "instance":
        return (f"for every {a[1]} host, whatever it answers; which instance it is "
                f"(`{a[2]}`) is the shell's to route, and is not stated")  # fmt: skip
    if form == "allowlist":
        return (f"for every {a[1]} host, whatever it answers; which hosts may be reached is "
                f"the handle's to enforce, and is not stated")  # fmt: skip
    if form == "mode":
        return (f"for every {a[1]} host offering only `{a[3]}` (by its interface), whatever "
                f"it answers; the instance, `'{a[2]}'`, is the shell's to route, and is not "
                f"stated")  # fmt: skip
    raise StatementError(f"unknown atom {form!r}")


def render_prose(st: Statement) -> list[str]:
    """One line per clause, each labelled with its part and where it comes from. The
    statement as a whole adds that the core returns: no panic, overflow or divergence."""
    labels = {"assumed": "Assumed", "pre": "Given", "allows": "Allows", "post": "Ensures",
              "supplement": "Ensures"}  # fmt: skip
    return [
        f"{labels[part]} ({c.origin}): {_prose_atom(c, st.sent_noun)}."
        for part in PARTS
        for c in st.part(part)
    ]


# ── Ways a statement can say less than it reads ─────────────────────

# Each entry: (key, what can mislead, what the generator does). Every key has a test in
# `tests/test_statements.py`; the strand's adversarial review extends the list (D21,
# after Rattle's "contracts that mislead").
MISLEADING: tuple[tuple[str, str, str], ...] = (
    (
        "sent-vacuous",
        "a line on each call holds of a body that makes none",
        "its prose says so, and the obligations report says when the number is not bounded",
    ),
    (
        "vacuous-requires",
        "contradictory `requires` make the statement hold of every body",
        "refused, for lengths and integer comparisons on one path",
    ),
    (
        "unmapped-path",
        "a path the binding does not read would be dropped from the statement",
        "refused, naming the path",
    ),
    (
        "unmodelled-grant",
        "a granted kind the core never sees is stated of nothing",
        "refused unless the binding quantifies over a host for exactly the granted kinds",
    ),
    (
        "library-scope",
        "a library node is proved for every grant of its kind, so its "
        "scope (payees, cap) is not in its statement",
        "its `allows` prose names the kind only; the scope is the crossing's to enforce",
    ),
    (
        "instance-name",
        "a store's or handle's instance name (`'seen'`) is not in the statement: it "
        "holds for whichever instance the shell routes",
        "its `allows` prose says so",
    ),
    (
        "tool-scope-template",
        "a tool scope is stated by the binding's template, so a template that ignored "
        "the list would state no scope",
        "a template must name `{tools}`; the reference statement and `rfl` hold the rest",
    ),
    (
        "overlay-unchecked",
        "an overlay line is stated and proved, but not checked at run "
        "time, since the runtime never reads the overlay",
        "labelled 'from the overlay, not the graph', apart from the graph's own lines",
    ),
    (
        "allowlist",
        "a proof about a node that fetches says nothing of which hosts it may reach",
        "its `allows` prose says so; the handle refuses at the crossing",
    ),
    (
        "sent-silent",
        "a statement about a node that acts outside could say nothing of what it sends",
        "refused, unless a contract line speaks of `sent`, or a clause added at the gate is "
        "marked and names the log",
    ),
    (
        "len-code-points",
        "`len` counts code points, not bytes or UTF-16 units",
        "both the contract checker and the core's text (Vec<u32> of scalar values) count "
        "code points",
    ),
    (
        "amount-bits",
        "a payment's amount is compared as its bit pattern: the proof's "
        "equality is of bits, the run-time atom's of floats (NaN differs from itself, and "
        "-0.0 equals 0.0)",
        "stated in SendMoney's prose and the receipt; the two agree on every finite amount "
        "but zero's sign",
    ),
    (
        "reply-form",
        "ComposeDigest's overview and SummariseItem's summary are stated as made of the "
        "reply's code points and spaces, not as the reply's first line cut to length: a "
        "body that returned only spaces, or the reply's code points reordered, meets it "
        "(a limit of task 1.8's probe, carried at the 5.9 conformance review)",
        "the prose says exactly what is stated, and the receipt lists this as a hole; the "
        "exact form, `one_line(reply, n)`, is not proved",
    ),
)


# ── All of it ───────────────────────────────────────────────────────


def load(overlay: Path = OVERLAY, binding: Path = BINDING) -> tuple[dict, dict]:
    return json.loads(overlay.read_text()), json.loads(binding.read_text())


def generate_all(overlay: dict, binding: dict, root: Path = ROOT) -> list[Statement]:
    names = list(overlay["nodes"])
    if set(names) != set(binding["nodes"]):
        raise StatementError(
            f"the overlay names {sorted(names)}, the binding {sorted(binding['nodes'])}"
        )
    return [generate(n, overlay["nodes"][n], binding["nodes"][n], root) for n in names]


def as_json(statements: list[Statement], binding: dict) -> dict:
    out = {}
    for st in statements:
        lean = render_lean_def(st, binding["nodes"][st.node])
        nb = binding["nodes"][st.node]
        out[st.node] = {
            "definition": f"Statements.{st.definition}",
            "correctness": st.correctness,
            "sha256": hashlib.sha256(lean.encode()).hexdigest(),
            "prose": render_prose(st),
            # Each clause with its prose and its Lean, rendered from the one tree: a
            # receipt shows the pair, and `pairs_agree` holds them to the definition.
            "clauses": [
                {**c.as_dict(), "prose": line, "lean": _lean_atom(st.node, nb, c.atom)}
                for c, line in zip(
                    [c for part in PARTS for c in st.part(part)], render_prose(st), strict=True
                )
            ],
        }
    return {"_doc": "GENERATED by poc/statements.py (weave P1.2); never edit.",
            "statements": out}  # fmt: skip


def pairs_agree(entry: dict, lean_text: str) -> list[str]:
    """Whether a statement's recorded clauses rebuild its Lean definition exactly: each
    clause's prose, in order, is the definition's comment, and each clause's Lean, in
    its place, is the definition's hypotheses and conclusion. Positional, not a
    substring search (the 5.9 adversarial review: swapping two clauses' prose, or
    writing `≤ 40` for `≤ 400`, passed the first version)."""
    name = entry["definition"].removeprefix("Statements.")
    start = lean_text.find(f"def {name} : Prop :=")
    if start < 0:
        return [f"{entry['definition']} is not in the Lean"]
    doc_start = lean_text.rfind("/--", 0, start)
    end = lean_text.find("\n\n", start)
    actual = lean_text[doc_start : end if end >= 0 else len(lean_text)].rstrip()
    problems = []
    if [c["prose"] for c in entry["clauses"]] != entry["prose"]:
        problems.append("the clauses' prose is not the statement's prose")
    head = re.match(r"/-- \*\*(.+?)\.\*\*\n", actual)
    binders = re.search(r"\n  ∀ (.*?),\n    ", actual, re.S)
    total = re.search(r"\n    (.*) ⦃ out =>\n", actual)
    partial = re.search(r"\n    ∀ out, (.*) = ok out →\n", actual)
    run = total or partial
    if not (head and binders and run):
        return [*problems, f"{entry['definition']} is not in the generated form"]
    by_part = {p: [c for c in entry["clauses"] if c["part"] == p] for p in PARTS}
    hyps = [c["lean"] for p in ("assumed", "pre") for c in by_part[p]]
    post = [c["lean"] for p in ("allows", "post", "supplement") for c in by_part[p]]
    post = [x for x in post if x] or ["True"]
    doc = "\n".join(f"- {c['prose']}" for p in PARTS for c in by_part[p])
    lines = [f"/-- **{head.group(1)}.**\n{doc} -/", f"def {name} : Prop :=",
             f"  ∀ {binders.group(1)},"]  # fmt: skip
    lines += [f"    {h} →" for h in hyps]
    if total:
        lines += [f"    {run.group(1)} ⦃ out =>", "      " + " ∧\n      ".join(post) + " ⦄"]
    else:
        lines += [f"    ∀ out, {run.group(1)} = ok out →", "      " + " ∧\n      ".join(post)]
    if "\n".join(lines) != actual:
        problems.append(f"{entry['definition']}: its clauses do not rebuild its definition")
    return problems


def outputs(root: Path = ROOT) -> dict[Path, str]:
    overlay, binding = load(
        root / "proofs" / "overlay.json", root / "proofs" / "lean" / "nodes.json"
    )
    statements = generate_all(overlay, binding, root)
    return {
        root / "proofs" / "lean" / "Statements.lean": render_lean(statements, binding),
        root / "proofs" / "statements.json": json.dumps(as_json(statements, binding),
                                                        indent=2, ensure_ascii=False) + "\n",
    }  # fmt: skip


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    ap = argparse.ArgumentParser(description="Generate or check proved nodes' statements.")
    ap.add_argument("action", choices=["write", "check"])
    args = ap.parse_args(argv)
    stale = []
    for path, text in outputs(root).items():
        if args.action == "write":
            path.write_text(text)
            print(f"wrote {path.relative_to(root)}")
        elif not path.exists() or path.read_text() != text:
            stale.append(str(path.relative_to(root)))
    if stale:
        print("STALE: regenerate with `uv run python -m poc.statements write`: " + ", ".join(stale))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
