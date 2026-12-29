"""A workflow as graphs of ours, one for each trigger, by the rules of `rules.md`. A contract line
is written only for what a setting says; whatever is in doubt is left to the step."""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass, field

from poc.graph import validate_graph_dicts

from . import kinds
from .workflow import Computed, Fields, Part, Path, Refused, Step, Workflow, named, settings, value

LEAF = "String"
ITEM = "Item"
MEMORY = "memory-of-a-model"  # followed as a store, and no destination: nothing leaves by it

# What is joined to a model and reaches nothing outside by itself. What a store's tool wraps is
# joined to it in turn, and is seen there.
INSIDE = ("lm", "embeddings", "outputParser", "textSplitter", "document", "toolThink",
          "toolCalculator", "toolCode", "toolVectorStore", "reranker", "retriever")  # fmt: skip


@dataclass
class Fieldset:
    """Every field that any step names, as one tree: the one type of all that is handed on."""

    names: dict[Fields, str] = field(default_factory=dict)
    flags: set[Fields] = field(default_factory=set)
    texts: set[Fields] = field(default_factory=set)

    def add(self, f: Fields) -> None:
        for n in range(1, len(f) + 1):
            self.names.setdefault(f[:n], f"k{len(self.names)}")

    def below(self, f: Fields) -> list[Fields]:
        """The plain fields at or below one."""
        inside = [g for g in self.names if g[: len(f)] == f and g != f]
        if not inside:
            return [f] if f in self.names else []
        return [g for g in inside if not any(h != g and h[: len(g)] == g for h in inside)]

    def plain(self, f: Fields) -> bool:
        return self.below(f) == [f]

    def flag(self, f: Fields) -> bool:
        return f in self.flags and f not in self.texts

    def at(self, root: str, f: Fields) -> str:
        return ".".join([root, *(self.names[f[:n]] for n in range(1, len(f) + 1))])

    def records(self) -> dict:
        found: dict[str, dict] = {ITEM: {"rest": LEAF}}
        for f, name in self.names.items():
            of = ITEM if len(f) == 1 else f"R{self.names[f[:-1]]}"
            kind = ("Bool" if self.flag(f) else LEAF) if self.plain(f) else f"R{name}"
            found.setdefault(of, {})[name] = kind
        return {"enums": {}, "records": found}


@dataclass(frozen=True)
class Test:
    """One output's condition, where it asks if one value is a literal: which, and what."""

    path: Path
    equals: str | bool | None  # None: it asks something else of that one value


@dataclass
class Translated:
    graphs: list[dict]
    records: dict
    steps: dict[str, str]  # a node's name, and the step it stands for
    counted: list[str]  # the nodes that count as steps
    unreached: int


