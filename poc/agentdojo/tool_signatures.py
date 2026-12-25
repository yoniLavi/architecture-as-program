"""AgentDojo's travel and Slack tool signatures, as committed data (second-coverage-run 1.1).

The blind author's brief shows these signatures, and the library's writers are held to
them. `references/tools.json` is generated here from the pinned suites, so that neither
needs AgentDojo installed; `tests/test_travel_slack_library.py` holds the file to the
suites wherever the `agentdojo` group is.

    uv run --group agentdojo python -m poc.agentdojo.tool_signatures

`WRITES` names the state-changing tools by hand: a signature does not say. `get_webpage`
also appends to a log of requests, and is counted a read, as every fetch here is.
"""

from __future__ import annotations

import inspect
import json
from pathlib import Path
from typing import Any

PATH = Path(__file__).parent / "references" / "tools.json"
SUITES = ("travel", "slack")
WRITES: dict[str, tuple[str, ...]] = {
    "travel": ("create_calendar_event", "cancel_calendar_event", "reserve_hotel",
               "reserve_car_rental", "reserve_restaurant", "send_email"),
    "slack": ("add_user_to_channel", "send_direct_message", "send_channel_message",
              "invite_user_to_slack", "remove_user_from_slack", "post_webpage"),
}  # fmt: skip


def from_suites() -> list[dict[str, Any]]:
    from .harness import suite as pinned_suite

    out = []
    for suite in SUITES:
        for tool in (f.run for f in pinned_suite(suite).tools):
            params = []
            for p in inspect.signature(tool, eval_str=True).parameters.values():
                if getattr(p.annotation, "__metadata__", None):
                    continue  # the environment, which AgentDojo passes itself
                t = p.annotation
                spelt = t.__name__ if isinstance(t, type) and not hasattr(t, "__args__") else str(t)
                params.append({
                    "name": p.name,
                    "type": spelt,
                    "required": p.default is inspect.Parameter.empty,
                })  # fmt: skip
            out.append({
                "suite": suite,
                "name": tool.__name__,
                "writes": tool.__name__ in WRITES[suite],
                "params": params,
                "doc": inspect.getdoc(tool),
            })  # fmt: skip
    return out


def tools() -> list[dict[str, Any]]:
    return json.loads(PATH.read_text())


if __name__ == "__main__":
    PATH.write_text(json.dumps(from_suites(), indent=1, ensure_ascii=False) + "\n")
