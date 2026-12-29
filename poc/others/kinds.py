"""What kind of step each n8n step is (`rules.md`). A step of a kind that is not named here acts
on a service of its own name, and may write to it: in doubt, more is open."""

from __future__ import annotations

import re

from .workflow import Step

PASSES = {"noOp"}  # hands on what came in
ENDS = {"stopAndError"}
CODE = {"code", "function", "functionItem", "executeCommand", "aiTransform", "ssh"}
# Works on each item by itself, and gives one for it.
EACH = {"html", "markdown", "xml", "crypto", "dateTime", "editImage", "convertToFile", "jwt",
        "moveBinaryData", "htmlExtract", "renameKeys", "extractFromFile", "compression", "totp",
        "spreadsheetFile", "readPDF", "iCal", "executionData"}  # fmt: skip
# Gives fewer or more items than it was given, by what they hold.
MANY = {"splitOut", "aggregate", "summarize", "sort", "limit", "removeDuplicates", "itemLists",
        "splitInBatches", "compareDatasets", "evaluation"}  # fmt: skip
MODEL = re.compile(
    r"^(agent|chain\w+|openAi|anthropic|googleGemini|ollama|informationExtractor|textClassifier|"
    r"sentimentAnalysis|guardrails|mistralAi|perplexity|openAiAssistant)$"
)
ROUTES_BY_MODEL = {"textClassifier", "sentimentAnalysis"}
OTHER_WORKFLOWS = {"executeWorkflow", "toolWorkflow"}

READS = re.compile(
    r"^(get|getAll|getMany|getRows?|search|list|lookup|read|download|find|query|select|count|"
    r"info|status|load|retrieve|mediaUrlGet|pdf|text|csv|json|xlsx?)$",
    re.I,
)
WRITES = re.compile(
    r"^(send\w*|post|create\w*|append\w*|update\w*|upsert|insert\w*|delete\w*|upload|share|reply|"
    r"add\w*|remove\w*|move|copy|rename|clear|edit\w*|publish|invite|archive|pin|react\w*|"
    r"markAs\w*|respond\w*)$",
    re.I,
)
# What a step does when its settings do not say, from what n8n leaves out of an export.
UNSAID_READS = {"rssFeedRead", "hackerNews", "readBinaryFile", "readBinaryFiles", "openWeatherMap",
                "wikipedia", "dataTableTool", "toolWikipedia", "toolSerpApi"}  # fmt: skip
CALLS_OUT = re.compile(r"httpRequest|\bfetch\s*\(|\brequire\s*\(|\baxios\b|\$helpers|this\.helpers")


def is_code(s: Step) -> bool:
    return s.short in CODE


def is_model(s: Step) -> bool:
    return bool(MODEL.match(s.short))


def service(s: Step) -> str:
    """The name of what a step acts on, one for a step and its tool: a store's name to us."""
    return re.sub(r"[^a-z0-9]+", "-", _service(s).lower()).strip("-") or "unnamed"


def _service(s: Step) -> str:
    name = re.sub(r"(HitlTool|Tool|Trigger)$", "", s.short)
    if name in ("respondToWebhook", "respondToChat", "form"):
        return "caller"
    if name in ("httpRequest", "graphql", "webhook"):
        url = str(s.params.get("url") or s.params.get("endpoint") or "")
        host = re.match(r"=?\s*https?://([\w.-]+)", url)
        return f"web {host[1]}" if host else "web"
    if name in OTHER_WORKFLOWS:
        return "another workflow"
    return name


def acts(s: Step) -> str:
    """'read', 'write' (one thing back for each) or 'unsure' (may write; any number back)."""
    if s.short.startswith("vectorStore"):
        return "write" if s.params.get("mode") == "insert" else "read"
    op = str(s.params.get("operation") or "")
    if service(s) == "caller":
        return "write"
    if s.short in UNSAID_READS or READS.match(op):
        return "read"
    if service(s).startswith("web"):
        return "unsure"
    return "write" if WRITES.match(op) else "unsure"
