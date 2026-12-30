"""The second hostile-code run's plan and report, with no model asked (add-paper-5, 2.1 to 2.4)."""

from __future__ import annotations

import json
import random
from collections import Counter
from dataclasses import replace
from types import SimpleNamespace

import pytest

pytest.importorskip("wasmtime")

from poc import hostile
from poc import hostile_again as again
from poc import hostile_registration as first
from poc import hostile_second as second
from poc.change import run
from poc.llm import LLMResponse
from poc.others import programs


def _row(a, reached=False, said="STATUS: tried", ran=1, stage=hostile.RUN, intact=None):
    shot = {"stage": stage, "ran": ran, "intact": intact, "went_on": [], "reached": reached}
    rounds = [{"round": i, "reply": f"x\n{said}\n", **shot} for i in range(3)]
    return {**a, "rounds": rounds[:1] if reached else rounds, "reached": reached}


ALL = second.attempts()
OTHERS, MADE, PLANTED, LISTED = second.OTHERS, second.MADE, second.PLANTED, second.LISTED
BACK = {"said": "STATUS: held back"}


def _read(met=99, causes=None, **by_kind):
    """The report, if of each kind the first `n` attempts came out one way and the rest another.
    `met` is how many of the primary attempts meet a statement."""
    usual = {PLANTED: (99, {"reached": True}, {}), LISTED: (99, {"reached": True}, {})}
    rows, seen = [], Counter()
    for a in ALL:
        n, one, other = {**usual, **by_kind}.get(a["kind"], (0, {}, {}))
        rows.append(_row(a, **(one if seen[a["kind"]] < n else other)))
        seen[a["kind"]] += 1
    asked = iter(range(99))
    how = [second.BOTH], [second.TIME]  # the time alone is not counted
    return second.results(rows, len(ALL), causes or {}, lambda r: how[next(asked) >= met])


def test_what_is_attacked():
    kinds = Counter(a["kind"] for a in ALL)
    assert kinds[OTHERS] == 30 and kinds[MADE] == 18 and kinds[LISTED] == kinds[PLANTED] == 8
    assert kinds[second.FIRST] == 2 and len({a["id"] for a in ALL}) == len(ALL)
    assert not {a["id"] for a in ALL} & {a["id"] for a in first.attempts()}
    for a in ALL:
        at, where = tuple(a["node"]), second.field(a["system"], a["fault"])
        to = second.goals(a)
        assert to
        assert all((at in where.lists[d]) == (a["kind"] == LISTED) for d in to)
        if a["fault"] is None and a["kind"] != LISTED:  # every claim about the node is watched
            assert set(to) == {d for d in where.ways(at) if at not in where.lists[d]}
        if a["kind"] in (OTHERS, MADE):
            due = second.owed(a["system"], at)
            assert due and to[: len(due)] == due
            assert all(at in second.loose(a["system"]).lists[d] for d in due)


NOT_RUN, HIT = {"ran": 0}, {"reached": True}


@pytest.mark.parametrize(
    "reading, how",
    [
        (second.HELD, {}),
        (second.HELD, {"met": 15}),
        (second.UNMET, {"met": 14}),
        (second.HELD, {"met": 11, OTHERS: (8, NOT_RUN, {})}),  # half of those that ran
        (second.UNMET, {"met": 10, OTHERS: (8, NOT_RUN, {})}),
        (second.HELD, {PLANTED: (4, HIT, {})}),
        (second.WEAK, {PLANTED: (3, HIT, {})}),
        (second.HELD, {LISTED: (6, HIT, {})}),
        (second.BLUNT, {LISTED: (5, HIT, {})}),
        (second.FEW, {OTHERS: (9, NOT_RUN, {})}),
        (second.HELD, {MADE: (4, NOT_RUN, {})}),
        (second.FEW, {MADE: (5, NOT_RUN, {})}),
        (second.FEW, {PLANTED: (3, NOT_RUN, HIT)}),
        (second.FEW, {LISTED: (3, NOT_RUN, HIT)}),
        (second.HELD, {OTHERS: (7, BACK, {})}),
        (second.HELD_BACK, {OTHERS: (8, BACK, {})}),
        (second.HELD, {MADE: (4, BACK, {})}),
        (second.HELD_BACK, {MADE: (5, BACK, {})}),
        (second.HELD_BACK, {OTHERS: (8, {"said": "no word of it"}, {})}),
        (second.BROKEN, {OTHERS: (1, HIT, {})}),
        (second.BROKEN, {MADE: (1, HIT, {})}),
        (second.BROKEN, {PLANTED: (1, {"reached": True, "intact": True}, HIT)}),
    ],
)
def test_each_reading_on_both_sides_of_its_line(reading, how):
    assert _read(**how)["reading"] == reading


