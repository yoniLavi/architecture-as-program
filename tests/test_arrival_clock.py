"""Every clock in a run answers the time at which its input arrived, so that a node which takes
its time cannot choose what another node reads (say-which-code-to-read, task 5.6; design D13)."""

from __future__ import annotations

import json

import pytest

from poc import graph as graph_module
from poc import nodes, serve
from poc.demo import BENIGN, STORES
from poc.graph import assemble, load_graph_dict
from poc.handles import Clock, WallTime, World, arrived
from poc.llm import StubLLM
from poc.runtime import execute
from poc.values import CustomerRequest, HTTPRoute
from tests.test_poc_feed_triage import ROUTES, _config, serving

REPLY = "SendReply"


class Hands:
    """A clock that moves only when a node takes its time."""

    def __init__(self, at=100):
        self.at = at

    def __call__(self):
        return WallTime(self.at, 0)


def _with_a_clock(name="customer-support", node=REPLY):
    graph = load_graph_dict(name)
    graph |= {k: [*graph[k], "Clock"] for k in ("parameters", "capabilities")}
    held = next(n for n in graph["nodes"] if n["name"] == node)
    held["inputs"] = [*held["inputs"], "Clock"]
    return graph


def _bodies(hands, read, slow=50):
    def parse(message, llm):
        hands.at += slow
        return nodes.REGISTRY["ParseMessage"](message, llm)

    def reply(response, channel, clock):
        read.append(clock.now().seconds)
        hands.at += slow
        read.append(clock.now().seconds)
        return nodes.REGISTRY[REPLY](response, channel)

    return {"CustomerSupport": {"ParseMessage": parse, REPLY: reply}}


def _run(hands, read, **more):
    made = assemble(_with_a_clock(), backend=StubLLM(), stores=STORES, world=World(clock=hands))
    execute(made, CustomerRequest("user-session", BENIGN), bodies=_bodies(hands, read), **more)


def test_a_slow_node_does_not_move_the_clock_of_a_later_one():
    hands, read = Hands(), []
    _run(hands, read)
    assert hands.at == 200 and read == [100, 100]


def test_the_next_input_has_the_time_it_arrived_if_its_caller_gives_it():
    hands, read = Hands(), []
    _run(hands, read)
    _run(hands, read, at=WallTime(110, 0))  # it had waited while the first was slow
    _run(hands, read)
    assert read == [100, 100, 110, 110, 300, 300]


def test_a_graph_inside_a_graph_has_the_same_time(monkeypatch):
    hands, read = Hands(), []
    child = _with_a_clock()
    parent = _with_a_clock("support-platform", "CustomerSupport")
    monkeypatch.setattr(graph_module, "graphs_by_name", lambda: {
        "CustomerSupport": child, "SupportPlatform": parent})  # fmt: skip
    made = assemble(parent, backend=StubLLM(), stores=STORES, world=World(clock=hands))
    execute(made, HTTPRoute("/support", "user-session", BENIGN), bodies=_bodies(hands, read),
            graphs={"CustomerSupport": child})  # fmt: skip
    assert hands.at == 200 and read == [100, 100]


def test_a_clock_outside_a_run_still_goes_on():
    hands = Hands()
    clock = Clock(_source=hands)
    with arrived(WallTime(7, 0)):
        hands.at = 101
        assert clock.now().seconds == 7
    assert clock.now().seconds == 101
    with pytest.raises(RuntimeError), arrived(WallTime(7, 0)):
        raise RuntimeError
    assert clock.now().seconds == 101


def test_a_tick_that_is_slow_past_midnight_files_its_digest_under_the_day_it_was_due(tmp_path):
    midnight = 1_791_504_000  # 2026-10-09
    hands = Hands(midnight - 1)

    class Slow(StubLLM):
        def generate(self, request):
            hands.at = midnight + 60
            return super().generate(request)

    with serving(ROUTES) as server:
        config = _config(tmp_path, server)
        config.clock, config.backend = hands, Slow()
        record = serve.tick(config)
    assert hands.at > midnight and record.outcome == "ok"
    assert record.digest == "digests/2026-10-08.md"
    assert (config.var_dir / record.digest).exists()
    (run,) = (config.var_dir / "runs").iterdir()
    assert json.loads((run / "run.json").read_text())["started"] == "2026-10-08T23:59:59Z"


def test_when_the_next_tick_is_due():
    def due(now, interval=10):
        return serve._next(WallTime(100, 0), interval, WallTime(now, 0)).seconds

    assert (due(103), due(110), due(117)) == (110, 110, 110)  # however long the last one took
    assert (due(120), due(139)) == (120, 130)  # those an interval late or more are left out
    assert due(103, interval=0) == 103
    assert serve._wait(WallTime(110, 0), WallTime(103, 0), 10) == 7
    assert serve._wait(WallTime(110, 0), WallTime(117, 0), 10) == 0
    assert serve._wait(WallTime(500, 0), WallTime(103, 0), 10) == 10
