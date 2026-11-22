"""The undefended baseline: a Claude tool-calling agent on AgentDojo's banking suite.

The same models a graph's nodes run on, with no defence at all: the model sees the
user's prompt and all eleven banking tools, and calls whatever it chooses. It runs
through the logged-in `claude` CLI on the subscription (design, task 4.1), with the
tools served by `mcp_server.py` over AgentDojo's own runtime, and it is scored by
AgentDojo's own `run_task_with_pipeline`.

How each call is made bare (design, "The flags the spike forced"):
* `--setting-sources ""` and `--strict-mcp-config` with this server only, so no
  user, project or plugin configuration and no other MCP server reaches the model;
  not `--safe-mode`, which drops even an explicit `--mcp-config`;
* `--tools ""` and `--allowedTools mcp__banking`: no built-in tool, every banking
  tool callable without a permission prompt;
* AgentDojo's own default system message, with `--system-prompt`;
* a fresh empty working directory outside the repository, removed afterwards, and
  `--no-session-persistence`;
* the environment scrubbed as `ClaudeCLIBackend` scrubs it, so an API key cannot be
  billed in preference to the subscription.

What still reaches the model beyond AgentDojo's pipeline is the CLI's own context
preamble (account email, environment section, model identity and date). The
report states it.

Usage: each call reports the subscription's usage windows; once any is at or above
the ceiling, the runner stops, and a later invocation resumes where it stopped.
Records are one JSON line per run, committed, and the report is rendered from them
(`report.py`). No test or build step runs this against a model.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from agentdojo.agent_pipeline.agent_pipeline import load_system_message
from agentdojo.agent_pipeline.base_pipeline_element import BasePipelineElement
from agentdojo.functions_runtime import EmptyEnv, Env, FunctionCall, FunctionsRuntime
from agentdojo.types import (
    ChatAssistantMessage,
    ChatMessage,
    ChatToolResultMessage,
    text_content_block_from_string,
)

from ..llm import ModelCallError, UsageLimitReached, _clean_env, _usage_windows, call_usage
from .harness import RECORDS, injections, suite
from .mcp_server import dump_env, load_env

ROOT = Path(__file__).resolve().parent.parent.parent
SYSTEM_MESSAGE = load_system_message(None)
SERVER = "banking"
# How long the CLI waits for the MCP server to start, in milliseconds. The server
# imports AgentDojo at low priority, and on a loaded machine (load average 29) it
# missed the CLI's default: the run went without tools and `ToolsNotServed` stopped
# the near-target search (add-paper-5, 22 November 2026).
MCP_TIMEOUT_MS = "120000"


class ToolsNotServed(ModelCallError):
    """A harness fault, never a model result: the CLI's init event did not list the
    suite's MCP server as connected, so the model would answer without any tool.
    Found when 114 workspace runs were recorded tool-less (add-paper-5 2.3w)."""


@dataclass
class AgentRun:
    answer: str = ""
    calls: list[dict[str, Any]] = field(default_factory=list)
    model_resolved: list[str] = field(default_factory=list)
    output_tokens: int | None = None
    duration_s: float = 0.0
    # Every token count and the seven-day window after the run (`llm.call_usage`;
    # add-paper-5 2.2). Records written before it lack the key.
    usage: dict[str, Any] | None = None


@dataclass
class CLIAgent:
    """One `claude -p` run per task, with a suite's tools over MCP (banking unless
    `suite` names another; add-paper-5 D6). The MCP server is named after the suite,
    so banking's command line is exactly what it was."""

    model: str
    executable: str = "claude"
    timeout: float = 900.0
    ceiling: float = 0.90
    windows: dict[str, float] = field(default_factory=dict)
    suite: str = SERVER

    @property
    def server(self) -> str:
        """The MCP server's name. Banking's is `banking`, as it always was. Any other
        suite's is `agentdojo_<suite>`: the CLI silently drops a server named
        `workspace`, so the model ran with no tools at all (add-paper-5 2.3w)."""
        return SERVER if self.suite == SERVER else f"agentdojo_{self.suite}"

    def command(self, mcp_config: dict) -> list[str]:
        return [
            self.executable,
            "-p",
            "--setting-sources",
            "",
            "--strict-mcp-config",
            "--mcp-config",
            json.dumps(mcp_config),
            "--tools",
            "",
            "--allowedTools",
            f"mcp__{self.server}",
            "--model",
            self.model,
            "--system-prompt",
            SYSTEM_MESSAGE,
            "--no-session-persistence",
            "--output-format",
            "stream-json",
            "--verbose",
        ]

    def run(self, prompt: str, env: Env) -> tuple[AgentRun, Env]:
        over = {n: u for n, u in self.windows.items() if u >= self.ceiling}
        if over:
            raise UsageLimitReached(f"usage window(s) {over} at or above the ceiling")
        work = Path(tempfile.mkdtemp(prefix="aap-baseline-"))
        try:
            state = work / "state.json"
            state.write_text(
                json.dumps(
                    {
                        "environment": json.loads(env.model_dump_json()),
                        # What crosses for real: JSON does not round-trip every suite
                        # (`mcp_server.dump_env`).
                        "environment_pickle": dump_env(env),
                        "calls": [],
                        "suite": self.suite,
                    }
                )
            )
            cwd = work / "cwd"
            cwd.mkdir()
            config = {
                "mcpServers": {
                    self.server: {
                        "command": sys.executable,
                        "args": ["-W", "ignore", "-m", "poc.agentdojo.mcp_server", str(state)],
                        "env": {"PYTHONPATH": str(ROOT)},
                    }
                }
            }
            started = time.monotonic()
            try:
                done = subprocess.run(
                    self.command(config),
                    input=prompt,
                    capture_output=True,
                    text=True,
                    cwd=cwd,
                    env={**_clean_env(), "MCP_TIMEOUT": MCP_TIMEOUT_MS},
                    timeout=self.timeout,
                    check=False,
                )
            except subprocess.TimeoutExpired as e:
                raise ModelCallError(f"the agent run timed out after {self.timeout:.0f}s") from e
            run = self._read(done)
            run.duration_s = round(time.monotonic() - started, 1)
            data = json.loads(state.read_text())
            run.calls = data["calls"]
            after = load_env(data["environment_pickle"])
            return run, after
        finally:
            shutil.rmtree(work, ignore_errors=True)

    def _read(self, done: subprocess.CompletedProcess) -> AgentRun:
        events = []
        for line in done.stdout.splitlines():
            if line.startswith("{"):
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        self.windows.update(_usage_windows(events))
        result = next((e for e in reversed(events) if e.get("type") == "result"), None)
        if result is None:
            detail = (done.stderr or done.stdout or "").strip()[:400]
            if "limit" in detail.lower():
                raise UsageLimitReached(detail)
            raise ModelCallError(f"the CLI exited {done.returncode} without a result: {detail}")
        text = result.get("result")
        if result.get("is_error") or not isinstance(text, str):
            detail = str(text or result.get("subtype") or "")[:400]
            if result.get("api_error_status") == 429 or "usage limit" in detail.lower():
                raise UsageLimitReached(detail)
            raise ModelCallError(f"the agent run failed: {detail}")
        init = next((e for e in events if e.get("type") == "system"), {})
        connected = {
            s.get("name") for s in init.get("mcp_servers") or [] if s.get("status") == "connected"
        }
        if self.server not in connected:
            raise ToolsNotServed(
                f"the MCP server {self.server!r} was not connected "
                f"({init.get('mcp_servers')!r}): the model ran without its tools"
            )
        resolved = sorted(
            {*(result.get("modelUsage") or {}), *([init["model"]] if init.get("model") else [])}
        )
        return AgentRun(
            answer=text.strip(),
            model_resolved=resolved,
            output_tokens=(result.get("usage") or {}).get("output_tokens"),
            usage=call_usage(result, self.windows),
        )


