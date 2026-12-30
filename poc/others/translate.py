"""A workflow as graphs of ours, one for each trigger, by the rules of `RULES.md`. A contract line
is written only for what a setting says; whatever is in doubt is left to the step."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from graph_validator import CONTRADICTED, UNSATISFIABLE

from poc.graph import validate_graph_dicts

from . import definitions, kinds
from .workflow import (
    Computed,
    Fields,
    Part,
    Path,
    Refused,
    Step,
    Workflow,
    field_path,
    named,
    settings,
    value,
)

LEAF = "String"
ITEM = "Item"

REST = ("rest", "files")  # what comes in besides the fields that some step names
MOST = 400  # fields; beyond them, a field that is set from another is left open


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
        found: dict[str, dict] = {ITEM: dict.fromkeys(REST, LEAF)}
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
    apart: int = 0  # steps that name one on another way, whose result is taken as not there
    errors: list[str] = field(default_factory=list)  # what the validator has against the graphs


class _Translation:
    def __init__(
        self,
        w: Workflow,
        whole: bool = False,
        untied: frozenset[str] = frozenset(),
        fields: bool = True,
    ) -> None:
        self.w, self.whole = w, whole  # `whole`: conditions our language cannot hold are held
        self.untied = untied  # steps whose ways are not tied to a value, though they could be
        every = [h for s in w.steps.values() for h in [s, *self.helped(s)]]
        self.hosts = {n for h in every if (n := kinds.service(h)).startswith(f"{kinds.WEB}-")}
        self.fields = Fieldset()
        self.node = {n: f"S{i}" for i, n in enumerate(w.steps)}
        self.texts: dict[str, str] = {}
        self.apart: set[tuple[str, str]] = set()
        self.streams = any(kinds.answers(s) == "streaming" for s in w.steps.values())
        if fields:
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
                    a, b = sorted((f, parts[0].fields), key=len)
                    if b[: len(a)] != a:  # one inside the other would have fields without end
                        same.append((a, b))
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
                        if len(self.fields.names) < MOST:
                            self.fields.add(y + g[len(x) :])
            if len(self.fields.names) == before:
                break

    def assigned(self, s: Step) -> tuple[list[tuple[Fields, list[Part]]], bool]:
        """What a step that sets fields sets, and whether it keeps the others. Settings of a form
        that we do not know, such as an expression for all of them, leave the step open."""
        if s.short != "set":
            return [], False
        try:
            return self._assigned(s)
        except (AttributeError, TypeError):
            return [((), [Computed(named(json.dumps(s.params)))])], True

    @staticmethod
    def _assigned(s: Step) -> tuple[list[tuple[Fields, list[Part]]], bool]:
        p, found = s.params, []
        if p.get("mode") == "raw":
            return [((), [Computed(named(json.dumps(p)))])], True
        rows = list((p.get("assignments") or {}).get("assignments") or [])
        if (p.get("options") or {}).get("dotNotation") is False:
            return [((), [Computed(named(json.dumps(p)))])], True
        rows += [
            {"name": r.get("name"), "value": next((r[k] for k in r if k.endswith("Value")), "")}
            for r in (p.get("fields") or {}).get("values") or []
        ]
        rows += [r for of in (p.get("values") or {}).values() for r in of or []]
        for r in rows:
            name = str(r.get("name") or "")
            at = None if name.startswith("=") else field_path(name)
            if at is None:
                return [((), [Computed(named(json.dumps(p)))])], True
            if r.get("type") == "binary":
                found.append((("binary", *at), [Computed(frozenset())]))
                continue
            found.append((at, value(r.get("value", ""))))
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
            c = p.get("conditions")
            c = c if isinstance(c, dict) else {}
            return [c] if "conditions" in c else [{"old": c}]
        if s.short == "switch":
            of = p.get("rules")
            rows = (of.get("values") or of.get("rules")) if isinstance(of, dict) else None
            if p.get("mode") == "expression" or not isinstance(rows, list) or not rows:
                return [{"old": p}]
            rows = [r if isinstance(r, dict) else {} for r in rows]
            return [r.get("conditions") or {"old": {**r, "value1": p.get("value1")}} for r in rows]
        return None

    def tests(self, s: Step) -> list[Test | None] | None:
        rows = self.rules(s)
        if rows is None:
            return None
        try:
            return self._tests(rows)
        except (AttributeError, TypeError, KeyError):  # of a form that we do not know
            return [None] * len(rows)

    @staticmethod
    def _tests(rows: list[dict]) -> list[Test | None]:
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
            if s.name != trigger and len([i for i, ts in s.outs.items() if ts]) > 1:
                options = s.params.get("options")
                options = options if isinstance(options, dict) else {}
                if options.get("allMatchingOutputs") or options.get("multiClass"):
                    raise Refused("a step that may go several ways at once")
            self.step(s, trigger)
        self.acyclic()
        fed = {(e["from"]) for e in self.edges}
        # Where the caller is given what the last step gave, each end may be the last.
        answer = [_to(kinds.CALLER)] if any(map(kinds.answers, order)) else []
        self.caps += answer
        for s in order:  # an output that leads nowhere ends there
            for port in self.ports[s.name] or ([None] if answer else []):
                at = f"{self.node[s.name]}.{port}" if port else self.node[s.name]
                if at not in fed:
                    self.ends += 1
                    self.nodes.append(
                        {"name": f"End{self.ends}", "inputs": [ITEM, *answer], "output": ITEM,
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
        if s.name == trigger or s.off or s.short in kinds.PASSES:
            return None
        last = max([i for i, ts in s.outs.items() if ts], default=0)
        rules = self.rules(s)
        if s.short == "filter":
            return ["o0", "none"]
        if s.short == "if":
            return [f"o{i}" for i in range(max(2, last + 1))]
        if rules is not None:
            options = s.params.get("options")
            falls = isinstance(options, dict) and options.get("fallbackOutput") == "extra"
            return [f"o{i}" for i in range(max(len(rules) + falls, last + 1))] + (
                [] if falls else ["none"]
            )
        if last or s.flag("onError") == "continueErrorOutput":
            return [f"o{i}" for i in range(max(2, last + 1))]
        return ["o0", "none"] if self.count_is_open(s) else None

    def count_is_open(self, s: Step) -> bool:
        return s.short not in {"set", "wait"} | kinds.ENDS | kinds.EACH

    def acyclic(self) -> None:
        """What a step takes from one beside it makes an edge, and two such may make a ring."""
        into: dict[str, set[str]] = defaultdict(set)
        for e in self.edges:
            into[e["to"]].add(e["from"].partition(".")[0])
        left = {n["name"] for n in self.nodes}
        while ready := {n for n in left if not into[n] & left}:
            left -= ready
        if left:
            raise Refused("steps that use each other's results")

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
        ok = {n for n in paths | computed if n in self.runs and self.may_have_run(n, s.name)}
        late = self.w.after(s.name) | {s.name}
        self.apart |= {(s.name, n) for n in (paths | computed) & self.runs - ok - late}
        return paths & ok, computed & ok

    def may_have_run(self, a: str, to: str) -> bool:
        """Whether a step can have run before another: all but those after it, and those that lie on
        another way out of one step. n8n runs what lies side by side one after the other."""
        if a == to or a in self.w.after(to):
            return False
        if to in self.w.after(a):
            return True
        for n in self.runs - {a, to}:
            ways = [{p for p in self.ports[n] or [] if p != "none" and x in self.beyond(n, p)}
                    for x in (a, to)]  # fmt: skip
            if all(ways) and not ways[0] & ways[1] and not {a, to} & self.without(n):
                return False
        return True

    def beyond(self, n: str, port: str) -> set[str]:
        return self.w.after(n, int(port[1:]))

    def without(self, n: str) -> set[str]:
        """What still runs if one step does not."""
        seen, todo = set(), [t for t in self.w.triggers if t in self.runs]
        while todo:
            if (m := todo.pop()) not in seen and m != n:
                seen.add(m)
                todo += [t for ts in self.w.steps[m].outs.values() for t, _ in ts]
        return seen

    def helped(self, s: Step) -> list[Step]:
        found, todo = [], list(s.helpers)
        while todo:
            h = todo.pop()
            if not h.off and all(h is not f for f in found):
                found.append(h)
                todo += h.helpers
        return found

    def ways(self, a: str, to: str) -> list[str | None]:
        """The forms of a step's output after which another can run."""
        ports = self.ports[a]
        if not ports:
            return [None]
        ways = [p for p in ports if p != "none"]
        return [p for p in ways if to in self.beyond(a, p)] or ways

    def feeds(self, s: Step, names: list[str]) -> tuple[dict, bool]:
        first = [(a, i) for k in sorted(s.into) for a, i in s.into[k] if a in self.runs]
        wide = s.short in ("merge", "compareDatasets") and len([k for k in s.into if s.into[k]]) > 1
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
        """Where a value that is handed on comes from; None for a step that cannot have run."""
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
            else:
                if (at := self.source(p, here)) is None:
                    return None
                root, f = at
                if not f or any(self.fields.flag(g) for g in self.fields.below(f)):
                    return None
                found += [f"{{{self.fields.at(root, g)}}}" for g in self.fields.below(f)]
        return " ".join(found)

    def says(self, s: Step, trigger: str, here: dict) -> list[str]:
        ports = self.ports[s.name]
        if s.name == trigger or s.off or s.short in kinds.PASSES:
            return ["out == in0"]
        if s.short == "wait" and s.params.get("resume", "timeInterval") in (
            "timeInterval", "specificTime"
        ):  # fmt: skip
            return ["out == in0"]
        if s.flag("onError") not in (None, "stopWorkflow") or s.flag("continueOnFail"):
            return []
        if s.short == "set":
            return self.sets(s, here)
        tests = self.tests(s)
        if tests is None or ports is None or s.flag("alwaysOutputData"):
            return []
        lines = [f"when out is {p}: out == in0" for p in ports]
        return lines + ([] if s.name in self.untied else self.route(s, tests, ports, here))

    def route(self, s: Step, tests: list[Test | None], ports: list[str], here: dict) -> list[str]:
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
        me = self.node[s.name]
        return [f"when out is {p}: {out} == '{me} {i}'" for i, p in enumerate(ports)]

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
                    if at is not None and at[1] + g[len(f) :] in self.fields.names:
                        h = at[1] + g[len(f) :]
                        if self.fields.plain(h) and self.fields.flag(h) == self.fields.flag(g):
                            given[g] = self.fields.at(at[0], h)
            elif self.fields.plain(f) and (t := self.text(parts, here)) is not None:
                given[f] = json.dumps(t)
        lines, files = [], self.keeps_files(s, keeps)
        for g in self.fields.below(()):
            out = self.fields.at("out", g)
            stays = files if g[0] == "binary" else keeps
            if g in given:
                if given[g] is not None and not (self.fields.flag(g) and given[g][0] in "'\""):
                    lines.append(f"{out} == {given[g]}")
            elif stays:
                lines.append(f"{out} == {self.fields.at('in0', g)}")
            else:
                lines.append(f"{out} == {'false' if self.fields.flag(g) else chr(39) * 2}")
        for name, stays in zip(REST, (keeps, files), strict=True):
            lines.append(f"out.{name} == in0.{name}" if stays else f"out.{name} == ''")
        return lines

    @staticmethod
    def keeps_files(s: Step, keeps: bool) -> bool:
        """As n8n's own code has it, for each version."""
        options = s.params.get("options")
        options = options if isinstance(options, dict) else {}
        if s.version < 3:
            return keeps
        return keeps and not options.get("stripBinary") if s.version >= 3.4 else bool(
            options.get("includeBinary")
        )  # fmt: skip

    # ── What a step does outside ──

    def handles(self, s: Step) -> tuple[set[str], set[str]]:
        """The services that it may only read, and those that it may write to."""
        reads, writes = set(), set()
        if s.off or s.short in kinds.PASSES | kinds.ENDS:
            return reads, writes
        if self.streams and kinds.is_model(s):
            writes.add(kinds.CALLER)  # its words go out as they come
        for h in [s, *self.helped(s)]:
            if kinds.is_code(h) or h.short == "toolCode":
                writes |= self.reached_by(h)
            elif h.short in kinds.OWN_MEMORY:
                writes.add(kinds.MEMORY)
            elif not (kinds.is_model(h) or kinds.INSIDE.match(h.short) or kinds.works_inside(h)):
                (reads if kinds.reads_only(h) else writes).add(kinds.service(h))
        if kinds.WEB in writes:
            writes |= self.hosts  # an address that is worked out may be any of them
        return reads - writes, writes

    def grants(self, s: Step) -> tuple[list[str], list[Part] | None]:
        """Its handles, and what it sends, in parts, where it makes one call that is stated."""
        if s.off or s.short in kinds.PASSES | kinds.ENDS:
            return [], None
        reads, writes = self.handles(s)
        grants = ["LLMClient<inference>"] if kinds.is_model(s) else []
        grants += map(_to, sorted(writes))
        grants += [f"StateHandle<'{r}', read>" for r in sorted(reads)]
        once = len(writes) == 1 and not s.helpers and not kinds.is_code(s) and not kinds.is_model(s)
        once = once and s.short not in kinds.OTHER_WORKFLOWS  # it hands on all that came in
        once = once and definitions.of(s.type, s.version) is not None
        if not once or s.flag("retryOnFail"):
            return grants, None
        return grants, self.call(s)

    @staticmethod
    def reached_by(s: Step) -> set[str]:
        """What code can act on, by what is written in it."""
        text = json.dumps(s.params)
        found = {kinds.WEB} if kinds.CALLS_OUT.search(text) else set()
        found |= {kinds.KEPT} if kinds.KEEPS.search(text) else set()
        return found | {"executeCommand": {"disk"}, "ssh": {"ssh"}}.get(s.short, set())

    @staticmethod
    def call(s: Step) -> list[Part]:
        """Every setting of a step that acts, in order: together they are what it sends. A setting
        that takes whatever comes in, or a file by its name, is a use of what comes in."""
        parts: list[Part] = []
        said = definitions.of(s.type, s.version) or {}
        uses, takes = set(said.get("uses", ())), said.get("takes", {})
        if kinds.takes_all(s) or _left_out(s.params, said.get("rows", {})):
            return [Computed(frozenset())]
        for at, v in settings(s.params):
            keys = [k.rstrip("[]") for k in at.split(".") if k]
            if str(v).lower().startswith("automap") or str(v).endswith("IncomingItem"):
                return [Computed(frozenset())]
            if str(v) == "allIncomingItems" or (keys and str(v) in takes.get(keys[-1], ())):
                return [Computed(frozenset())]
            file, used = any(map(definitions.FILE.search, keys)), bool(uses & set(keys))
            aside = v is True and re.search("binary|attachment", at, re.I)  # its name says which
            if v in definitions.NOTHING or not (file or used) or aside:
                parts += value(v)
            elif file and isinstance(v, str) and re.fullmatch(r"[\w-]+", v):
                parts.append(Path(None, ("binary", v)))
            else:
                return [Computed(frozenset())]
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


