"""Model-free bodies that take each outcome of the second run the other way (task 3.6).

    python -m poc.coverage_fixtures     # what each gives, through the run's own steps

Each fixture is a few nodes, their references and their mutants as observed behaviour, with
no component built. It goes through `widened_run.count` and `widened_run.classify`, the
functions the registered run calls, so what is shown is the pipeline's answer and not a
separate calculation. A fixture says what its outcome *can* come out as. It says nothing of
the travel and Slack library.
"""

from __future__ import annotations

import dataclasses
import io
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field

from . import coverage_report, widened
from . import observe as o
from . import vocabulary as v
from . import widened_run as w

CASES = 12
Body = Callable[[int, dict], o.Observation]


def said(value: object, *, sent: dict | None = None, op: str = "email.send",
         variant: str | None = None, refusal: str | None = None) -> o.Observation:  # fmt: skip
    """What a body did on one case: at most one write, and what it returned."""
    crossings = []
    if sent is not None:
        crossings = [{"operation": op, "args": sent, "scoped": [], "outcome": "answered"}]
    if refusal is not None:
        return o.Observation(crossings=crossings, refusal=refusal)
    return o.Observation(returned={"tag": "ok", "value": value}, crossings=crossings,
                         output=value, variant=variant)  # fmt: skip


def given(k: int) -> dict:
    return {"to": f"user{k}", "note": f"note {k}", "n": k}


@dataclass
class Fixture:
    """Nodes, each with a reference and mutants. A mutant is a function's one defect."""

    subjects: dict[str, w.Subject] = field(default_factory=dict)
    bodies: list[tuple[str, str, Body]] = field(default_factory=list)

    def node(self, name: str, reference: Body, node: v.Node, **about) -> None:
        views = [v.View((given(k),), reference(k, given(k))) for k in range(CASES)]
        wide = about.pop("wide", {})
        lists = {"writes": node.inputs[0], "elements": {}, "variants": {}, **wide}
        made = dataclasses.replace(node, version=v.V1, sent_ops=widened.write_ops(), **lists)
        self.subjects[name] = w.Subject(name, node, made, views, **about)

    def mutant(self, name: str, function: str, body: Body) -> None:
        self.bodies.append((name, function, body))

    def mutants(self) -> Iterator[w.Mutant]:
        for i, (name, function, body) in enumerate(self.bodies):
            got = [v.View((given(k),), body(k, given(k))) for k in range(CASES)]
            about = {"id": str(i), "unit": name, "function": function, "name": function}
            yield about, {name: [(self.subjects[name], got)]}

    def through(self, believe: Callable | None = None) -> tuple[dict, dict]:
        """The run's two steps over it. `believe` stands in for the beliefs, which take
        seconds, where only the classes are wanted."""
        quiet = io.StringIO()
        subjects = list(self.subjects.values())
        counted = w.count(self.mutants(), quiet)
        return counted, w.classify(self.mutants(), subjects, quiet, believe)


INPUT: tuple[v.Path, ...] = (("to", "string"), ("note", "string"), ("n", "number"))
WRITER = v.Node("Writer", (("result", "any"),), (INPUT,))
PROSE = v.Node("Prose", (("text", "string"),), (INPUT,))


def _writers(fix: Fixture, change: Callable[[str], str], many: int = 10) -> None:
    for i in range(many):
        name = f"writer{i}"
        fix.node(name, lambda k, x: said({"result": 1}, sent={"to": change(x["to"])}), WRITER,
                 service=True)  # fmt: skip
        fix.mutant(name, "run", lambda k, x: said({"result": 1}, sent={"to": "elsewhere"}))


def _prose(fix: Fixture, many: int = 10) -> None:
    """Free text that is composed, so nothing relates it to an input."""
    for i in range(many):
        name = f"prose{i}"
        fix.node(name, lambda k, x: said({"text": f"About {x['note']}."}), PROSE, content=True)
        fix.mutant(name, "run", lambda k, x: said({"text": f"On {x['note']}!"}))


def copies() -> Fixture:
    """Writers that send a value as given. R1: `both` rises."""
    fix = Fixture()
    _writers(fix, lambda s: s)
    _prose(fix)
    return fix


def transforms() -> Fixture:
    """Writers that change what they send. R1: `both` falls, and coverage is no better
    under V1."""
    fix = Fixture()
    _writers(fix, lambda s: f"@{s.upper()}")
    _prose(fix)
    return fix


def prose_only() -> Fixture:
    """No defect in a value passed through: R1's answer is the prior's. R2: V1 moves 0."""
    fix = Fixture()
    _prose(fix)
    return fix


def one_branch() -> Fixture:
    """Defects all in one branch of a sum. R2: 0 under V0, and covered under V1."""
    fix = Fixture()
    paths: tuple[v.Path, ...] = (("code", "string"),)
    node = v.Node("Gate", (("id", "number"), *paths), (INPUT,))

    def reference(k: int, x: dict) -> o.Observation:
        if k % 2:
            return said({"code": x["to"]}, variant="Rejected")
        return said({"id": k}, variant="Accepted")

    def altered(k: int, x: dict) -> o.Observation:
        return said({"code": "other"}, variant="Rejected") if k % 2 else reference(k, x)

    for i in range(3):
        name = f"gate{i}"
        fix.node(name, reference, node, wide={
            "variants": {"Accepted": (("id", "number"),), "Rejected": paths}, "writes": (),
        })  # fmt: skip
        fix.mutant(name, "run", altered)
    return fix


