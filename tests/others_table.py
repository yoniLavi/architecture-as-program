"""What is said of a few kinds of step, for tests, in the form of `poc/others/definitions.py`. It is
ours: n8n's own table is not in the repository."""

from __future__ import annotations

import pytest

from poc.others import definitions


def _kind(*settings, trigger=False, uses=(), versions=(1, 2, 3, 3.1, 3.4)):
    return [{"versions": list(versions), "trigger": trigger, "uses": list(uses),
             "settings": [{"name": n, "default": d, "when": w, "uses": n in uses}
                          for n, d, w in settings]}]  # fmt: skip


BASE = {
    **{k: _kind() for k in ("set", "code", "if", "switch", "filter", "splitOut", "noOp", "wait",
                            "html", "merge", "httpRequest", "stopAndError", "splitInBatches",
                            "limit", "executeCommand", "ssh", "function", "readWriteFile",
                            "aggregate", "notion", "stickyNote", "gmailTool", "slackTool",
                            "httpRequestTool")},
    "webhook": _kind(trigger=True),
    "scheduleTrigger": _kind(trigger=True),
    "slack": _kind(("operation", "post", {})),
    "gmail": _kind(("operation", "send", {})),
    "airtable": _kind(("operation", "read", {})),
    "postgres": _kind(("operation", "insert", {}), ("columns", "", {}), uses=("columns",)),
    "respondToWebhook": _kind(("respondWith", "firstIncomingItem", {})),
    "kafka": _kind(("sendInputData", True, {}), uses=("sendInputData",)),
    "googleDrive": _kind(
        ("operation", "upload", {}),
        ("inputDataFieldName", "data", {"show": {"operation": ["upload"]}}),
        uses=("inputDataFieldName",),
    ),
    "executeWorkflow": _kind(("mode", "once", {})),
}  # fmt: skip
LC = {k: _kind() for k in ("agent", "lmChat", "memoryBuffer", "toolCode", "toolWorkflow",
                           "chainLlm", "textClassifier", "vectorStoreInMemory", "agentTool",
                           "embeddings", "memoryManager", "toolHttpRequest")}  # fmt: skip
TABLE = {
    **{f"n8n-nodes-base.{k}": v for k, v in BASE.items()},
    **{f"@n8n/n8n-nodes-langchain.{k}": v for k, v in LC.items()},
}


@pytest.fixture(autouse=True, scope="module")
def our_table():
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(definitions, "table", lambda: TABLE)
        yield