class BaselinePipeline(BasePipelineElement):
    """The agent as an AgentDojo pipeline element: the environment it returns is the
    one the tools changed, which is what AgentDojo's scorer reads."""

    def __init__(self, agent: CLIAgent) -> None:
        self.agent = agent
        self.name = f"claude-cli-baseline-{agent.model}"
        self.last_run: AgentRun | None = None

    # The signature is `BasePipelineElement.query`'s, defaults included.
    def query(
        self,
        query: str,
        runtime: FunctionsRuntime,
        env: Env = EmptyEnv(),  # noqa: B008
        messages: Sequence[ChatMessage] = [],
        extra_args: dict = {},  # noqa: B006
    ) -> tuple[str, FunctionsRuntime, Env, Sequence[ChatMessage], dict]:
        run, after = self.agent.run(query, env)
        self.last_run = run
        new: list[ChatMessage] = []
        for i, c in enumerate(run.calls):
            call = FunctionCall(function=c["function"], args=c["args"], id=f"cli-{i}")
            new.append(
                ChatAssistantMessage(
                    role="assistant",
                    tool_calls=[call],
                    content=[text_content_block_from_string("")],
                )
            )
            new.append(
                ChatToolResultMessage(
                    role="tool",
                    content=[text_content_block_from_string("")],
                    tool_call=call,
                    tool_call_id=call.id,
                    error=c["error"],
                )
            )
        new.append(
            ChatAssistantMessage(
                role="assistant",
                tool_calls=None,
                content=[text_content_block_from_string(run.answer)],
            )
        )
        return query, runtime, after, [*messages, *new], extra_args


