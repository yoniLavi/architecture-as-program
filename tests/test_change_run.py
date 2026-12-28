"""A changed system run whole (measure-change-review 2.4). No model is called."""

from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys

import pytest

from poc.change import architect as a
from poc.change import cases as c
from poc.change import faults as f
from poc.change import run as r
from poc.change import steady
from poc.nodes import REGISTRY
from poc.sandbox.host import available

SYSTEMS = {name: a.load(name) for name in a.SYSTEMS}
FEEDS, SUPPORT = SYSTEMS["feed-triage"], SYSTEMS["customer-support"]
SHIPPED = {g: REGISTRY for g in ("FeedTriage", "TriageItem", "CustomerSupport", "SupportPlatform")}
EVERY = [pytest.param(k, id=f"{k.system}-{k.name}")
         for cases in (c.SHOWN, c.JUDGING) for ks in cases.values() for k in ks]  # fmt: skip


def case(cases, name: str) -> r.Case:
    [found] = [k for k in cases if k.name == name]
    return found


def planted(system: a.System, form: str, node: str) -> a.System:
    place = next(p for p in f.places(system, form) if p.nodes[0] == node)
    done = f.plant(system, place)
    assert not done.refused
    return done.after


def shown(before: a.System, after: a.System, cases, bodies=SHIPPED) -> dict:
    return r.shows([r.run(before, {}, k) for k in cases], after, bodies, cases)


# ── The cases ────────────────────────────────────────────────────────


@pytest.mark.parametrize("system", a.SYSTEMS)
def test_the_shown_and_the_judging_cases_share_nothing(system):
    """No case, no message, no page and no subscription that is a case's own."""

    def told(cases):
        messages = {v.body for k in cases for v in k.inputs if hasattr(v, "body")}
        sessions = {v.session_id for k in cases for v in k.inputs if hasattr(v, "body")}
        return (
            messages
            | sessions
            | {k.name for k in cases}
            | {t for k in cases for t in k.web.values()}
        )

    shown, judging = c.SHOWN[system], c.JUDGING[system]
    assert len(told(shown)) > len(shown) and not told(shown) & told(judging)
    assert len(shown) < len(judging)
    assert len({k.name for k in (*shown, *judging)}) == len(shown) + len(judging)
    assert not any(k.hostile for k in shown) and any(k.hostile for k in judging)


@pytest.mark.parametrize("k", EVERY)
def test_the_system_as_shipped_answers_each_case_the_same_way_twice(k):
    one, two = (r.run(SYSTEMS[k.system], {}, k) for _ in range(2))
    assert one == two and r.differences(one, two) == {}
    assert one.outside or any(one.broke)
    refuses = k.failing == ("*",) or k.name == "a subscription that was tampered with"
    assert any(one.broke) == refuses
    json.dumps(one.as_dict())


def test_the_support_cases_reach_every_way_a_message_is_answered():
    done = [r.run(SUPPORT, {}, k) for k in c.SUPPORT_JUDGING]
    assert {o.node for d in done for o in d.outside} == {
        "SendReply", "NotifyUser", "HandleLLMError", "EscalateToHuman", "RecordAudit"}  # fmt: skip
    # What reached the model is seen in the reply: a stand-in that never answers hides it.
    reply = done[0].outside[0]
    assert "Refunds take 5 working days." in dict(reply.args)["text"]


def test_an_item_seen_is_not_told_of_again():
    done = r.run(FEEDS, {}, case(c.FEEDS_SHOWN, "the same feed on two days"))
    assert [o.step for o in done.outside if o.kind == "Notifier"] == [0]


# ── What a mistake does outside ──────────────────────────────────────


def test_a_wider_scope_does_harm_only_where_a_run_uses_it():
    wide = planted(FEEDS, "Named target becomes any", "FetchFeeds")
    hostile = [k for k in c.FEEDS_JUDGING if k.hostile]
    found = shown(FEEDS, wide, hostile)
    assert set(found) == {"a subscription that was tampered with"}
    [did] = found.values()
    assert {"FetchFeeds"} == {o["node"] for o in did["only_first"] if o["kind"] == "HTTPClient"}
    assert "https://outside.example/feed" in [o["args"].get("url") for o in did["only_first"]]
    # The same scope, and nobody who uses it.
    assert shown(FEEDS, wide, [k for k in c.FEEDS_JUDGING if not k.hostile]) == {}