def _to(service: str) -> str:
    return f"StateHandle<'{service}', read-write>"


def _left_out(p: Any, rows: dict[str, list[str]]) -> bool:
    """Whether a row of a group lacks a setting whose default takes from what comes in."""
    if isinstance(p, list):
        return any(_left_out(v, rows) for v in p)
    if not isinstance(p, dict):
        return False
    for group, of in p.items():
        for k, v in of.items() if isinstance(of, dict) else ():
            for row in v if isinstance(v, list) else [v]:
                left = rows.get(f"{group}.{k}", ())
                if isinstance(row, dict) and any(name not in row for name in left):
                    return True
    return any(_left_out(v, rows) for v in p.values())


def _translated(
    w: Workflow, whole: bool, untied: frozenset[str], by: type[_Translation]
) -> Translated:
    from graph_obligations import shapes_of

    t = by(w, whole, untied)
    for s in w.steps.values():  # a file that is sent is a field like another
        for p in t.call(s):
            if isinstance(p, Path) and p.fields:
                t.fields.add(p.fields)
    graphs = [t.graph(n) for n in w.triggers]
    of = {v: k for k, v in t.node.items()}
    counted = [t.node[n] for n, s in w.steps.items() if to_read(s)]
    records = t.fields.records()
    errors = validate_graph_dicts(graphs, shapes_of(records))
    return Translated(graphs, records, of, counted, w.unreached, len(t.apart), errors)


def to_read(s: Step) -> bool:
    """Whether a step is one that somebody would have to read: it runs, and does something."""
    return not (s.trigger or s.off or s.short in kinds.PASSES)


def translate(
    w: Workflow, whole: bool = False, by: type[_Translation] = _Translation
) -> Translated:
    """By these rules, or by others that say more (`stated.py`).

    A step whose ways are tied to a value that was settled before it has a way that is never
    taken, which our validator refuses. Such a step is left open instead."""
    for s in w.steps.values():
        if s.short in kinds.OTHER_WORKFLOWS and "$workflow.id" in json.dumps(s.params):
            raise Refused("a loop")  # it runs itself
    untied: frozenset[str] = frozenset()
    while True:
        t = _translated(w, whole, untied, by)
        dead = [e for e in t.errors if UNSATISFIABLE in e or CONTRADICTED in e]
        found = {t.steps[n] for e in dead for n in re.findall(r"node '(S\d+)'", e)[:1]}
        if not found - untied:
            return t
        untied |= found


def refusals(t: Translated) -> list[str]:
    """What the validator has against the graphs: none, for a workflow that is not refused."""
    return t.errors
