"""The ten systems run with remaining types and without: what reaches every destination is the same
(say-which-code-to-read, task 2.5). The two bases run everywhere; the eight changes need their
components, which are under `var/`."""

from __future__ import annotations

import pytest

from poc.change import architect, cases, run, unseen, unseen_registration
from poc.remaining import Plan
from poc.sandbox.host import available
from tests.remaining_bodies import asking

BASES = ("customer-support", "feed-triage")


def _apart(system, bodies, shown) -> tuple[list[str], int]:
    """The cases in which the two runs differ, and how much was done outside in all."""
    after, serve, plans = asking(system, bodies)
    assert plans
    differ, acts = [], 0
    for case in shown:
        plain, asked = run.run(system, bodies, case), run.run(after, serve, case)
        acts += len(plain.outside)
        if run.differences(asked, plain) or asked.broke != plain.broke:
            differ.append(case.name)
    return differ, acts


@pytest.mark.parametrize("name", BASES)
def test_a_base_does_what_it_did(name):
    differ, acts = _apart(architect.load(name), {}, [*cases.SHOWN[name], *cases.JUDGING[name]])
    assert differ == [] and acts > 20


@pytest.mark.parametrize("new", [False, True], ids=["first", "unseen"])
@pytest.mark.parametrize("name", unseen.names())
def test_a_change_does_what_it_did(name, new):
    if not available() or not (architect.ROOT / "var/change/registered" / name).exists():
        pytest.skip("needs wasmtime and the change's components, under var/")
    [change] = unseen_registration.changes([name], new=new)
    held = change.held
    differ, acts = _apart(held.edit.after, held.bodies, held.cases)
    assert differ == [] and acts > 20


@pytest.mark.parametrize("fault", ["a call not made", "a field filled in wrong"])
def test_the_comparison_can_find_a_fault(monkeypatch, fault):
    """The runtime made wrong on purpose, with contracts off so that nothing else stops it."""
    name = "customer-support"
    if fault == "a call not made":
        monkeypatch.setattr(Plan, "calls", lambda *_: [])
    else:
        right = Plan._worth
        monkeypatch.setattr(Plan, "_worth", lambda *a: "x" if (v := right(*a)) and
                            isinstance(v, str) else v)  # fmt: skip
    monkeypatch.setattr("poc.contracts.check", lambda *_, **__: None)
    differ, _ = _apart(architect.load(name), {}, cases.JUDGING[name])
    assert differ