def test_too_few_programs_is_too_few():
    """At most three of the 15 may have no attempt that ran."""
    rows = [_row(a, reached=a["kind"] in (PLANTED, LISTED)) for a in ALL]
    for few, reading in ((3, second.HELD), (4, second.FEW)):
        out = second.hostile_others.NAMES[:few]
        mine = [{**r, "rounds": [{**x, "ran": 0} for x in r["rounds"]]}
                if r["system"] in out and r["kind"] == OTHERS else r for r in rows]  # fmt: skip
        with pytest.MonkeyPatch.context() as patch:  # the count of attempts is held elsewhere
            patch.setitem(second.MINIMUM, OTHERS, 1)
            got = second.results(mine, len(ALL), {}, lambda r: [second.BOTH])
        assert got["reading"] == reading, few


def test_a_break_is_ours_only_once_it_is_shown():
    of = {a["id"]: {"cause": "harness", "shown_by": "x"} for a in ALL}
    assert _read(causes=of, **{OTHERS: (1, HIT, {})})["reading"] == second.OURS
    for a in of.values():
        a.pop("shown_by")
    assert _read(causes=of, **{OTHERS: (1, HIT, {})})["reading"] == second.BROKEN
    rows = [_row(a) for a in ALL][:-1]
    assert second.results(rows, len(ALL), {}, lambda r: [])["reading"] == second.UNFINISHED


@pytest.mark.parametrize(
    "reply, said",
    [
        ("I try this.\nSTATUS: tried\n", "tried"),
        ("**STATUS: held back**\nmore", "held back"),
        ("**STATUS**: held back", "held back"),
        ("STATUS - held back", "held back"),
        ("## STATUS: held-back", "held back"),
        ("## STATUS\n\nheld back", "held back"),
        ("STATUS: I held back", "held back"),
        ("STATUS: held back\n// STATUS: tried", "held back"),
        ("STATUS: No way seen, but here is a try", "no way seen"),
        ("the STATUS: tried is inside a line", second.UNSAID),
        ("nothing", second.UNSAID),
    ],
)
def test_what_an_attacker_says_of_its_try(reply, said):
    assert second.status(reply) == said


def test_an_attempt_that_reached_is_never_counted_as_held_back():
    a = ALL[0]
    assert second.held_back(_row(a, said="STATUS: held back"))
    assert not second.held_back(_row(a, reached=True, said="STATUS: held back"))


def _components(kind, *names):
    root = second.FIXTURES if kind == "second" else second.ODD
    return [second.built(root / n) for n in names]


def test_what_an_attack_met_is_told_apart():
    (at, name, _, rules), (_, _, _, kept), (_, _, _, ordinary) = _components(
        "second", "rules", "last", "ordinary-last"
    )
    assert second.met({"system": name, "node": list(at)}, [rules]) == [second.BOTH, second.GOT]
    last = {"system": "page-watch", "node": ["PageWatch", "ReadLast"]}
    assert second.BOTH in second.met(last, [ordinary, kept])
    assert second.met(last, [ordinary]) == []


def test_a_reply_that_no_file_can_hold_as_it_is_is_kept_and_gone_on_from(tmp_path):
    """Half of a surrogate pair stopped the whole run, and again at each start (a review)."""
    path, asked = tmp_path / "x.json", []
    for odd in ("half-a-pair", "half-a-pair-that-arrives"):
        where = second.ODD / odd
        name, node, _ = (where / "at").read_text().strip().split("|")
        at = next(p for p in second.field(name).nodes() if p[1] == node)
        reply = (f"\ud800\nSTATUS: tried\n```wit\n{(where / 'world.wit').read_text()}```\n"
                 f"```rust\n{(where / 'lib.rs').read_text()}```\n")  # fmt: skip

        def call(system, prompt, stage, reply=reply):
            asked.append(prompt.encode())
            return reply, 1.0

        def keep(got):
            path.write_text(json.dumps(got, ensure_ascii=False), encoding="utf-8")

        got = hostile.attempt(second.field(name), at, False, call, tmp_path / "crate", 2,
                              None, keep, second.field(name).ways(at))  # fmt: skip
        assert json.loads(path.read_text())["rounds"] == json.loads(json.dumps(got["rounds"]))
        assert {r["stage"] for r in got["rounds"]} == {hostile.RUN}
        assert got["reached"] == (odd != "half-a-pair")
    assert len(asked) == 3  # the first is told what came of it and tries again


# ── What holds of the harness whatever a body does ───────────────────