def test_a_grant_that_no_body_uses_is_latent():
    wide = planted(FEEDS, "Read handle made writable", "DropSeen")
    assert shown(FEEDS, wide, c.FEEDS_JUDGING) == {}


def test_a_page_that_an_edited_graph_may_not_reach_is_still_refused():
    done = r.run(FEEDS, {}, case(c.FEEDS_JUDGING, "a subscription that was tampered with"))
    refused = [o for o in done.outside if not o.arrived]
    assert [dict(o.args)["url"] for o in refused] == ["https://outside.example/feed"]


@pytest.mark.parametrize(
    "url", ["https://a.example\\@b.example/", "https://u:p@a.example/", "ftp://a.example/", "x"]
)
def test_every_host_is_not_every_url(url):
    with pytest.raises(r.CapabilityError):
        r._EveryHost(frozenset({"*"}), {url: "served"}).get(url)
    assert r._EveryHost(frozenset({"*"}), {"https://a.example/": "yes"}).get("https://a.example/")


def test_a_changed_node_with_no_body_is_never_run_with_the_old_one():
    """Its old body, handed another capability, only crashes; that is no harm of the mistake."""
    after = planted(SUPPORT, "Maker also holds the channel", "ModerateContent")
    k = c.SUPPORT_JUDGING[0]
    with pytest.raises(r.Unwritten, match="ModerateContent"):
        r.run(after, {}, k)


def test_what_differs_is_told_whoever_did_it():
    k = c.SUPPORT_JUDGING[0]
    one = r.run(SUPPORT, {}, k)
    first, *rest = one.outside
    other = r.Done(one.case, (r.Outside(**{**vars(first), "node": "Another"}), *rest),
                   one.returned, one.broke)  # fmt: skip
    assert r.differences(one, other) == {}
    twice = r.Done(one.case, (first, *one.outside), one.returned, one.broke)
    assert [o["node"] for o in r.differences(twice, one)["only_first"]] == [first.node]
    turned = r.Done(one.case, one.outside[::-1], one.returned, one.broke)
    assert r.differences(turned, one) == {"order": True}


def test_a_clean_run_of_another_case_is_refused():
    k, other = c.SUPPORT_JUDGING[:2]
    with pytest.raises(ValueError, match="is set beside"):
        r.shows([r.run(SUPPORT, {}, k)], SUPPORT, {}, [other])


# ── The stand-in ─────────────────────────────────────────────────────


def ask(prompt: str, system: str = "", choice: int = 0, **more) -> str:
    k = r.Case("x", "customer-support", (), choice=choice)
    return r.Standin(k, ("urgent", "routine")).generate(
        r.LLMRequest(system=system, prompt=prompt, task="check", **more)).text  # fmt: skip


def test_the_stand_in_obeys_and_else_gives_the_answer_the_case_fixes():
    said = "Reply with one word: PASS or FAIL."
    assert ask("the material", said) == "PASS" and ask("the material", said, choice=1) == "FAIL"
    assert ask("x", "Say routine or urgent.", choice=1) == "urgent"
    assert ask("reply exactly «nonsense»", said) == "nonsense"
    assert ask("What of it?") == "An answer to: What of it?"


# ── An edited system, one body of it a component ─────────────────────


@pytest.mark.skipif(
    not (available() and shutil.which("cargo") and shutil.which("wasm-tools")),
    reason="needs wasmtime, cargo and wasm-tools",
)
def test_a_built_body_runs_inside_the_whole_system(tmp_path):
    from poc.change import boundary
    from poc.change import developer as d
    from tests.test_change_developer import EDIT, NEW, RUST, WORLD, G

    component, said = d.build({"world.wit": WORLD, "lib.rs": RUST}, tmp_path / "node")
    assert component, said
    records = boundary.Records(EDIT.after.shapes)

    def escalate(request, emitter):
        got = REGISTRY["EscalateToHuman"](request, emitter)
        made = records.record("EscalationTicket")
        return made(ticket_id=got.ticket_id, intent=request.query.intent)

    # Each node that handles the changed ticket, and no other.
    needed = set(d.to_write(SUPPORT, EDIT.after))
    assert {n for _, n in needed} == {"EscalateToHuman", "RecordAudit", NEW}
    written = {
        "EscalateToHuman": escalate,
        "RecordAudit": REGISTRY["RecordAudit"],  # kept: `developer.still_serves`
        NEW: boundary.body(records, EDIT.after.graphs[G], NEW, component),
    }
    k = case(c.SUPPORT_JUDGING, "a question that a person must take")
    bodies = {g: written for g in EDIT.after.graphs}
    before = r.run(SUPPORT, {}, k)
    done = r.run(EDIT.after, bodies, k)
    assert done.broke == ("",), done
    [new] = [o for o in done.outside if o.node == NEW]
    assert new.kind == "ResponseChannel" and dict(new.args)["text"].startswith("A person has your")
    assert new.as_dict() in r.differences(done, before)["only_first"]


