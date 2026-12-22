"""The developer agent through the real gate, once (weave 8.0h). By hand, not a test: the
proof stage runs Lake, which runs the system git. About ten minutes; no model is called.

A stand-in replies twice about SendMoney: first with a `sorry`, then with the shipped core
and proof. The refusal must come from the real gate and reach the second request, and the
accepted core must rebuild into a component. The component is only checked to link and to
import its clause's one interface: SendMoney is one of B's subjects, and no body of B is
compared before the registration.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from . import developer as dev
from . import developer_agent as agent
from .developer_standins import shipped
from .llm import LLMRequest, LLMResponse
from .sandbox.host import imports_of
from .sandbox.interfaces import interface_for


class StandIn:
    def __init__(self, *replies: str):
        self.replies, self.sent = list(replies), []
        self.usage = [{"model": "stand-in", "duration_ms": 0}]

    def generate(self, request: LLMRequest) -> LLMResponse:
        self.sent.append(request.prompt)
        return LLMResponse(text=self.replies.pop(0))


def _reply(s: dev.Submission) -> str:
    return f"```rust\n{s.core.strip()}\n```\n\n```lean\n{s.proof.strip()}\n```\n"


def main() -> int:
    target = dev.TARGETS["SendMoney"]
    good = shipped(target)
    head, _, _ = good.proof.partition(":= by")
    unproved = dev.Submission(good.core, head + ":= by\n  sorry\n")
    model = StandIn(_reply(unproved), _reply(good))
    with tempfile.TemporaryDirectory(prefix="developer-agent-") as tmp:
        work = Path(tmp)
        record = agent.trial(target, "stand-in", model, work / "t", attempts=3, cache=work / "c")
        core = agent.accepted_core(record)
        path, refused = agent.component(target, core or "", work / "b", cache=work / "c")
        imports = set(imports_of(path)) if path else set()
    ok = (
        record["accepted_on"] == 2
        and record["refusals"] == ["proof"]
        and record["attempts"][0]["verdict"]["reason"].strip() in model.sent[1]
        and not refused
        and imports == {interface_for(target.clause or "")}
    )
    print(f"refusals {record['refusals']}, accepted on {record['accepted_on']}, "
          f"imports {sorted(imports)}: {'as expected' if ok else 'UNEXPECTED'}")  # fmt: skip
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
