"""Independent count of who decides what reaches each destination (rules.md, read literally).

Written by a subagent that had not seen `scripts/deciding.py` (say-which-code-to-read, task 4.1).
Kept as it wrote it, but for the paths, the formatting, and that `main` is given the systems."""

from pathlib import Path

import contract_language as cl
import outward_calls as oc
from type_parser import (
    TApp,
    TName,
    TString,
    TSum,
    TList,
    parse_type,
    unparse,
    sum_roles,
    sum_variant_type,
)

HERE = Path(__file__).parent
ANSWERS = {("ResponseChannel", "send"), ("HTTPClient", "fetch"), ("HTTPClient", "get")}


def target(grant):
    t = parse_type(grant)
    if not isinstance(t, TApp):
        return (t.name, "")
    if t.head == "HTTPClient":
        return (t.head, "")
    a = t.args[0]
    return (
        t.head,
        a.value if isinstance(a, TString) else a.name if isinstance(a, TName) else unparse(a),
    )


def readable(grant):
    t = parse_type(grant)
    if isinstance(t, TApp) and t.head in ("StateHandle", "DBHandle"):
        return any(isinstance(a, TName) and a.name in ("read", "read-write") for a in t.args)
    return False


class Node:
    def __init__(self, g, d, graphs):
        self.g, self.d, self.name = g, d, d["name"]
        self.id = f"{g['name']}/{self.name}"
        caps = set(g["capabilities"])
        self.caps = [i for i in d["inputs"] if i in caps]
        self.data = [i for i in d["inputs"] if i not in caps]
        self.child = graphs.get(self.name)
        self.each = d.get("each", False)
        self.out = parse_type(d["output"])
        self.roles = sum_roles(self.out) or [None]
        self.lines = [cl.parse(s) for s in d.get("ensures", [])]
        self.edges = {}
        for e in g["data_edges"]:
            if e["to"] == self.name:
                src, _, role = e["from"].partition(".")
                self.edges.setdefault(e.get("to_input", 0), []).append((src, role or None))