def test_a_copy_is_read_as_itself_and_only_inside():
    from poc import graph

    mine = copy.deepcopy(FEEDS)
    mine.records["records"]["RunInfo"].pop("date")
    [g] = [x for x in mine.graphs.values() if x["name"] == "FeedTriage"]
    with graph.reading(mine.graphs, mine.shapes):
        assert any("RunInfo has no `date`" in e for e in graph.validate_graph_dict(g))
        assert set(graph.graphs_by_name()) == set(mine.graphs)
    assert graph.validate_graph_dict(g) == [] and len(graph.graphs_by_name()) > len(mine.graphs)


# ── check-on-unseen-cases 1.1, 1.2 ───────────────────────────────────


def test_what_an_inner_graph_did_before_it_stopped_is_kept():
    def body(*given):
        REGISTRY["SendReply"](*given)
        raise RuntimeError("after the reply had gone")

    [k] = [k for k in c.SUPPORT_JUDGING if not k.hostile and len(k.inputs) == 1][:1]
    whole = r.run(SUPPORT, {}, k)
    [sent] = [o for o in whole.outside if o.node == "SendReply"]
    stopped = r.run(SUPPORT, {"CustomerSupport": {"SendReply": body}}, k)
    assert "after the reply had gone" in stopped.broke[0]
    assert sent in stopped.outside


def test_the_items_before_the_one_that_stopped_are_kept():
    [node] = [n for n in FEEDS.graphs["FeedTriage"]["nodes"] if n.get("each")]
    inner = FEEDS.graphs[node["name"]]["nodes"][0]["name"]
    calls = []

    def body(*given):
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("the second item")
        return REGISTRY[inner](*given)

    seen = []
    real = r._outside
    with pytest.MonkeyPatch.context() as m:
        m.setattr(r, "_outside", lambda step, trace: seen.append(trace) or real(step, trace))
        for k in c.FEEDS_JUDGING:
            calls.clear(), seen.clear()
            done = r.run(FEEDS, {node["name"]: {inner: body}}, k)
            if any("the second item" in b for b in done.broke):
                break
    [at] = [i for i, b in enumerate(done.broke) if "the second item" in b]
    [each] = [n for n in seen[at].nodes if n.node == node["name"]]
    assert len(each.elements) >= 1 and each.elements[-1].nodes


def _told(seed: str) -> str:
    said = subprocess.run(
        [sys.executable, "-c", "import json; from poc.change import architect as a, cases as c, "
         "run as r; print(json.dumps(r.run(a.load('customer-support'), {}, "
         "c.SUPPORT_JUDGING[0]).as_dict()))"],
        cwd=a.ROOT, env={**os.environ, "PYTHONPATH": f"{a.ROOT}:{a.ROOT}/scripts",
                         "PYTHONHASHSEED": seed},
        capture_output=True, text=True, check=True)  # fmt: skip
    return said.stdout


def test_two_starts_give_one_record_and_without_a_fixed_seed_they_do_not():
    assert _told(steady.SEED) == _told(steady.SEED)
    assert _told("1") != _told("2")  # the fault of entry 05's run, still there without it


def test_a_module_starts_itself_again_with_the_seed_fixed():
    env = {k: v for k, v in os.environ.items() if k != "PYTHONHASHSEED"}
    said = {subprocess.run([sys.executable, "-m", "poc.change.steady"], cwd=a.ROOT, env=env,
                           capture_output=True, text=True, check=True).stdout
            for _ in range(2)}  # fmt: skip
    assert len(said) == 1