def one_element() -> Fixture:
    """A filter that invents an item: only an element atom sees it."""
    fix = Fixture()
    node = v.Node("Filter", (("items", "strings"),), ((*INPUT, ("items", "strings")),))
    lists = {"out.items": (("", "string"),), "in0.items": (("", "string"),)}

    def items(k: int) -> list[str]:
        return [f"a{k}", f"b{k}"]

    fix.node("filter", lambda k, x: said({"items": items(k)[: 1 + k % 2]}), node,
             wide={"elements": lists, "writes": ()})  # fmt: skip
    # `given` holds no list, so this fixture adds one to every case's input.
    subject = fix.subjects.pop("filter")
    views = [v.View(({**given(k), "items": items(k)},), r.obs)
             for k, r in enumerate(subject.reference)]  # fmt: skip
    fix.subjects["filter"] = w.Subject("filter", subject.node, subject.wide, views)
    fix.mutant("filter", "run", lambda k, x: said({"items": [f"a{k}", "invented"][: 1 + k % 2]}))
    return fix


def a_known_form() -> Fixture:
    """A defect V0 covers through a statement no graph makes: the reference always returns
    one kind. A V1 that lost that form would lose the defect."""
    fix = Fixture()
    node = v.Node("Kind", (("kind", "Kind"),), (INPUT,), members={"Kind": ("a", "b")})
    fix.node("known", lambda k, x: said({"kind": "a"}), node, wide={"writes": ()})
    fix.mutant("known", "run", lambda k, x: said({"kind": "b"}))
    return fix


def rarely_read() -> Fixture:
    """A variant returned on one fitted case alone: its atoms neither fail on the other half
    nor hold there, and the defect rests on them."""
    fix = Fixture()
    fit, _ = w.halves("rare", CASES)
    node = v.Node("Rare", (("code", "string"),), (INPUT,))
    paths = {"A": (("id", "number"),), "B": (("code", "string"),)}

    def body(k: int, x: dict, code: str | None = None) -> o.Observation:
        if k == fit[0]:
            return said({"code": code or x["to"]}, variant="B")
        return said({"id": k}, variant="A")

    fix.node("rare", body, node, wide={"variants": paths, "writes": ()})
    fix.mutant("rare", "run", lambda k, x: body(k, x, "other"))
    return fix


def loud() -> Fixture:
    """Bodies that only stop. R3: covered where a grant's scope refuses a call, and not
    where the body fails unasked."""
    fix = Fixture()
    _writers(fix, lambda s: s, many=2)
    fix.bodies = [
        ("writer0", "scope", lambda k, x: said(None, refusal="capability")),
        ("writer1", "trap", lambda k, x: said(None, refusal="trap")),
    ]
    return fix


def answered() -> Fixture:
    """A writer that misreports what the service answered: in that family, and not among
    values passed through."""
    fix = Fixture()
    _writers(fix, lambda s: s, many=1)
    fix.bodies = [("writer0", "run", lambda k, x: said({"result": 2}, sent={"to": x["to"]}))]
    return fix


def overfitted() -> Fixture:
    """R4: a reference that returns one kind on the half its specification is fitted on, and
    another on some case held out. `kind == 'a'` fails hold-out, and it alone covers the
    defect."""
    fix = Fixture()
    name = "overfitted"
    _, check = w.halves(name, CASES)
    node = v.Node("Kind", (("kind", "Kind"),), (INPUT,), members={"Kind": ("a", "b", "c")})
    odd = check[0]
    fix.node(name, lambda k, x: said({"kind": "b" if k == odd else "a"}), node,
             wide={"writes": ()})  # fmt: skip
    fix.mutant(name, "run", lambda k, x: said({"kind": "b"}))
    return fix


def missed_by_the_gate() -> Fixture:
    """R5: a stated contract broken, and the run-time check that should refuse it gone."""
    fix = Fixture()
    node = dataclasses.replace(PROSE, ensures=("len(text) <= 40",))
    fix.node("stated", lambda k, x: said({"text": "short"}), node, enforced=lambda n, g: False)
    fix.mutant("stated", "run", lambda k, x: said({"text": "x" * 41}))
    return fix


FIXTURES = {f.__name__: f for f in (copies, transforms, prose_only, one_branch, one_element,
                                    a_known_form, loud, answered, overfitted, rarely_read,
                                    missed_by_the_gate)}  # fmt: skip


def shown() -> dict:
    """What each fixture gives, in the figures the outcomes are stated in."""
    out = {}
    for name, make in FIXTURES.items():
        counted, made = make().through()
        versions = made["versions"]
        contrast = versions[v.V1]["beliefs"]["contrast"]
        out[name] = {
            "families": {f: x["functions"] for f, x in counted["families"].items()},
            "R1 both, before and after": [contrast["stated"][k]["both"]
                                          for k in ("before", "after")],
            "R1 the answer is the prior's": coverage_report.contrast(
                versions[v.V1]["mutants"]
            )["the_answer_is_the_prior_s"],
            "R2 silent coverage, V0 and V1": [versions[x]["summary"]["silent"]["coverage"]["share"]
                                              for x in v.VERSIONS],
            "R3 loud coverage": versions[v.V1]["summary"]["loud"]["coverage"],
            "R4 atoms failing hold-out": made["holdout"][v.V1]["atoms"],
            "R4 defects only they cover": len(
                made["holdout"][v.V1]["covered_only_by_atoms_that_fail"]),
            "R5 stated-missed": sum(r["class"] == v.MISSED for r in versions[v.V1]["mutants"]),
        }  # fmt: skip
    return out


if __name__ == "__main__":
    for name, figures in shown().items():
        print(name)
        for k, x in figures.items():
            print(f"  {k}: {x}")
    sys.exit(0)