class System:
    def __init__(self, s, opts=()):
        self.opts, self.graphs, self.rec = set(opts), s["graphs"], s["records"]["records"]
        self.nodes = {
            (g["name"], n["name"]): Node(g, n, self.graphs)
            for g in self.graphs.values()
            for n in g["nodes"]
        }
        self.parents = {}
        for n in self.nodes.values():
            if n.child:
                self.parents.setdefault(n.name, []).append(n)
                # capabilities by position: the child's name for a grant must be the parent's
                for a, b in zip(n.caps, n.child["capabilities"], strict=True):
                    assert target(a) == target(b), (n.id, a, b)

    # ---- demands ----
    def run(self, dest):
        self.listed, self.why, self.seen, self.todo = set(), {}, set(), [("dest", dest)]
        self.trusted = set()
        while self.todo:
            q = self.todo.pop()
            if q in self.seen:
                continue
            self.seen.add(q)
            getattr(self, "q_" + q[0])(*q[1:])
        return sorted(self.listed)

    def ask(self, *q):
        self.todo.append(q)

    def decide(self, n, why):
        self.why.setdefault(n.id, set()).add(why)
        if n.id in self.listed:
            return
        self.listed.add(n.id)
        self.ask("runs", n)
        for i in range(len(n.data)):
            self.ask("input", n, i, ())
        for c in n.caps:
            if readable(c) and not ("rw-not-read" in self.opts and "read-write" in c):
                self.ask("dest", target(c))

    def q_dest(self, dest):
        """Everything that may be sent to a destination, or written to a store."""
        found = False
        for n in self.nodes.values():
            if n.child:
                continue
            if any(target(c) == dest and oc.granted(c)[1] for c in n.caps):
                found = True
                self.ask("call", n, dest)
        if not found:
            self.trusted.add(dest)

    def q_call(self, n, dest):
        self.ask("runs", n)
        if "writers-listed" in self.opts and dest[0] in ("StateHandle", "DBHandle"):
            return self.decide(n, "writes")
        ops = [
            (c, k, op, args) for c in n.caps for k, o in [oc.granted(c)] for op, args in o.items()
        ]
        count = {}  # (kind, op) -> exact number
        total = None
        for l in n.lines:
            if (
                l.guard
                or l.each
                or not isinstance(l.atom, cl.Length)
                or not isinstance(l.atom.of, cl.Calls)
                or l.atom.op != "=="
            ):
                continue
            of = l.atom.of
            if of.operation is None:
                total = l.atom.n
            else:
                for _, k, op, _ in ops:
                    if op == of.operation and of.kind in (None, k):
                        count[k, op] = l.atom.n
        if total == 0:
            return
        open_ = [o for o in ops if (o[1], o[2]) not in count]
        if len(open_) == 1 and total is not None:
            rest = total - sum(count.values())
            if rest == 1 or rest == 0:
                count[open_[0][1], open_[0][2]] = rest
                open_ = []
        if open_:
            return self.decide(
                n, f"call to {dest}: whether, how often or which of {sorted({o[2] for o in ops})}"
            )
        follow = []
        for c, k, op, args in ops:
            if target(c) != dest or count[k, op] == 0:
                continue
            if "answer-row" in self.opts and (k, op) in ANSWERS and self.anything_open(n):
                return self.decide(n, "the answering-operation row")
            for a in args:
                terms = self.arg_terms(n, k, op, a)
                if terms is None:
                    return self.decide(n, f"argument {op}.{a}")
                follow += terms
        for i, p in follow:
            self.ask("input", n, i, p)

    def anything_open(self, n):
        if len(n.roles) > 1:
            return True
        return self.fix(n, n.roles[0], (), frozenset()) is None

    def arg_terms(self, n, k, op, a):
        best = None
        for l in n.lines:
            e = l.each
            if (
                l.guard
                or not isinstance(e, cl.Calls)
                or e.operation != op
                or e.kind not in (None, k)
                or e.argument
            ):
                continue
            at, me = l.atom, cl.Path("it", (a,))
            if isinstance(at, cl.Compare) and at.path == me and at.op == "==":
                return []
            if isinstance(at, cl.Member) and at.path == me and len(at.values) == 1:
                return []
            if isinstance(at, cl.Equal):
                other = at.right if at.left == me else at.left if at.right == me else None
                if other is None:
                    continue
                ps = self.paths(other)
                if all(p.input is not None for p in ps) and best is None:
                    best = [(p.input, p.rest) for p in ps]
        return best

    @staticmethod
    def paths(term):
        if isinstance(term, cl.Path):
            return [term]
        return [
            p.path if isinstance(p, cl.Lookup) else p for p in term.parts if not isinstance(p, str)
        ]

    # ---- a field of an output ----
    def q_input(self, n, i, path):
        if i in n.edges:
            for src, role in n.edges[i]:
                self.ask("value", self.nodes[n.g["name"], src], role, path)
            return
        # fed by the graph's own data parameter of that type
        for par in self.parents.get(n.g["name"], []):
            params = [p for p in n.g["parameters"] if p not in n.g["capabilities"]]
            self.ask("input", par, params.index(n.data[i]), () if par.each else path)

    def ends(self, g):
        used = {e["from"] for e in g["data_edges"]}
        for d in g["nodes"]:
            n = self.nodes[g["name"], d["name"]]
            for r in n.roles:
                if n.name not in used and f"{n.name}.{r}" not in used:
                    yield n, r

    def q_value(self, n, role, path):
        self.ask("runs", n)
        if n.child:
            if n.each:
                self.ask("input", n, 0, ())
                path = ()
            for e, r in self.ends(n.child):
                self.ask("value", e, r, path)
                self.ask("arrives", e, r)
            return
        for r in [role] if role else n.roles:
            got = self.fix(n, r, path, frozenset())
            if got is None:
                self.decide(n, f"field {r or ''}:{'.'.join(path) or 'out'}")
            else:
                for i, p in got:
                    self.ask("input", n, i, p)

    def fields(self, n, role, path):
        t = sum_variant_type(n.out, role) if role else n.out
        for f in (*path, None):
            if isinstance(t, TApp) and t.head == "Untrusted":
                kids = {"value": t.args[0]}
            elif isinstance(t, TName) and t.name in self.rec:
                kids = {k: parse_type(v) for k, v in self.rec[t.name].items()}
            else:
                kids = {}
            if f is None:
                return list(kids)
            t = kids.get(f)
            if t is None:
                return []

    def fix(self, n, role, path, busy):
        """The input terms that fix this field, or None if the node decides it."""
        if path in busy:
            return None
        busy = busy | {path}
        options = []
        for l in n.lines:
            if l.each or (l.guard and l.guard != role):
                continue
            a = l.atom
            if isinstance(a, cl.Compare) and a.op == "==" and a.path == cl.Path("out", path):
                return []
            if isinstance(a, cl.Member) and len(a.values) == 1 and a.path == cl.Path("out", path):
                return []
            if (
                isinstance(a, cl.Length)
                and a.of == cl.Path("out", path)
                and a.op == "=="
                and a.n == 0
            ):
                return []
            if isinstance(a, cl.Equal):
                for me, other in ((a.left, a.right), (a.right, a.left)):
                    if (
                        not isinstance(me, cl.Path)
                        or me.root != "out"
                        or path[: len(me.rest)] != me.rest
                    ):
                        continue
                    tail = path[len(me.rest) :]
                    got = []
                    for p in self.paths(other):
                        rest = p.rest + (tail if isinstance(other, cl.Path) else ())
                        if p.input is not None:
                            got.append((p.input, rest))
                        else:
                            sub = self.fix(n, role, rest, busy)
                            if sub is None:
                                got = None
                                break
                            got += sub
                    if got is not None:
                        options.append(got)
        if options:
            return min(options, key=len)
        kids = self.fields(n, role, path)
        if not kids:
            return None
        got = []
        for k in kids:
            sub = self.fix(n, role, (*path, k), busy)
            if sub is None:
                return None
            got += sub
        return got

    # ---- whether a node runs, and which branch is taken ----
    def q_arrives(self, n, role):
        self.ask("runs", n)
        if role is not None and len(n.roles) > 1:
            self.ask("branch", n)

    def q_runs(self, n):
        for edges in n.edges.values():
            for src, role in edges:
                self.ask("arrives", self.nodes[n.g["name"], src], role)
        if any(i not in n.edges for i in range(len(n.data))) or not n.data:
            for par in self.parents.get(n.g["name"], []):
                self.ask("runs", par)
                if par.each:
                    self.ask("input", par, 0, ())

    def q_branch(self, n):
        held = []  # per variant: {field: set of values}, and what each field is equal to
        for r in n.roles:
            sets = {}
            for l in n.lines:
                if l.each or (l.guard and l.guard != r):
                    continue
                a = l.atom
                if isinstance(a, cl.Compare) and a.op == "==" and a.path.root == "out":
                    vals = {a.value}
                elif isinstance(a, cl.Member) and a.path.root == "out":
                    vals = set(a.values)
                else:
                    continue
                sets[a.path.rest] = sets.get(a.path.rest, vals) & vals
            held.append(sets)
        for p in held[0]:
            if not all(p in s for s in held):
                continue
            if any(held[i][p] & held[j][p] for i in range(len(held)) for j in range(i)):
                continue
            froms = [self.from_input(n, r, p) for r in n.roles]
            common = set.intersection(*froms)
            if common:
                i, q = sorted(common)[0]
                self.ask("runs", n)
                self.ask("input", n, i, q)
                return
        self.decide(n, "which branch")

    def from_input(self, n, role, path):
        found = set()
        for l in n.lines:
            a = l.atom
            if (
                l.each
                or (l.guard and l.guard != role)
                or not isinstance(a, cl.Equal)
                or not isinstance(a.right, cl.Path)
            ):
                continue
            for me, o in ((a.left, a.right), (a.right, a.left)):
                if me.root == "out" and o.input is not None and path[: len(me.rest)] == me.rest:
                    found.add((o.input, o.rest + path[len(me.rest) :]))
        return found


def destinations(sy):
    return sorted(
        {target(c) for n in sy.nodes.values() if not n.child for c in n.caps if oc.granted(c)[1]}
    )


def main(systems, opts=()):
    out, why = {}, {}
    for s in systems:
        sy = System(s, opts)
        for d in destinations(sy):
            key = f"{s['name'].removeprefix('base:')}|{d[0]} {d[1]}"
            out[key] = sy.run(d)
            why[key] = (
                {k: sorted(v) for k, v in sorted(sy.why.items())},
                sorted(sy.trusted),
                sum(1 for n in sy.nodes.values() if not n.child),
            )
    return out, why