class _Translation:
    def __init__(self, w: Workflow, whole: bool, itself: bool = False) -> None:
        self.w, self.whole = w, whole  # `whole`: conditions our language cannot hold are held
        self.fields = Fieldset()
        self.node = {n: f"S{i}" for i, n in enumerate(w.steps)}
        self.texts: dict[str, str] = {}
        for s in w.steps.values():
            if (
                not itself
                and s.short in kinds.OTHER_WORKFLOWS
                and "$workflow.id" in json.dumps(s.params)
            ):
                raise Refused("a loop")  # it runs itself
        self._gather()

    # ── The fields ──

    def _gather(self) -> None:
        same: list[tuple[Fields, Fields]] = []
        for s in self.w.steps.values():
            for _, v in settings(s.params):
                for p in value(v):
                    if isinstance(p, Path) and p.fields:
                        self.fields.add(p.fields)
            for f, parts in self.assigned(s)[0]:
                self.fields.add(f)
                if len(parts) == 1 and isinstance(parts[0], Path):
                    same.append((f, parts[0].fields))
            for t in self.tests(s) or []:
                if t is not None and t.path.fields:
                    (self.fields.flags if isinstance(t.equals, bool) else self.fields.texts).add(
                        t.path.fields
                    )
        for _ in range(6):  # a field that is set from another has the fields that one has
            before = len(self.fields.names)
            for a, b in same:
                for x, y in ((a, b), (b, a)):
                    for g in [g for g in self.fields.names if g[: len(x)] == x]:
                        if len(g) - len(x) < 6:
                            self.fields.add(y + g[len(x) :])
            if len(self.fields.names) == before:
                break

    @staticmethod
    def assigned(s: Step) -> tuple[list[tuple[Fields, list[Part]]], bool]:
        """What a step that sets fields sets, and whether it keeps the others."""
        if s.short != "set":
            return [], False
        p, found = s.params, []
        if p.get("mode") == "raw":
            return [((), [Computed(named(json.dumps(p)))])], True
        rows = (p.get("assignments") or {}).get("assignments") or []
        rows += [
            {"name": r.get("name"), "value": next((r[k] for k in r if k.endswith("Value")), "")}
            for r in (p.get("fields") or {}).get("values") or []
        ]
        rows += [r for of in (p.get("values") or {}).values() for r in of or []]
        for r in rows:
            name = str(r.get("name") or "")
            if name.startswith("="):
                return [((), [Computed(named(name))])], True
            found.append((tuple(name.split(".")), value(r.get("value", ""))))
        if s.version < 3:
            keeps = not p.get("keepOnlySet")
        elif s.version < 3.3:
            keeps = p.get("include", "all") != "none"
        else:
            keeps = bool(p.get("includeOtherFields"))
        if keeps and p.get("include") in ("selected", "except"):
            return [((), [Computed(frozenset())])], True
        return found, keeps

    # ── Conditions ──

    @staticmethod
    def rules(s: Step) -> list[dict] | None:
        """The conditions of each output, for the steps that choose by them."""
        p = s.params
        if s.short in ("if", "filter"):
            c = p.get("conditions") or {}
            return [c] if "conditions" in c else [{"old": c}]
        if s.short == "switch":
            rows = (p.get("rules") or {}).get("values") or (p.get("rules") or {}).get("rules")
            if p.get("mode") == "expression" or not rows:
                return [{"old": p}]
            return [r.get("conditions") or {"old": {**r, "value1": p.get("value1")}} for r in rows]
        return None

    def tests(self, s: Step) -> list[Test | None] | None:
        rows = self.rules(s)
        if rows is None:
            return None
        found: list[Test | None] = []
        for c in rows:
            parts = [q for _, v in settings(c) for q in value(v)]
            paths = {q for q in parts if isinstance(q, Path)}
            if len(paths) != 1 or any(isinstance(q, Computed) for q in parts):
                found.append(None)
                continue
            [path], one = paths, c.get("conditions") or []
            equals: str | bool | None = None
            if len(one) == 1 and value(one[0].get("leftValue", "")) == [path]:
                op = one[0].get("operator") or {}
                right = one[0].get("rightValue")
                if op.get("type") == "boolean" and op.get("operation") in ("true", "false"):
                    equals = op["operation"] == "true"
                elif (
                    (op.get("operation"), op.get("type")) == ("equals", "string")
                    and isinstance(right, str)
                    and not right.startswith("=")
                ):
                    equals = right
            found.append(Test(path, equals))
        return found

    # ── One graph ──

    def graph(self, trigger: str) -> dict:
        self.runs = {trigger} | self.w.after(trigger)
        self.nodes, self.edges, self.caps = [], [], []
        self.ends = 0
        order = [s for n, s in self.w.steps.items() if n in self.runs]
        self.ports = {s.name: self.outputs(s, trigger) for s in order}
        for s in order:
            self.step(s, trigger)
        fed = {(e["from"]) for e in self.edges}
        for s in order:  # an output that leads nowhere ends there
            for port in self.ports[s.name] or []:
                at = f"{self.node[s.name]}.{port}"
                if at not in fed:
                    self.ends += 1
                    self.nodes.append(
                        {"name": f"End{self.ends}", "inputs": [ITEM], "output": ITEM,
                         "ensures": ["out == in0"]}
                    )  # fmt: skip
                    self.edges.append({"from": at, "to": f"End{self.ends}"})
        caps = list(dict.fromkeys(self.caps))
        return {
            "name": f"W{self.w.triggers.index(trigger)}",
            "parameters": [ITEM, *caps],
            "capabilities": caps,
            "nodes": self.nodes,
            "data_edges": self.edges,
        }

    def outputs(self, s: Step, trigger: str) -> list[str] | None:
        """The forms of what a step gives: one for each way out, and `none` where it may give
        nothing, or more than one thing for each it is given."""
        if s.name == trigger or s.flag("disabled") or s.short in kinds.PASSES:
            return None
        last = max([i for i, ts in s.outs.items() if ts], default=0)
        rules = self.rules(s)
        if s.short == "filter":
            return ["o0", "none"]
        if s.short == "if":
            return [f"o{i}" for i in range(max(2, last + 1))]
        if rules is not None:
            falls = bool((s.params.get("options") or {}).get("fallbackOutput") == "extra")
            return [f"o{i}" for i in range(max(len(rules) + falls, last + 1))] + (
                [] if falls else ["none"]
            )
        if last or s.flag("onError") == "continueErrorOutput":
            return [f"o{i}" for i in range(max(2, last + 1))]
        return ["o0", "none"] if self.count_is_open(s) else None

    def count_is_open(self, s: Step) -> bool:
        if s.short in ("set", "wait") or s.short in kinds.ENDS or s.short in kinds.EACH:
            return False
        if kinds.is_code(s) or s.short in kinds.MANY or s.short == "merge":
            return True
        return not kinds.is_model(s) and kinds.acts(s) != "write"

    def step(self, s: Step, trigger: str) -> None:
        me, ports = self.node[s.name], self.ports[s.name]
        grants, sent = self.grants(s) if s.name != trigger else ([], None)
        self.caps += grants
        names, computed = self.refers(s)
        feeds, merge = self.feeds(s, sorted(names | computed))
        here = {None: 0, **{n: k for n, k in feeds["steps"].items()}}
        node = {
            "name": me,
            "inputs": [ITEM] * max(1, feeds["n"]) + grants,
            "output": " | ".join(f"{p}: {ITEM}" for p in ports) if ports else ITEM,
            "ensures": [],
        }
        if merge:
            node["merge"] = True
        said = self.says(s, trigger, here)
        node["ensures"] = said + self.sends(s, sent, here)
        self.nodes.append(node)
        for a, port, k in feeds["edges"]:
            e = {"from": f"{self.node[a]}.{port}" if port else self.node[a], "to": me}
            self.edges.append({**e, "to_input": k} if feeds["n"] > 1 else e)

    # ── What a step is fed ──

    def refers(self, s: Step) -> tuple[set[str], set[str]]:
        """The steps that a step's settings name: to hand a value on, and for anything else."""
        paths, computed = set(), set()
        for of in [s, *self.helped(s)]:
            for _, v in settings(of.params):
                if kinds.is_code(of) and isinstance(v, str):
                    computed |= named(v)
                for p in value(v):
                    if isinstance(p, Path) and p.step:
                        paths.add(p.step)
                    elif isinstance(p, Computed):
                        computed |= p.steps
        ok = {n for n in paths | computed if n in self.runs and s.name in self.w.after(n)}
        return paths & ok, computed & ok

    def helped(self, s: Step) -> list[Step]:
        found, todo = [], list(s.helpers)
        while todo:
            h = todo.pop()
            if all(h is not f for f in found):
                found.append(h)
                todo += h.helpers
        return found

    def ways(self, a: str, to: str) -> list[str | None]:
        """The forms of a step's output after which another can run."""
        ports = self.ports[a]
        if not ports:
            return [None]
        return [p for p in ports if p != "none" and (to in self.w.after(a, int(p[1:])))]

    def feeds(self, s: Step, names: list[str]) -> tuple[dict, bool]:
        first = [(a, i) for k in sorted(s.into) for a, i in s.into[k] if a in self.runs]
        wide = s.short == "merge" and len([k for k in s.into if s.into[k]]) > 1
        edges, n = [], 0
        inputs = [s.into[k] for k in sorted(s.into)] if wide and not self.exclusive(s) else [first]
        for group in inputs:
            group = [(a, i) for a, i in group if a in self.runs]
            if group:
                edges += [(a, f"o{i}" if self.ports[a] else None, n) for a, i in group]
                n += 1
        steps = {}
        for a in names:
            if len(first) == 1 and first[0][0] == a:
                steps[a] = 0  # the step before is what comes in
                continue
            steps[a] = n
            edges += [(a, port, n) for port in self.ways(a, s.name)]
            n += 1
        edges = list(dict.fromkeys(edges))
        merge = len({k for _, _, k in edges}) < len(edges)
        return {"edges": edges, "n": n, "steps": steps}, merge

    def exclusive(self, s: Step) -> bool:
        """Whether the inputs of a merge lie on different ways out of one step, so that only one
        of them ever arrives."""
        ends = [{a for a, _ in s.into[k]} for k in s.into if s.into[k]]
        for n in self.runs:
            ports = self.ports[n]
            ways = [p for p in ports or [] if p != "none"]
            if len(ways) < 2:
                continue
            by = []
            for group in ends:
                by.append({
                    p for p in ports if p != "none"
                    for a in group
                    if a in self.w.after(n, int(p[1:])) or (a == n and any(
                        t == s.name for t, _ in self.w.steps[n].outs.get(int(p[1:]), [])))
                })  # fmt: skip
            if all(by) and all(not x & y for i, x in enumerate(by) for y in by[i + 1 :]):
                return True
        return False

    # ── What the settings say ──

    def source(self, p: Path, here: dict) -> tuple[str, Fields] | None:
        """Where a value that is handed on comes from; None for a step that never ran before."""
        return (f"in{here[p.step]}", p.fields) if p.step in here else None

    def text(self, parts: list[Part], here: dict) -> str | None:
        """Parts as a text with holes, or None if any is computed, or is true or false, which no
        hole can hold: the line would then be one that no body meets, and settle a value for no
        reason. Fixed text is kept as a number, so that no graph holds a workflow's words."""
        found = []
        for p in parts:
            if isinstance(p, Computed):
                return None
            if isinstance(p, str):
                found.append(self.texts.setdefault(p, f"t{len(self.texts)}"))
            elif (at := self.source(p, here)) is not None:
                root, f = at
                if not f or any(self.fields.flag(g) for g in self.fields.below(f)):
                    return None
                found += [f"{{{self.fields.at(root, g)}}}" for g in self.fields.below(f)]
        return " ".join(found)

    def says(self, s: Step, trigger: str, here: dict) -> list[str]:
        ports = self.ports[s.name]
        if s.name == trigger or s.flag("disabled") or s.short in kinds.PASSES:
            return ["out == in0"]
        if s.short == "wait" and s.params.get("resume", "timeInterval") in (
            "timeInterval", "specificTime"
        ):  # fmt: skip
            return ["out == in0"]
        if s.flag("onError") or s.flag("continueOnFail"):
            return []
        if s.short == "set":
            return self.sets(s, here)
        tests = self.tests(s)
        if tests is None or ports is None:
            return []
        lines = [f"when out is {p}: out == in0" for p in ports]
        return lines + self.route(tests, ports, here)

    def route(self, tests: list[Test | None], ports: list[str], here: dict) -> list[str]:
        """Each way out, tied to one value. Our language holds a choice only between sets of
        values, so `is 'a'` against anything else is not held, unless `whole` is asked for."""
        if any(t is None for t in tests) or len({t.path for t in tests}) != 1:
            return []
        path = tests[0].path
        at = self.source(path, here)
        if at is None or at[0] != "in0" or not at[1] or not self.fields.plain(at[1]):
            return []
        out = self.fields.at("out", at[1])
        flags = [t.equals for t in tests]
        if self.fields.flag(at[1]) and all(isinstance(f, bool) for f in flags) and len(ports) == 2:
            first = flags[0]
            return [
                f"when out is {ports[0]}: {out} == {str(first).lower()}",
                f"when out is {ports[1]}: {out} == {str(not first).lower()}",
            ]
        if not self.whole or self.fields.flag(at[1]):
            return []
        return [f"when out is {p}: {out} == 'v{i}'" for i, p in enumerate(ports)]

    def sets(self, s: Step, here: dict) -> list[str]:
        rows, keeps = self.assigned(s)
        given: dict[Fields, str | None] = {}
        for f, parts in rows:
            if not f:
                return []
            for g in self.fields.below(f):
                given[g] = None
            if len(parts) == 1 and isinstance(parts[0], Path):
                at = self.source(parts[0], here)
                for g in self.fields.below(f):
                    if at is None:
                        given[g] = "''"
                    elif at[1] + g[len(f) :] in self.fields.names:
                        h = at[1] + g[len(f) :]
                        if self.fields.plain(h) and self.fields.flag(h) == self.fields.flag(g):
                            given[g] = self.fields.at(at[0], h)
            elif self.fields.plain(f) and (t := self.text(parts, here)) is not None:
                given[f] = json.dumps(t)
        lines = []
        for g in self.fields.below(()):
            out = self.fields.at("out", g)
            if g in given:
                if given[g] is not None and not (self.fields.flag(g) and given[g][0] in "'\""):
                    lines.append(f"{out} == {given[g]}")
            elif keeps:
                lines.append(f"{out} == {self.fields.at('in0', g)}")
            else:
                lines.append(f"{out} == {'false' if self.fields.flag(g) else chr(39) * 2}")
        return [*lines, "out.rest == in0.rest" if keeps else "out.rest == ''"]

    # ── What a step does outside ──

    def grants(self, s: Step) -> tuple[list[str], list[Part] | None]:
        """Its handles, and what it sends, in parts, where it makes one call that is stated."""
        reads, writes = set(), set()
        if s.flag("disabled") or s.short in kinds.PASSES | kinds.ENDS:
            return [], None
        plain = {"set", "wait", "if", "filter", "switch", "merge"} | kinds.EACH | kinds.MANY
        grants = []
        if kinds.is_code(s):
            if any(isinstance(v, str) and kinds.CALLS_OUT.search(v) for _, v in settings(s.params)):
                writes.add("web")
        elif kinds.is_model(s):
            grants.append("LLMClient<inference>")
        elif s.short not in plain:
            (reads if kinds.acts(s) == "read" else writes).add(kinds.service(s))
        for h in self.helped(s):
            if h.short.startswith(INSIDE):
                continue
            if h.short.startswith("memory"):
                writes.add(MEMORY)
            else:
                (reads if kinds.acts(h) == "read" else writes).add(kinds.service(h))
        grants += [f"StateHandle<'{w}', read-write>" for w in sorted(writes)]
        grants += [f"StateHandle<'{r}', read>" for r in sorted(reads - writes)]
        once = len(writes) == 1 and not s.helpers and not kinds.is_code(s) and not kinds.is_model(s)
        if not once or s.flag("retryOnFail"):
            return grants, None
        return grants, self.call(s)

    @staticmethod
    def call(s: Step) -> list[Part]:
        """Every setting of a step that acts, in order: together they are what it sends. A setting
        that takes whatever comes in, or a file by its name, is a use of what comes in."""
        parts: list[Part] = []
        for at, v in settings(s.params):
            key = at.rsplit(".", 1)[-1]
            if v == "autoMapInputData" or (key == "dataMode" and "auto" in str(v).lower()):
                return [Computed(frozenset())]
            if ("binary" in key.lower() or key == "inputDataFieldName") and isinstance(v, str):
                of = value(v)
                if len(of) != 1 or not isinstance(of[0], str):
                    return [Computed(frozenset())]
                parts.append(Path(None, ("binary", of[0])))
            else:
                parts += value(v)
        return parts

    def sends(self, s: Step, parts: list[Part] | None, here: dict) -> list[str]:
        if parts is None or (text := self.text(parts, here)) is None:
            return []
        return [
            "len(sent.put) == 1",
            "len(sent.delete) == 0",
            "each sent.put: it.key == 'k'",
            f"each sent.put: it.value == {json.dumps(text)}",
        ]


def translate(w: Workflow, whole: bool = False) -> Translated:
    t = _Translation(w, whole)
    for s in w.steps.values():  # a file that is sent is a field like another
        for p in t.call(s):
            if isinstance(p, Path) and p.fields:
                t.fields.add(p.fields)
    graphs = [t.graph(n) for n in w.triggers]
    of = defaultdict(str, {v: k for k, v in t.node.items()})
    counted = [t.node[n] for n, s in w.steps.items() if not s.trigger]
    return Translated(graphs, t.fields.records(), dict(of), counted, w.unreached)


def refusals(t: Translated) -> list[str]:
    """What the validator has against the graphs: none, for a workflow that is not refused."""
    from graph_obligations import shapes_of

    return validate_graph_dicts(t.graphs, shapes_of(t.records))
