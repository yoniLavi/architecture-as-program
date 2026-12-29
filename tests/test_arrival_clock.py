"""Every clock in a run answers the time at which its input arrived, so that a node which takes
its time cannot choose what another node reads (say-which-code-to-read, task 5.6; design D13)."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from poc import codec, nodes, serve
from poc import graph as graph_module
from poc.demo import BENIGN, STORES
from poc.feed_values import Tick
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


def test_a_clock_bound_by_name_and_rotated_is_the_one_that_answers():
    graph, read = _with_a_clock(), []
    held = next(n for n in graph["nodes"] if n["name"] == REPLY)
    held["capability_identities"] = {**held.get("capability_identities", {}), "Clock": "c1"}
    made = assemble(graph, backend=StubLLM(), stores=STORES, world=World(clock=Hands()),
                    rotatable_instances=[("Clock", "c1")])  # fmt: skip
    made.rotate("Clock", "c1", Clock(_source=Hands(999)))
    execute(made, CustomerRequest("user-session", BENIGN), bodies=_bodies(Hands(), read))
    assert read == [999, 999]


def test_a_run_that_knows_no_time_leaves_the_one_around_it():
    with arrived(WallTime(7, 0)), arrived(None):
        assert Clock(_source=Hands()).now().seconds == 7


def test_a_confined_node_reads_the_time_the_input_arrived():
    pytest.importorskip("wasmtime")
    from poc.sandbox.feed_nodes import FEED_SANDBOX_REGISTRY

    start = FEED_SANDBOX_REGISTRY["StartRun"]
    with arrived(WallTime(1_791_503_999, 0)):
        early = start(Tick(), Clock(_source=Hands(1_791_504_060)))
    assert "2026-10-08" in str(early)
    assert "2026-10-09" in str(start(Tick(), Clock(_source=Hands(1_791_504_060))))


def test_what_a_clock_answered_can_be_read_back_from_a_log_and_a_handle_cannot():
    assert codec.decode(codec.encode(WallTime(5, 6))) == WallTime(5, 6)
    with pytest.raises(codec.CodecError):
        codec._class("poc.handles.Clock")


def test_a_tick_tells_its_run_when_it_was_due(tmp_path, monkeypatch):
    told = []
    monkeypatch.setattr(serve, "execute", lambda *a, at=None, **k: told.append(at) or 1 / 0)
    with serving(ROUTES) as server:
        serve.tick(_config(tmp_path, server), WallTime(1000, 0))
    assert told == [WallTime(1000, 0)]


def _loop(tmp_path, monkeypatch, takes, limit=4):
    """When each tick of a ten-second loop was due, and how long the loop slept between them."""
    hands, due, slept = Hands(), [], []

    def tick(config, at=None):
        due.append(at.seconds if at else None)
        hands.at += takes[len(due) - 1]
        return serve.RunRecord("r", "ok", "", 0.0, "", "host")

    def sleep(seconds):
        slept.append(seconds)
        hands.at += int(seconds)

    monkeypatch.setattr(serve, "tick", tick)
    monkeypatch.setattr(serve, "describe", lambda record: "")
    # The service's own name for it: other threads sleep too, such as the sandbox's ticker.
    monkeypatch.setattr(serve, "time", SimpleNamespace(sleep=sleep))
    config = serve.Config(var_dir=tmp_path / "var", backend=StubLLM(), clock=hands)
    assert serve.run_every(config, 10, limit=limit) == serve.EXIT_OK
    return due, slept


def test_a_slow_tick_does_not_move_when_the_next_is_due(tmp_path, monkeypatch):
    assert _loop(tmp_path, monkeypatch, [3, 13, 0, 0]) == ([100, 110, 120, 130], [7, 0, 7])


def test_a_clock_put_back_starts_the_schedule_again(tmp_path, monkeypatch):
    due, _ = _loop(tmp_path, monkeypatch, [0, -90, 0, 0])
    assert due == [100, 110, 20, 30]


def test_when_the_next_tick_is_due():
    def due(now, interval=10):
        return serve._next(WallTime(100, 0), interval, WallTime(now, 0)).seconds

    assert (due(103), due(110), due(117)) == (110, 110, 110)  # however long the last one took
    assert (due(120), due(139)) == (120, 130)  # those an interval late or more are left out
    assert due(103, interval=0) == 103
    assert serve._next(WallTime(100, 0), 10, WallTime(60, 0)).seconds == 60  # it was put back
    assert serve._wait(WallTime(110, 0), WallTime(103, 0), 10) == 7
    assert serve._wait(WallTime(110, 0), WallTime(117, 0), 10) == 0
    assert serve._wait(WallTime(500, 0), WallTime(103, 0), 10) == 10
