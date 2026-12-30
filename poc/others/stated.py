"""A workflow as graphs of ours, with n8n's promises stated in them (state-more-of-the-steps). The
rules are those of `translate.py`; what is added is in `promises.py`, and nothing in the checker."""

from __future__ import annotations

from . import kinds, promises
from .promises import CODE, FILE, KEPT, OLD, Promise
from .translate import REST, Part, _Translation
from .workflow import Computed, Fields, Step

TIMED = ("timeInterval", "specificTime")


class Mended(_Translation):
    """The rules of entry 09, but for what they took for granted and n8n's code does not do:

    - `html` gives several for a list of pages, and one for all as a table;
    - an old `dateTime` gives nothing for a value that is not there;
    - a wait for a request gives what the request holds;
    - a `set` step whose yes or no is worked out may do either;
    - `googleSheets`, adding a row to an empty sheet, sends all that comes in, whatever its
      settings name;
    - a step that runs for the first item alone does not give one for each.

    (The other fault, of a workflow that its own errors start, is mended on the lists.)"""

    def count_is_open(self, s: Step) -> bool:
        if s.flag("executeOnce") and s.short in OLD and s.name not in self.w.triggers:
            return True
        if s.short == "html":
            return not promises.of(s, self.w).one
        if s.short == "dateTime" and s.version < 2:
            return True
        if s.short == "wait" and s.params.get("resume", "timeInterval") not in TIMED:
            return True
        return super().count_is_open(s)

    @staticmethod
    def call(s: Step) -> list[Part]:
        return [Computed(frozenset())] if adds_a_row(s) else _Translation.call(s)

    def says(self, s: Step, trigger: str, here: dict) -> list[str]:
        if s.flag("executeOnce") and s.short in OLD and s.name != trigger:
            return []
        if s.short == "set" and s.name != trigger and not s.off and _worked_out(s):
            return []
        return super().says(s, trigger, here)


def adds_a_row(s: Step) -> bool:
    """`append`, and the same in an old `appendOrUpdate`, whose code turns to mapping by itself
    when it finds nothing in the sheet."""
    op, old = s.params.get("operation"), s.version < 4.4
    return s.short == "googleSheets" and (
        op == "append" or (op == "appendOrUpdate" and old) or str(op).startswith("=")
    )  # fmt: skip


def _worked_out(s: Step) -> bool:
    options = s.params.get("options")
    options = options if isinstance(options, dict) else {"": options}
    of = [s.params.get(k) for k in ("includeOtherFields", "keepOnlySet", "include")]
    return any(isinstance(v, str) and v.startswith("=") for v in [*of, *options.values()])


class Stated(Mended):
    """With the promises. Those named here can be left out, to see what each does."""

    one = True  # that a step gives one result
    keeps = True  # what it hands on
    service = True  # promises that rest on a service's interface, beside those of n8n's code
    models = True  # promises of steps that hold a model

    def promise(self, s: Step) -> Promise:
        if s.name in self.w.triggers or (kinds.is_model(s) and not self.models):
            return Promise()
        p = promises.of(s, self.w)
        return p if self.service or p.one in (None, CODE) else Promise()

    def _gather(self) -> None:
        for s in self.w.steps.values():  # a field that a step puts there is a field like another
            if self.keeps:
                for f in self.promise(s).changed:
                    self.fields.add(f)
        super()._gather()

    def count_is_open(self, s: Step) -> bool:
        return super().count_is_open(s) and not (self.one and self.promise(s).one)

    def says(self, s: Step, trigger: str, here: dict) -> list[str]:
        lines = super().says(s, trigger, here)
        if lines or s.name == trigger or not self.keeps:
            return lines
        ports = self.ports[s.name]
        said = self.handed_on(self.promise(s))
        return [f"when out is {p}: {line}" for p in ports for line in said] if ports else said

    def handed_on(self, p: Promise) -> list[str]:
        """Field by field, as for a step that sets fields."""
        if p.json == p.files == KEPT and not p.changed:
            return ["out == in0"]
        lines = []
        for g in self.fields.below(()):
            how = p.files if g[0] == FILE else p.json
            if how is None or any(_meet(g, f) for f in p.changed):
                continue
            nothing = "false" if self.fields.flag(g) else "''"
            at = self.fields.at("in0", g) if how == KEPT else nothing
            lines.append(f"{self.fields.at('out', g)} == {at}")
        for name, how in zip(REST, (p.json, p.files), strict=True):
            if how is not None:
                lines.append(f"out.{name} == " + (f"in0.{name}" if how == KEPT else "''"))
        return lines


def _meet(a: Fields, b: Fields) -> bool:
    n = min(len(a), len(b))
    return a[:n] == b[:n]
