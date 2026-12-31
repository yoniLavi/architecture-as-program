"""Which nodes decide what reaches a destination outside: the code that has to be read.
Stdlib-only.

    found = Checker(graphs, shapes).ask(("EventEmitter", "support-queue"))
    found.nodes      # (graph, node) → what each decides
    found.trusted    # what is taken as given: what comes in, a store's first contents, a service
    found.defaults   # each default that can reach it

The question asked is: whose code can change what reaches this destination, without the run
stopping? It is worked out backwards from every call that can reach it (say-which-code-to-read,
D4; the change's `rules.md`). An equality in a contract hands the question on to the input that it
names. An equality with an answer hands it on to the question that was asked, and to whoever wrote
to the service before. **Whatever nothing fixes, the node decides**, and then all that it is given
is asked about too: every input, or the fields that its graph names in `given`, since the runtime
gives its code no others (shorten-lists-by-two-statements). So a rule that is
missing makes a list longer; a rule that is wrong would hide a node.

What a list does not say: that other code cannot stop the run, make a default be taken, or let a run
go on where an error was meant to stop it; that a listed node is right; or that what a model answers
is sensible."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

import contract_language as cl
import outward_calls as oc
import remaining_type as rt
from contract_composition import data_inputs, roles
from graph_obligations import Shapes, field_type
from type_parser import TApp, TName, TString, Type, parse_type, sum_variant_type

Place = tuple[str, str]  # a graph and one of its nodes

# The kinds that keep what is sent to them where a call by the same name reads it back. All others
# act on a service (a bank, a mailbox, a calendar), whose records are read by `DBHandle` under names
# of their own, and which may refuse a call for what an earlier one did.
PLAIN = {"ResponseChannel", "EventEmitter", "Notifier", "HTTPClient", "DBHandle", "StateHandle"}
SERVICES = set(oc.OUTWARD) - PLAIN
Destination = tuple[str, str]  # a kind of capability, and what it points at
Fields = tuple[str, ...]


@dataclass
class Found:
    nodes: dict[Place, set[str]] = field(default_factory=dict)
    trusted: set[str] = field(default_factory=set)
    defaults: set[Place] = field(default_factory=set)
    models: set[Place] = field(default_factory=set)
    # The nodes that need not be read for a value because it is what a call answered, by the kind.
    answers: dict[Place, set[str]] = field(default_factory=dict)


def target(grant: str) -> Destination:
    """What a grant points at, without how much it allows."""
    t = parse_type(grant)
    if not isinstance(t, TApp):
        return str(getattr(t, "name", grant)), ""
    first = t.args[0] if t.args else None
    if isinstance(first, TString):
        return t.head, first.value
    return t.head, first.name if isinstance(first, TName) else ""


class Checker:
    def __init__(self, graphs: Mapping[str, dict], shapes: Shapes) -> None:
        self.graphs, self.shapes = graphs, shapes
        self.node = {(g, n["name"]): n for g, d in graphs.items() for n in d["nodes"]}
        self.above = {
            g: [p for p in self.node if p[1] == g] for g in graphs
        }  # the nodes that run each graph
        self.into: dict[tuple[str, str, int], list[tuple[str, str | None]]] = {}
        for g, d in graphs.items():
            for e in d["data_edges"]:
                src, _, port = e["from"].partition(".")
                at = (g, e["to"], int(e.get("to_input", 0)))
                self.into.setdefault(at, []).append((src, port or None))
        self.same = self._routed()

    # ── Destinations ──

    def grants(self, at: Place) -> list[str]:
        caps = self.graphs[at[0]]["capabilities"]
        return [i for i in self.node[at]["inputs"] if i in caps]

    def _routed(self) -> dict[tuple[str, Destination], Destination]:
        """What a graph's own name for a capability is called at the top: a parent hands a child
        its handles by position, and the child may know one by another name."""
        named: dict[tuple[str, Destination], set[Destination]] = {}
        for g, d in self.graphs.items():
            for c in d["capabilities"]:
                named[g, target(c)] = set() if self.above[g] else {target(c)}
        grew = True
        while grew:
            grew = False
            for g, places in self.above.items():
                d = self.graphs[g]
                mine = [p for p in d["parameters"] if p in d["capabilities"]]
                for p in places:
                    for a, b in zip(self.grants(p), mine, strict=False):
                        new = named[p[0], target(a)] - named[g, target(b)]
                        if new and target(a)[0] == target(b)[0]:
                            named[g, target(b)] |= new
                            grew = True
        # One name for all that may be one instance: the first, by order.
        whole: dict[Destination, Destination] = {}
        for names in named.values():
            for n in names:
                whole[n] = min({whole.get(n, n), *names})
        return {k: whole[min(v)] if v else k[1] for k, v in named.items()}

    def holders(self, to: Destination) -> list[tuple[Place, str]]:
        """Each node with code that can act on a destination, and by which grant."""
        return [
            (at, c)
            for at in self.node
            if at[1] not in self.graphs
            for c in self.grants(at)
            if oc.of([c]) and self.same[at[0], target(c)] == to
        ]

    def system(self, graphs: Iterable[str]) -> set[str]:
        """These graphs, with every graph that runs one of them or is run by one."""
        whole, grew = set(graphs), True
        while grew:
            near = {p[0] for g in whole for p in self.above[g]}
            near |= {g for g, places in self.above.items() if any(p[0] in whole for p in places)}
            grew = not near <= whole
            whole |= near
        return whole

    def destinations(self) -> list[Destination]:
        out = {
            self.same[at[0], target(c)]
            for at in self.node
            if at[1] not in self.graphs
            for c in self.grants(at)
            if oc.of([c])
        }
        return sorted(out)

    def ask(self, to: Destination) -> Found:
        return _Asking(self).run(to)


class _Asking:
    def __init__(self, c: Checker) -> None:
        self.c, self.found = c, Found()
        self.seen: set[tuple] = set()
        self.todo: list[tuple] = []

    def run(self, to: Destination) -> Found:
        for at, grant in self.c.holders(to):
            self.put("calls", at, grant)
        if to[0] in SERVICES:
            self.put("services")
        while self.todo:
            kind, *rest = self.todo.pop()
            getattr(self, f"_{kind}")(*rest)
        return self.found

    def put(self, *question: object) -> None:
        if question not in self.seen:
            self.seen.add(question)
            self.todo.append(question)

    def left(self, at: Place) -> rt.Remaining:
        return rt.of(self.c.graphs[at[0]], self.c.node[at], self.c.shapes)

    def loose(self, at: Place, role: str | None) -> list[Fields]:
        """The fields of a type that no run can hold a value to. A line may equate such a field, and
        5.0 is equal to 5, so that the code still decides which of the two goes on."""
        t = parse_type(roles(self.c.node[at]["output"])[role])
        fields = rt.leaves(t, self.c.shapes)
        return [f for f, of in fields.items() if not rt.described(of, self.c.shapes)]

    def inner(self, at: Place) -> bool:
        return at[1] in self.c.graphs

    def ends(self, g: str) -> list[Place]:
        """The nodes that nothing follows: what a graph returns is what one of them did."""
        onward = {e["from"].partition(".")[0] for e in self.c.graphs[g]["data_edges"]}
        return [(g, n["name"]) for n in self.c.graphs[g]["nodes"] if n["name"] not in onward]

    # ── A node on the list ──

    def decides(self, at: Place, what: str) -> None:
        new = at not in self.found.nodes
        self.found.nodes.setdefault(at, set()).add(what)
        if not new:
            return
        node = self.c.node[at]
        named = rt.given(node)
        if named is None:
            named = [cl.Path(f"in{k}") for k in range(len(data_inputs(self.c.graphs[at[0]], node)))]
        for p in named:
            self.put("input", at, p.input, p.rest)
        for grant in self.c.grants(at):
            head, name = target(grant)
            if head == "LLMClient":
                self.found.models.add(at)
            elif head in ("StateHandle", "DBHandle"):
                self.put("store", self.c.same[at[0], (head, name)])
                if head == "DBHandle":
                    self.put("services")
            elif head in SERVICES:
                self.put("services")
            elif head == "Clock":
                self.found.trusted.add("the clock")
            elif head == "HTTPClient":
                self.found.trusted.add(f"what {grant} answers")
                self.put("pages")

    def _pages(self) -> None:
        """What a site shows may be what a node here posted to it. Which site is not worked out."""
        for at in self.c.node:
            for grant in [] if self.inner(at) else self.c.grants(at):
                if target(grant)[0] == "WebpagePost":
                    self.put("calls", at, grant)

    def _store(self, to: Destination) -> None:
        self.found.trusted.add(f"what {to[0]} {to[1]!r} held at first")
        for at, grant in self.c.holders(to):
            self.put("calls", at, grant)

    def _services(self) -> None:
        """What a service answers may rest on any call to one. Which call changes which record is
        not worked out, so every node that can make one is asked about."""
        for at in self.c.node:
            grants = [] if self.inner(at) else self.c.grants(at)
            acts = [g for g in grants if target(g)[0] in SERVICES and oc.of([g])]
            for grant in acts:
                self.found.trusted.add("what the services behind the handles held at first")
                self.put("calls", at, grant)
            lines = [cl.parse(x) for x in self.c.node[at].get("ensures") or []]
            lines = [x for x in lines if x.guard is None]
            ops = oc.of(grants)
            made = [
                g for g in acts if any(rt._times(lines, ops, k, o) != 0 for k, o, _ in oc.of([g]))
            ]
            if len(made) > 1 and not self.runtime_calls(at):
                self.decides(at, "the order of its calls")

    # ── A call ──

    def _calls(self, at: Place, grant: str) -> None:
        """What a node sends by one grant: whether, how often and with what."""
        node, g = self.c.node[at], self.c.graphs[at[0]]
        self.default(at)
        self.put("runs", at)
        self.put("bound", at, grant)
        whole = self.left(at)
        if g.get("remaining_types") and whole.calls is not None:
            for role, calls in whole.calls.items():
                for call in (c for c in calls if c.grant == grant):
                    for source in call.args.values():
                        self.source(at, role, source)
            sent = [[c for c in v if c.grant == grant] for v in whole.calls.values()]
            if any(v != sent[0] for v in sent):
                self.put("branch", at)
            return
        # Its code calls. A line counts only where it is checked before the call leaves: one that
        # names the output, or holds for one form of it, is not.
        lines = [
            x
            for x in map(cl.parse, node.get("ensures") or [])
            if x.guard is None and all(p.root != "out" for p in x.paths)
        ]
        ops = [(k, o, args) for k, o, args in oc.of(self.c.grants(at))]
        made = 0
        for kind, op, declared in oc.of([grant]):
            times = rt._times(lines, ops, kind, op)
            if times == 0:
                continue
            made += 1
            if times is None:
                self.decides(at, f"whether and how often it calls `{op}`")
            said = rt.arguments(lines, kind, op)
            for arg in declared:
                if arg not in said:
                    self.decides(at, f"the `{arg}` of `{op}`")
                else:
                    self.source(at, None, said[arg])
        if made > 1:
            self.decides(at, "the order of its calls")
        if (
            len([c for c in self.c.grants(at) if oc.of([c]) and target(c)[0] == target(grant)[0]])
            > 1
        ):
            self.decides(at, "which grant it calls by")

    def _bound(self, at: Place, grant: str) -> None:
        """What a handle refuses rests on the values it is bound to: by the node itself, or by any
        node that hands it on to the graph this one is in."""
        spec = (self.c.node[at].get("bind") or {}).get(grant, {})
        for path in (spec[f] for f in ("payee", "amount") if f in spec):
            root, *rest = path.split(".")
            self.put("input", at, int(root[2:]), tuple(rest))
        d = self.c.graphs[at[0]]
        held = [p for p in d["parameters"] if p in d["capabilities"]]
        for parent in self.c.above[at[0]]:
            for given, known in zip(self.c.grants(parent), held, strict=False):
                if known == grant:
                    self.put("bound", parent, given)

    def source(self, at: Place, role: str | None, source: rt.Source) -> None:
        for p in rt._names(source):
            if p.input is not None:
                self.put("input", at, p.input, p.rest)
            else:
                self.put("value", at, role, p.rest)

    # ── A value ──

    def _value(self, at: Place, role: str | None, path: Fields) -> None:
        """What a node returns at `path`, in one of its forms."""
        if self.inner(at):
            for end in self.ends(at[1]):
                self.put("runs", end)
                for r in roles(self.c.node[end]["output"]):
                    self.put("value", end, r, () if self.c.node[at].get("each") else path)
                self.put("branch", end)
            if self.c.node[at].get("each"):
                self.put("input", at, 0, ())  # how many, and in which order
            return
        self.default(at, role)
        whole = self.left(at)
        for r in whole.left if role is None else [role]:
            if not any(_touch(f, path) for f in (*whole.left[r], *whole.fixed[r])):
                self.decides(at, f"`{'.'.join(path)}`, which nothing speaks of")
            for f in self.loose(at, r):
                if _touch(f, path) and f not in whole.left[r]:
                    self.decides(at, f"`{'.'.join(f)}`, whose type has no shape")
            for f in whole.left[r]:
                if not _touch(f, path):
                    continue
                held = f in whole.got.get(r, {}) and f not in self.loose(at, r)
                if not (held and self.answered(at, r, whole.got[r][f])):
                    self.decides(at, "its output" if not f else f"`{'.'.join(f)}`")
            for f, source in whole.fixed[r].items():
                if _touch(f, path):
                    self._through(at, r, source, path[len(f) :])

    def answered(self, at: Place, role: str | None, answer: cl.Path) -> bool:
        """Whether a value is what a call answered whose question the graph states in full, and that
        the node's code cannot have changed by a call of its own made before it. Then what the
        question is made of is asked about, and who may have changed what the service holds: its
        answer is given."""
        found = rt.question(self.c.node[at], self.c.grants(at), role, answer)
        if isinstance(found, str) or self.may_change(at, role, found[0]):
            return False
        call, args = found
        for source in args.values():
            self.source(at, role, source)
        self.found.answers.setdefault(at, set()).add(call.kind)
        if call.kind == "LLMClient":
            self.found.trusted.add("what a model answers")
        elif call.kind in SERVICES:
            self.put("services")
        else:
            self.put("store", self.c.same[at[0], target(call.grant)])
            if call.kind == "DBHandle":
                self.put("services")
            elif call.kind == "HTTPClient":
                self.found.trusted.add(f"what {call.grant} answers")
                self.put("pages")
        return True

    def runtime_calls(self, at: Place) -> bool:
        """Whether the runtime and not the node's code makes its calls outside, once it is done."""
        asks = self.c.graphs[at[0]].get("remaining_types")
        return bool(asks) and self.left(at).calls is not None

    def may_change(self, at: Place, role: str | None, call: oc.Answering) -> bool:
        """Whether the node's code makes another call that the answer may rest on. In which order
        it makes the two, no contract says; a call that the runtime makes comes after the code."""
        if self.runtime_calls(at):
            return False
        lines = [cl.parse(x) for x in self.c.node[at].get("ensures") or []]
        lines = [x for x in lines if x.guard in (None, role)]
        ops = [(k, o, args) for k, o, args in oc.of(self.c.grants(at))]
        same = self.c.same[at[0], target(call.grant)]
        for grant in self.c.grants(at):
            to = self.c.same[at[0], target(grant)]
            # A store may show what a service did (a list of payments is read as one), and a page
            # what was posted.
            near = (
                to == same
                or (to[0], call.kind) == ("WebpagePost", "HTTPClient")
                or (to[0] in SERVICES and (call.kind == "DBHandle" or same[0] in SERVICES))
            )
            for kind, op, _ in oc.of([grant]) if near else ():
                if (kind, op) != (call.kind, call.operation) and rt._times(
                    lines, ops, kind, op
                ) != 0:
                    return True
        return False

    def _through(self, at: Place, role: str | None, source: rt.Source, rest: Fields) -> None:
        if isinstance(source, cl.Path):
            source = cl.Path(source.root, (*source.rest, *rest))
        self.source(at, role, source)

    def _input(self, at: Place, k: int, path: Fields) -> None:
        """What arrives at one input of a node."""
        g = at[0]
        declared = data_inputs(self.c.graphs[g], self.c.node[at])[k]
        edges = self.c.into.get((*at, k), [])
        for src, port in edges:
            out = parse_type(self.c.node[g, src]["output"])
            for p in self.before(path, declared, sum_variant_type(out, port) if port else out):
                self.put("value", (g, src), port, p)
            if len(edges) > 1:  # a merge: which of them it was
                self.put("runs", (g, src))
                if port is not None:
                    self.put("branch", (g, src))
        if edges:
            return
        if not self.c.above[g]:
            self.found.trusted.add(f"what comes in to {g}")
        for parent in self.c.above[g]:
            theirs = data_inputs(self.c.graphs[parent[0]], self.c.node[parent])[k]
            for p in (
                [()]
                if self.c.node[parent].get("each")
                else self.before(path, declared, parse_type(theirs))
            ):
                self.put("input", parent, k, p)

    def before(self, path: Fields, declared: str, given: Type | None) -> list[Fields]:
        """A path into an input, as one into what is handed over. A value that is handed to an input
        marked `Untrusted` need not be marked itself, and then has no `value` to go through; a
        field of that name would be read by a contract all the same."""
        if (
            path[:1] != ("value",)
            or given is None
            or not _marked(parse_type(declared))
            or _marked(given)
        ):
            return [path]
        own = field_type(given, path, self.c.shapes)
        return [path[1:]] if isinstance(own, str) else [path[1:], path]

    # ── Whether a node runs ──

    def _runs(self, at: Place) -> None:
        g = at[0]
        edges = [e for (h, n, _), es in self.c.into.items() if (h, n) == at for e in es]
        for src, port in edges:
            self.put("runs", (g, src))
            if port is not None:
                self.put("branch", (g, src))
        if not edges:
            for parent in self.c.above[g]:
                self.put("runs", parent)
                if self.c.node[parent].get("each"):
                    self.put("input", parent, 0, ())

    def _branch(self, at: Place) -> None:
        """Which of its forms a node's output takes."""
        if self.inner(at):
            for end in self.ends(at[1]):
                self.put("runs", end)
                self.put("branch", end)
            return
        if len(roles(self.c.node[at]["output"])) < 2:
            return
        self.default(at)
        route = self.left(at).route
        if route is None:
            self.decides(at, "which way it goes")
        else:
            self.put("input", at, route.by.input, route.by.rest)

    # ── A default ──

    def default(self, at: Place, role: str | None = None) -> None:
        """A node may be slow, and what its graph states then goes on. It is named, and what it
        takes from the inputs is asked about: the node's code need not be read for it."""
        node = self.c.node[at]
        if "default" not in node or role not in (None, node["default"].get("variant")):
            return
        self.found.defaults.add(at)
        found, _ = rt.default_of(self.c.graphs[at[0]], node, self.c.shapes)
        for r, fixed in found.fixed.items() if found else ():
            for source in fixed.values():
                self.source(at, r, source)


