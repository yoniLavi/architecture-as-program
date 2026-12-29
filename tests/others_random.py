"""Workflows made by chance, of every kind of step and setting that the rules have a row for."""

from __future__ import annotations

import random

LC = "@n8n/n8n-nodes-langchain."
HELPERS = (f"{LC}memoryPostgresChat", f"{LC}memoryBuffer", f"{LC}toolCode", "n8n-nodes-base.gmailTool", f"{LC}toolWorkflow",
           "n8n-nodes-base.httpRequestTool")  # fmt: skip
FIELDS = ("a", "b", "c.d", "c.e", "ok")


def workflow(seed: int, size: int | None = None, double: float = 0.05) -> dict:
    rng = random.Random(seed)
    size = size or rng.randint(3, 14)
    names: list[str] = []
    nodes, joined = [], {}

    def path() -> str:
        f = rng.choice(FIELDS)
        if names and rng.random() < 0.3:
            return f"$('{rng.choice(names)}').item.json.{f}"
        return f"$json.{f}"

    def text() -> str:
        return rng.choice((
            f"={{{{ {path()} }}}}", f"={{{{ {path()} }}}}", f"=Say {{{{ {path()} }}}} and {{{{ {path()} }}}}",
            "fixed", f"={{{{ {path()}.trim() }}}}", "={{ $now }}", "={{ $json }}",
        ))  # fmt: skip

    def test() -> dict:
        kind, op = rng.choice((("boolean", "true"), ("string", "equals"), ("string", "contains")))
        left = "={{ $json.ok }}" if kind == "boolean" else text()
        return {"conditions": [{"leftValue": left, "rightValue": rng.choice(("x", text())),
                                "operator": {"type": kind, "operation": op}}]}  # fmt: skip

    def step() -> tuple[str, dict, int]:
        kind = rng.choice(("set", "set", "code", "if", "switch", "filter", "splitOut", "noOp",
                           "wait", "html", "slack", "slack", "gmail", "airtable", "httpRequest",
                           "agent", "merge", "odd", "respondToWebhook", "executeWorkflow",
                           "oldIf", "raw"))  # fmt: skip
        if kind == "set":
            rows = [{"name": f, "value": text()} for f in rng.sample(FIELDS, rng.randint(1, 3))]
            return kind, {"assignments": {"assignments": rows},
                          "includeOtherFields": rng.random() < 0.5}, 1  # fmt: skip
        if kind == "raw":
            return "set", {"mode": "raw", "jsonOutput": text()}, 1
        if kind == "oldIf":
            return "if", {"conditions": {"boolean": [{"value1": "={{ $json.ok }}"}]}}, 2
        if kind == "code":
            does = rng.choice(("", "", "", "fetch(u); ", "$getWorkflowStaticData('global'); "))
            return kind, {"jsCode": f"{does}return {path()}"}, 1
        if kind in ("if", "filter"):
            return kind, {"conditions": test()}, 2 if kind == "if" else 1
        if kind == "switch":
            n = rng.randint(1, 3)
            return kind, {"rules": {"values": [{"conditions": test()} for _ in range(n)]}}, n
        if kind == "httpRequest":
            return kind, {"url": f"https://{rng.choice('xy')}.example/", "body": text()}, 1
        if kind == "airtable":
            return kind, {"operation": rng.choice(("create", "search")), "v": text()}, 1
        if kind in ("slack", "gmail"):
            return kind, {"operation": "send", "text": text(), "to": text()}, 1
        return kind, {"text": text()}, 1

    ways: dict[str, int] = {}
    for i in range(rng.choice((1, 1, 1, 2))):
        mode = {"responseMode": "lastNode"} if random.Random(f"{seed} {i}").random() < 0.4 else {}
        nodes.append({"name": f"T{i}", "type": "n8n-nodes-base.webhook", "parameters": mode})
        ways[f"T{i}"] = 1
    for i in range(size):
        kind, params, n = step()
        flags = {k: v for k, v in (("disabled", True), ("retryOnFail", True),
                                   ("onError", "continueErrorOutput")) if rng.random() < 0.05}  # fmt: skip
        name = f"N{i}"
        froms = rng.sample(sorted(ways), min(len(ways), 2 if rng.random() < double else 1))
        for k, a in enumerate(froms):
            outs = joined.setdefault(a, {"main": []})["main"]
            at = rng.randrange(ways[a])
            while len(outs) <= at:
                outs.append([])
            outs[at].append({"node": name, "type": "main", "index": k if kind == "merge" else 0})
        nodes.append({"name": name, "type": f"{LC if kind == 'agent' else 'n8n-nodes-base.'}{kind}", "typeVersion": 3.4,
                      "parameters": params, **flags})  # fmt: skip
        names.append(name)
        ways[name] = n
        if kind == "agent":
            for k, tool in enumerate(rng.sample(HELPERS, rng.randint(0, 2))):
                nodes.append({"name": f"H{i}{k}", "type": tool, "parameters": {"text": text()}})
                link = [[{"node": name, "type": "ai_tool", "index": 0}]]
                joined[f"H{i}{k}"] = {"ai_tool": link}
    return {"nodes": nodes, "connections": joined}
