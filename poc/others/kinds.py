"""What kind of step each n8n step is (`RULES.md`). A step of a kind that is not named here acts
on a service of its own name, and may write to it: in doubt, more is open."""

from __future__ import annotations

import json
import re

from .workflow import Step

PASSES = {"noOp"}  # hands on what came in
ENDS = {"stopAndError"}
CODE = {"code", "function", "functionItem", "executeCommand", "aiTransform", "ssh"}
# Works on each item by itself, and gives one for it.
EACH = {"html", "markdown", "xml", "crypto", "dateTime", "editImage", "jwt", "renameKeys", "totp",
        "executionData"}  # fmt: skip
# Gives fewer or more items than it was given, by what they hold.
MANY = {"splitOut", "aggregate", "summarize", "sort", "limit", "removeDuplicates", "itemLists",
        "splitInBatches", "compareDatasets", "evaluation", "extractFromFile", "convertToFile",
        "spreadsheetFile", "readPDF", "iCal", "compression", "moveBinaryData",
        "htmlExtract"}  # fmt: skip
MODEL = re.compile(
    r"^(agent|chain\w+|openAi|anthropic|googleGemini|ollama|informationExtractor|textClassifier|"
    r"sentimentAnalysis|guardrails|mistralAi|perplexity|openAiAssistant|modelSelector)$"
)
OTHER_WORKFLOWS = {"executeWorkflow", "toolWorkflow", "retrieverWorkflow"}
DISK = {"readBinaryFile", "readBinaryFiles", "writeBinaryFile", "readWriteFile", "localFile"}

# What is joined to a model and reaches nothing outside by itself. What a store's tool wraps is
# joined to it in turn, and is seen there.
INSIDE = re.compile(
    r"^(lm|embeddings|outputParser|textSplitter|document|toolThink|toolCalculator|"
    r"toolVectorStore|reranker|retriever(?!Workflow))"
)
MEMORY, KEPT, HELD = "memory-of-a-model", "kept-by-the-workflow", "vectorstoreinmemory"
OWN_MEMORY = {"memoryBuffer", "memoryBufferWindow", "memoryManager"}  # any other is a service's
INTERNAL = {MEMORY, KEPT, HELD}  # followed as stores, and no destinations: nothing leaves by them

READS = re.compile(
    r"^((get|list|search|lookup)([A-Z]\w*)?|getall|read|readRows|download(File)?|find|query|select|"
    r"count|info|status|load|retrieve|retrieve-as-tool|mediaUrlGet|history|availability|keys)$"
)
NOT_READS = {"rocketchat", "jinaAi", "airtop"}  # their `read` or `load` does something outside
# Steps whose code sends the fields of what comes in, though no setting says so: every version
# before the one given, and what they then do.
WHOLE = {"googleSheets": 3, "airtable": 2, "googleBigQuery": 2, "microsoftExcel": 2, "coda": 99,
         "googleFirebaseCloudFirestore": 99, "googleFirebaseRealtimeDatabase": 99, "adalo": 99,
         "amqp": 99, "chargebee": 99}  # fmt: skip
# Steps that only read, whatever their settings say.
ONLY_READS = {"rssFeedRead", "hackerNews", "openWeatherMap", "wikipedia", "toolWikipedia",
              "toolSerpApi", "readBinaryFile", "readBinaryFiles"}  # fmt: skip
CALLS_OUT = re.compile(
    r"httpRequest|\bfetch\s*\(|\brequire\s*\(|\baxios\b|\$helpers|this\.helpers|\bcurl\b|\bwget\b|"
    r"\brequests\.\w|\burllib|\bhttpx?\.|XMLHttpRequest|\bimport\s*\("
)
KEEPS = re.compile(r"getWorkflowStaticData|_getWorkflowStaticData")
CALLER = "caller"
WEB = "web"  # an address that is worked out: any host


def is_code(s: Step) -> bool:
    return s.short in CODE


def is_model(s: Step) -> bool:
    return bool(MODEL.match(_plain(s)))


def works_inside(s: Step) -> bool:
    """A step of the product's own that reaches nothing outside."""
    if s.short == "evaluation":
        return s.params.get("operation") != "setOutputs"
    return s.short in {"set", "wait", "if", "filter", "switch", "merge"} | EACH | MANY


def takes_all(s: Step) -> bool:
    return s.version < WHOLE.get(s.short, 0) or (
        s.short == "hubspot" and s.params.get("resource") == "form"
    )


def answers(s: Step) -> str | None:
    """How a trigger, or a wait, gives its caller an answer when the run ends, if it does."""
    options = s.params.get("options")
    options = options if isinstance(options, dict) else {}
    if s.short == "chatTrigger":
        mode = options.get("responseMode") or s.params.get("responseMode") or "lastNode"
    elif s.trigger or s.short == "wait":
        mode = s.params.get("responseMode")
    else:
        return None
    return mode if mode in ("lastNode", "streaming") else None


def _plain(s: Step) -> str:
    """The step that a tool wraps."""
    name = re.sub(r"(HitlTool|Tool)$", "", s.short)
    return {"toolHttpRequest": "httpRequest"}.get(name, name)


def service(s: Step) -> str:
    """The name of what a step acts on, one for a step and its tool: a store's name to us."""
    return re.sub(r"[^a-z0-9]+", "-", _service(s).lower()).strip("-")[:60].strip("-") or "unnamed"


def _service(s: Step) -> str:
    name = _plain(s)
    if name in ("respondToWebhook", "respondToChat", "chat", "form"):
        return CALLER
    if name == "evaluation":
        return str(s.params.get("source") or "googleSheets")
    if name.startswith("memory"):
        return re.sub(r"^memory|Chat$", "", name)
    if name.startswith("vectorStore") and not name.startswith("vectorStoreInMemory"):
        at = re.sub(r"^vectorStore|(Insert|Load)$", "", name)
        return {"PGVector": "postgres", "MongoDBAtlas": "mongoDb"}.get(at, at)
    if name.startswith("vectorStore"):
        return HELD
    if name in ("httpRequest", "graphql"):
        if re.search(r'"nextURL": "[^"]', json.dumps(s.params)):
            return WEB  # the next page's address is worked out
        url = str(s.params.get("url") or s.params.get("endpoint") or "")
        host = re.match(r"=?\s*https?://(?:[^/?#@{}]*@)?([\w.-]+)(?::\d+)?(?=[/?#]|\s*$)", url)
        return f"{WEB} {host[1]}" if host else WEB
    if name in OTHER_WORKFLOWS:
        return "another workflow"
    return "disk" if name in DISK else name


def reads_only(s: Step) -> bool:
    """Whether a step is known to change nothing outside. A web request carries its address out,
    so none of them is."""
    if s.short.startswith("vectorStore"):
        return s.params.get("mode") in ("load", "retrieve", "retrieve-as-tool") or (
            s.short.endswith("Load")
        )
    if _plain(s) in NOT_READS:
        return False
    if service(s) == CALLER or service(s).startswith(WEB):
        return False
    return s.short in ONLY_READS or bool(READS.match(str(s.params.get("operation") or "")))
