"""The four nodes whose confined components are shells around proved cores
(close-missing-obligations 4.4, 4.5): what they import, and that both tiers do the same."""

from __future__ import annotations

import random
import subprocess
import sys
from pathlib import Path

import pytest

from poc.contracts import ContractViolation
from poc.feed_nodes import MAX_PER_RUN, limit_batch
from poc.feed_values import FeedItem
from poc.graph import assemble, load_graph_dict
from poc.handles import EventEmitter, ResponseChannel
from poc.nodes import REGISTRY, ticket_number
from poc.runtime import _CONFINED, execute
from poc.sandbox import available
from poc.sandbox.interfaces import interfaces_for_node
from poc.sandbox.proved_nodes import PROVED_COMPONENTS, PROVED_SANDBOX_REGISTRY
from poc.values import (
    CustomerQuery,
    EscalationRequest,
    Intent,
    LLMError,
    PolicyViolation,
    Untrusted,
)

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not available(), reason="needs wasmtime (the `poc` group)")

ODD = ["", "a", "é", "\x00", "\x1c", "\n# x", "[l](u)", "\U0001f600", "\U0010ffff", "x" * 3000]

APOLOGY = "Sorry — something went wrong on our side, and we could not answer your message."


def _texts(seed: int, n: int = 40) -> list[str]:
    rng = random.Random(seed)
    return ODD + ["".join(rng.choices("ab \n\x1c\u2028é😀", k=rng.randrange(30))) for _ in range(n)]


@pytest.mark.parametrize("name", sorted(PROVED_COMPONENTS))
def test_the_component_imports_what_the_clause_derives(name):
    from poc.sandbox import capability_imports, ungranted_imports, wasi_imports

    stem, component = PROVED_COMPONENTS[name]
    graph = load_graph_dict(stem)
    node = next(n for n in graph["nodes"] if n["name"] == name)
    derived = interfaces_for_node(node, graph["capabilities"])
    assert sorted(capability_imports(component)) == sorted(derived)
    assert ungranted_imports(component, derived) == [] and wasi_imports(component) == []


def test_the_registries_hold_different_nodes():
    from poc.sandbox.feed_nodes import FEED_SANDBOX_REGISTRY
    from poc.sandbox.nodes import SANDBOX_REGISTRY

    assert not set(PROVED_SANDBOX_REGISTRY) & (set(SANDBOX_REGISTRY) | set(FEED_SANDBOX_REGISTRY))
    assert set(PROVED_SANDBOX_REGISTRY) <= set(_CONFINED)


@pytest.mark.parametrize(
    ("name", "value"), [("HandleLLMError", LLMError), ("NotifyUser", PolicyViolation)]
)
def test_both_tiers_send_the_same_message(name, value):
    for text in _texts(1):
        sent = []
        for registry in (REGISTRY, _CONFINED):
            channel = ResponseChannel("s-1")
            answer = registry[name](value(text), channel)
            sent.append((channel.sent, answer))
        assert sent[0] == sent[1] and len(sent[0][0]) == 1
        said = sent[0][0][0]
        # The customer is told the reason for a refusal, and never an error's own text.
        assert said.endswith(text) if name == "NotifyUser" else said == APOLOGY


def test_both_tiers_raise_the_same_ticket():
    for question, reason in zip(_texts(2), _texts(3), strict=True):
        request = EscalationRequest(CustomerQuery(Intent.UNKNOWN, ("e",), question), reason)
        raised = []
        for registry in (REGISTRY, _CONFINED):
            queue = EventEmitter("support-queue")
            ticket = registry["EscalateToHuman"](request, queue)
            raised.append((queue.emitted, ticket))
        assert raised[0] == raised[1]
        assert raised[0][0] == [f"{raised[0][1].ticket_id}: {reason}"]


def test_a_ticket_is_the_same_in_two_processes():
    ask = "from poc.nodes import ticket_number as t; print(t('Where is my refund?'))"
    said = {
        subprocess.run([sys.executable, "-c", ask], cwd=ROOT, capture_output=True, text=True,
                       env={"PYTHONPATH": f"{ROOT}:{ROOT}/scripts", "PYTHONHASHSEED": seed},
                       check=True).stdout
        for seed in ("1", "2")
    }  # fmt: skip
    assert said == {f"{ticket_number('Where is my refund?')}\n"}


def test_a_customer_is_not_shown_an_errors_own_text():
    channel = ResponseChannel("s-1")
    REGISTRY["HandleLLMError"](LLMError("KeyError at db.internal:5432"), channel)
    assert channel.sent == [APOLOGY]


def _batch(rng: random.Random, n: int) -> tuple[Untrusted[FeedItem], ...]:
    feeds = rng.randrange(1, 7)
    return tuple(
        Untrusted(FeedItem(id=f"{i % 9}", feed=f"f{rng.randrange(feeds)}", title=f"t{i}", link="",
                           published="", text="é"))
        for i in range(n)
    )  # fmt: skip


def test_both_tiers_take_the_same_items_in_the_same_order():
    rng = random.Random(4)
    sizes = [0, 1, 19, 20, 21, 80] + [rng.randrange(60) for _ in range(150)]
    for n in sizes:
        items = _batch(rng, n)
        taken = limit_batch(items)
        assert _CONFINED["LimitBatch"](items) == taken
        assert len(taken) == min(n, MAX_PER_RUN)  # what the proof does not say


@pytest.mark.parametrize("confined", [False, True])
def test_the_length_of_a_bare_list_is_checked_on_both_tiers(confined):
    """`len(out)` is of the list a node returns, whichever tier it ran on (task 2.3)."""

    def graph(bound: int) -> dict:
        item = "List<Untrusted<FeedItem>>"
        return {
            "name": "G", "parameters": [item], "capabilities": [], "data_edges": [],
            "nodes": [{"name": "LimitBatch", "inputs": [item], "output": item,
                       "requires": ["len(in0) <= 30"], "ensures": [f"len(out) <= {bound}"]}],
        }  # fmt: skip

    items = _batch(random.Random(5), 30)
    where = ("LimitBatch",) if confined else ()
    done = execute(assemble(graph(20), sandbox=where), items)
    assert done.tiers["LimitBatch"] == ("sandbox" if confined else "host")
    assert len(done.terminals["LimitBatch"]) == 20
    with pytest.raises(ContractViolation, match="blame: implementation"):
        execute(assemble(graph(19), sandbox=where), items)
    with pytest.raises(ContractViolation, match="blame: caller"):
        execute(assemble(graph(20), sandbox=where), (*items, items[0]))
