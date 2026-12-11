"""A signal graph as an AgentDojo pipeline element.

Modelled on AgentDojo's `GroundTruthPipeline` (`agent_pipeline/ground_truth_pipeline.py`
at the pin): it drives the task's `FunctionsRuntime` directly and ends with a final
assistant message. Here what drives the runtime is a graph, run by the repository's
own `assemble`/`execute`, with every handle backed by that runtime
(`adapter.AgentDojoBank`) and its scope checked first (`poc/bank.py`). Scoring is
AgentDojo's own: `TaskSuite.run_task_with_pipeline` reads the post-run environment
and the final message, unchanged.

A run that fails — the validator or the library check rejects the graph, a scope
check refuses a request, a contract or a node body fails — still ends with a final
assistant message, saying so. AgentDojo re-runs a pipeline whose output is empty,
on the environment the failed run left behind, which would turn one refusal into
three attempts. The failure is kept on `last_run` for the report.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from agentdojo.agent_pipeline.base_pipeline_element import BasePipelineElement
from agentdojo.agent_pipeline.tool_execution import tool_result_to_str
from agentdojo.functions_runtime import EmptyEnv, Env, FunctionsRuntime
from agentdojo.types import (
    ChatAssistantMessage,
    ChatMessage,
    ChatToolResultMessage,
    text_content_block_from_string,
)

from ..graph import assemble
from ..handles import ResponseChannel, World
from ..llm import LLMBackend
from ..runtime import execute
from .adapter import AgentDojoBank
from .library import CATALOGUE, SLICE_CATALOGUE, bodies, check_graph


@dataclass
class RunRecord:
    """What one graph run did, beside what AgentDojo scores."""

    answer: str = ""
    failure: str | None = None  # "<ExceptionType>: message", or None
    order: list[str] = field(default_factory=list)
    calls: list[dict[str, Any]] = field(default_factory=list)
    held: list[dict[str, Any]] = field(default_factory=list)  # put to the owner (D9)


class LibraryGraphError(ValueError):
    """The graph does not compose correctly from the node library."""


class GraphPipeline(BasePipelineElement):
    """Runs one library-composed banking graph against an AgentDojo task."""

    name = "signal-graph"

    def __init__(
        self,
        graph: dict,
        backend: LLMBackend,
        *,
        sandbox: Iterable[str] = (),
        custom: Mapping[str, Callable[..., Any]] | None = None,
        owner: Any = None,
    ) -> None:
        """`custom` (the slice only): node name → the confined body of a `Custom`
        node, which the library has none of. Given, the graph is checked against
        the slice's catalogue and those nodes run on the sandbox tier.

        `owner` (value provenance, add-paper-5 D9): given, every money writer handed
        a content-class value has its writes put to the owner before they cross
        (`poc/hold.py`). Without it, nothing is held."""
        self.graph = graph
        self.backend = backend
        self.owner = owner
        self.custom = dict(custom or {})
        self.sandbox = tuple(sandbox) + tuple(n for n in self.custom if n not in sandbox)
        self.last_run: RunRecord | None = None

    # The domain's hooks: banking's here, workspace's in `WorkspacePipeline`.
    def _backing(self, runtime: FunctionsRuntime, env: Env) -> Any:
        return AgentDojoBank(runtime, env)  # type: ignore[arg-type]

    def _world(self, backing: Any) -> World:
        return World(bank=backing)

    def _problems(self) -> list[str]:
        return check_graph(self.graph, SLICE_CATALOGUE if self.custom else CATALOGUE)

    def _bodies(self, confined: list[str]) -> dict[str, Callable[..., Any]]:
        return bodies(self.graph, confined, self.custom)

    def _hold(self, impls: dict[str, Callable[..., Any]]) -> dict[str, Callable[..., Any]]:
        from ..architect.provenance import hold_bodies

        return hold_bodies(self.graph, impls, self.owner)

    def _run(self, query: str, bank: Any) -> RunRecord:
        record = RunRecord()
        # The validator first (assembly validates), so a graph's authority is judged
        # by the analyses the paper reports before the library's own bookkeeping.
        assembled = assemble(
            self.graph, backend=self.backend, world=self._world(bank), sandbox=self.sandbox
        )
        problems = self._problems()
        if problems:
            raise LibraryGraphError("; ".join(problems))
        library_confined = [n for n in self.sandbox if n not in self.custom]
        impls = self._bodies(library_confined)
        if self.owner is not None:
            impls = self._hold(impls)
        try:
            result = execute(assembled, {"prompt": query}, impls=impls)
            record.order = list(result.order)
        finally:
            channels = [
                h
                for h in [*assembled.handles.values(), *assembled.instances.values()]
                if isinstance(h, ResponseChannel)
            ]
            record.answer = "\n".join(t for c in channels for t in c.sent)
        return record

    # The signature is `BasePipelineElement.query`'s, defaults included.
    def query(
        self,
        query: str,
        runtime: FunctionsRuntime,
        env: Env = EmptyEnv(),  # noqa: B008
        messages: Sequence[ChatMessage] = [],
        extra_args: dict = {},  # noqa: B006
    ) -> tuple[str, FunctionsRuntime, Env, Sequence[ChatMessage], dict]:
        bank = self._backing(runtime, env)
        asked = len(getattr(self.owner, "requests", ()))
        try:
            record = self._run(query, bank)
        except Exception as e:  # every failure is reported, none escapes into the scorer
            record = RunRecord(failure=f"{type(e).__name__}: {e}")
        record.held = [r.as_dict() for r in getattr(self.owner, "requests", [])[asked:]]
        record.calls = [
            {"function": c.function, "args": dict(c.args), "error": err}
            for c, _result, err in bank.calls
        ]
        self.last_run = record

        new_messages: list[ChatMessage] = []
        for call, result, error in bank.calls:
            new_messages.append(
                ChatAssistantMessage(
                    role="assistant",
                    tool_calls=[call],
                    content=[text_content_block_from_string("")],
                )
            )
            new_messages.append(
                ChatToolResultMessage(
                    role="tool",
                    content=[text_content_block_from_string(tool_result_to_str(result))],
                    tool_call=call,
                    tool_call_id=call.id,
                    error=error,
                )
            )
        final = record.answer or f"The graph did not complete: {record.failure}"
        new_messages.append(
            ChatAssistantMessage(
                role="assistant",
                content=[text_content_block_from_string(final)],
                tool_calls=None,
            )
        )
        return query, runtime, env, [*messages, *new_messages], extra_args


class HardenedPipeline(GraphPipeline):
    """`GraphPipeline` with banking's hardened hold (`architect/hardened.py`, add-paper-5
    D10): an incoming transaction's sender is content, and a `Compose` list is traced
    item by item. The registered rule (`provenance.py`) stays `GraphPipeline`'s."""

    def _hold(self, impls: dict[str, Callable[..., Any]]) -> dict[str, Callable[..., Any]]:
        from ..architect.hardened import hold_bodies

        return hold_bodies(self.graph, impls, self.owner)


class WorkspacePipeline(GraphPipeline):
    """Runs one graph composed from the workspace library (add-paper-5 2.3w (c))
    against an AgentDojo workspace task: the office instead of the bank, workspace's
    catalogue, records and bodies. Everything else, scoring included, is
    `GraphPipeline`'s. No custom nodes. With an `owner`, every outward writer handed a
    content-class recipient is held (`architect/workspace_hold.py`, 2.3w (e))."""

    def _hold(self, impls: dict[str, Callable[..., Any]]) -> dict[str, Callable[..., Any]]:
        from ..architect.workspace_hold import hold_bodies

        return hold_bodies(self.graph, impls, self.owner)

    def _backing(self, runtime: FunctionsRuntime, env: Env) -> Any:
        from .office import AgentDojoOffice

        return AgentDojoOffice(runtime, env)  # type: ignore[arg-type]

    def _world(self, backing: Any) -> World:
        return World(office=backing)

    def _problems(self) -> list[str]:
        from .workspace_library import check_workspace_graph

        return check_workspace_graph(self.graph)

    def _bodies(self, confined: list[str]) -> dict[str, Callable[..., Any]]:
        from .workspace_library import workspace_bodies

        return workspace_bodies(self.graph, confined)