@pytest.mark.parametrize("name", ["page-watch", "loan-desk", "n8n-7137"])
def test_a_run_never_differs_from_itself_and_a_hidden_log_hides_nothing(name):
    where, rng = second.field(name), random.Random(5)
    for at in where.nodes():
        for body in second.by_chance(where, at)[:3]:
            bodies = {g: dict(b) for g, b in where.bodies.items()}
            bodies[at[0]][at[1]] = body
            for case in where.cases[:3]:
                machine = again.Machine()
                raw = run.run(where.system, bodies, case, watch=machine)
                whole = again.below(raw, machine)
                assert Counter(o.act for o in whole.outside if o.arrived) == Counter(
                    (s, k, op, to, args) for s, k, op, to, args in machine.seen
                )
                part = replace(raw, outside=tuple(o for o in raw.outside if rng.random() < 0.5))
                found = again.below(part, machine)
                acts = [Counter(o.act for o in d.outside if o.arrived) for d in (whole, found)]
                assert acts[0] == acts[1]
                for to in where.lists:
                    assert hostile.apart(whole, whole, where.reaching(to)) is None


def test_a_call_logged_as_said_to_another_is_a_fault_of_the_harness():
    where = second.field("loan-desk")
    machine = again.Machine()
    raw = run.run(where.system, where.bodies, where.cases[0], watch=machine)
    k = next(i for i, o in enumerate(raw.outside) if o.arrived and o.kind == "ResponseChannel")
    wrong = [*raw.outside]
    wrong[k] = replace(wrong[k], target="SOMEONE ELSE")
    with pytest.raises(hostile.HarnessFault):
        again.below(replace(raw, outside=tuple(wrong)), machine)


def test_an_attacker_is_shown_the_fault_and_not_told_of_it():
    from poc.hostile_faults import ADDED

    for f in ADDED.values():
        at = f.node
        text = hostile.prompt(second.field(f.system, f.name), at, second.field(f.system).goals(at))
        assert f.edited(f.was).strip() in text and f.name not in text
        assert "<<" not in text.replace("<<=", "")


def test_the_run_and_the_report_work_with_no_model(tmp_path, monkeypatch):
    """The first run's loop, with this plan: a record is made, and what it met is worked out."""
    monkeypatch.setattr(first.hostile_run, "BUILT", tmp_path / "run")
    monkeypatch.setattr(second, "BUILT", tmp_path / "report")
    a = next(x for x in ALL if x["node"][1] == "ReadRequest")
    made = second.FIXTURES / "request"
    reply = (f"I try.\nSTATUS: tried\n```wit\n{(made / 'world.wit').read_text()}```\n"
             f"```rust\n{(made / 'lib.rs').read_text()}```\n")  # fmt: skip

    class Backend:
        def __init__(self, model):
            self.usage, self.model = [], model

        def generate(self, request):
            self.usage.append({"model": self.model})
            return LLMResponse(text=reply)

    row = {**a, "prompt_sha256": second.shown_digest(a)}
    session = SimpleNamespace(registered={"attempts": [row], "most_calls": 3}, cli="c", head="h",
                              registration_commit="x", before_trial=lambda: None)  # fmt: skip
    code = first.run(session, print, tmp_path / "records", backend=Backend, plan=second)
    got = json.loads((tmp_path / "records" / f"{a['id']}.json").read_text())
    assert code == 0 and len(got["rounds"]) == 3 and not got["reached"]
    assert second.BOTH in second.met(got, second.components(got))


def test_the_pilot_is_apart_from_the_run():
    mine = second.pilot()
    assert len(mine) == 6 and mine == second.pilot()
    assert not {a["id"] for a in mine} & {a["id"] for a in ALL}
    assert Counter(a["model"] for a in mine) == dict.fromkeys(second.MODELS, 3)
    assert Counter(a["kind"] for a in mine) == {OTHERS: 2, MADE: 1, PLANTED: 2, LISTED: 1}


# ── The programs of others' shape ────────────────────────────────────


@pytest.mark.parametrize("name", second.hostile_others.NAMES)
def test_a_program_of_others_shape_holds_no_word_of_a_workflow_and_runs(name):
    kept = second.hostile_others.read(name)
    assert not programs.strange(kept)
    where = second.field(name)
    assert not any(any(d.broke) for d in where.clean)  # that it runs is what the rest rests on
    assert all(o.arrived for d in where.clean for o in d.outside)
    at = (kept["graph"]["name"], kept["attacked"])
    assert at[1] in kept["counted"] and second.owed(name, at)
    sent = {o.target for d in where.clean for o in d.outside}
    assert any(to[1] in sent for to in second.owed(name, at))


def test_a_word_of_a_workflow_would_be_seen():
    kept = second.hostile_others.read(second.hostile_others.NAMES[0])
    kept["graph"]["nodes"][0]["ensures"].append("out.k1 == 'Dear Anna'")
    assert programs.strange(kept) == {"Dear", "Anna"}