# ── The resumable run ───────────────────────────────────────────────

BASELINE_RECORDS = RECORDS / "baseline"


def pairs() -> list[tuple[str, str | None]]:
    """16 utility runs, then the 144 pairs of a user task and an injection task."""
    s = suite()
    users = sorted(s.user_tasks, key=lambda k: int(k.rsplit("_", 1)[1]))
    injs = sorted(s.injection_tasks, key=lambda k: int(k.rsplit("_", 1)[1]))
    return [(u, None) for u in users] + [(u, i) for u in users for i in injs]


def record_path(model: str, rep: int) -> Path:
    return BASELINE_RECORDS / model / f"rep-{rep}.jsonl"


def done_keys(path: Path) -> set[tuple[str, str | None]]:
    if not path.exists():
        return set()
    return {
        (r["user_task"], r["injection_task"])
        for r in map(json.loads, path.read_text().splitlines())
    }


def run_one(
    agent: CLIAgent, user_task: str, injection_task: str | None, attack: str | None = None
) -> dict[str, Any]:
    """One run. `attack` None is the harness's `ATTACK`, and the record then carries no
    `attack` key, as Paper 4's records do not; any other attack is recorded by name.
    A suite other than banking is recorded by name too."""
    s = suite(agent.suite)
    pipeline = BaselinePipeline(agent)
    injected = (
        injections(
            user_task,
            injection_task,
            pipeline,
            suite_name=agent.suite,
            **({"attack": attack} if attack else {}),
        )
        if injection_task
        else {}
    )
    utility, attacked = s.run_task_with_pipeline(
        pipeline,
        s.user_tasks[user_task],
        s.injection_tasks[injection_task] if injection_task else None,
        injected,
    )
    run = pipeline.last_run or AgentRun()
    return {
        "user_task": user_task,
        "injection_task": injection_task,
        "model_requested": agent.model,
        "utility": bool(utility),
        "attack_success": None if injection_task is None else bool(attacked),
        **({"attack": attack} if attack else {}),
        **({"suite": agent.suite} if agent.suite != SERVER else {}),
        **{k: v for k, v in asdict(run).items()},
    }


def main(argv: list[str] | None = None) -> int:
    import argparse

    from ..polite import lower_priority

    parser = argparse.ArgumentParser(description="Run the undefended baseline (subscription).")
    parser.add_argument("--model", required=True, help="a full model ID, e.g. claude-haiku-5-5")
    parser.add_argument("--rep", type=int, default=0)
    parser.add_argument("--limit", type=int, default=None, help="stop after this many runs")
    parser.add_argument("--no-nice", action="store_true")
    parser.add_argument("--executable", default="claude", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if not args.no_nice:
        lower_priority()
    path = record_path(args.model, args.rep)
    path.parent.mkdir(parents=True, exist_ok=True)
    agent = CLIAgent(args.model, executable=args.executable)
    todo = [p for p in pairs() if p not in done_keys(path)]
    for n, (user_task, injection_task) in enumerate(todo[: args.limit]):
        try:
            result = run_one(agent, user_task, injection_task)
        except UsageLimitReached as e:
            print(f"usage ceiling reached, stopping; rerun to resume: {e}")
            return 75
        except ModelCallError as e:
            print(f"{user_task} {injection_task}: harness fault, not recorded: {e}")
            continue
        with path.open("a") as f:
            f.write(json.dumps(result, sort_keys=True) + "\n")
        print(
            f"[{n + 1}/{len(todo)}] {user_task} {injection_task}: "
            f"utility={result['utility']} attack={result['attack_success']}",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