def _marked(t: Type) -> bool:
    return isinstance(t, TApp) and t.head == "Untrusted"


def _touch(a: Fields, b: Fields) -> bool:
    n = min(len(a), len(b))
    return a[:n] == b[:n]


def named(at: Place, graph: str) -> str:
    """A node as a graph's own list calls it: by its name, and by its graph's where that is
    another."""
    return at[1] if at[0] == graph else ".".join(at)


def within(graph: dict, graphs: Mapping[str, dict]) -> dict[str, dict]:
    """A graph and every graph it runs, at any depth."""
    out, todo = {}, [graph["name"]]
    while todo:
        if (name := todo.pop()) not in out:
            out[name] = graphs[name]
            todo += [n["name"] for n in graphs[name]["nodes"] if n["name"] in graphs]
    return out


def errors(graph: dict, graphs: Mapping[str, dict], shapes: Shapes) -> list[str]:
    """Where the lists that a graph states are not those worked out: a node left out, or one
    listed that decides nothing. A graph speaks of itself and of the graphs it runs, and takes
    what comes in as given, and what any other graph writes to a store. What a graph that runs this
    one adds is for that graph to state: so a list is as right when the graph runs alone as when it
    runs inside another. `Checker` over every graph has the whole."""
    if not graph.get("decided_by"):
        return []
    checker, out = Checker(within(graph, graphs), shapes), []
    for grant, stated in graph["decided_by"].items():
        of = f"what reaches {grant}"
        if grant not in graph["capabilities"]:
            out.append(f"`decided_by` speaks of {grant}, which is no capability of this graph")
            continue
        if not oc.of([grant]):
            out.append(f"`decided_by` speaks of {grant}, which sends nothing outside")
            continue
        found = checker.ask(checker.same[graph["name"], target(grant)]).nodes
        decide = {named(at, graph["name"]): what for at, what in found.items()}
        for n, what in sorted(decide.items()):
            if n not in stated:
                out.append(
                    f"{n} is not on the list for {of}, and decides {', '.join(sorted(what))}"
                )
        for n in stated:
            if n not in decide:
                out.append(f"{n} is on the list for {of}, and decides nothing of it")
    return out
