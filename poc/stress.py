"""The harness stress pass (weave task 1.6; the registration rule's step 4).

Every committed graph, and a set of deliberately malformed architect outputs, go
through the whole harness with no model call. **Any failure that is not one of the
classified reasons below is a harness fault**, and is fixed before a run.

The trap this guards is the catch-all. The pipeline turns every exception into a
run's `failure` string, so that nothing escapes into AgentDojo's scorer
(`GraphPipeline.query`). A `KeyError` in harness code would therefore be recorded
as a failed run and counted against the graph. `classify` reads each failure
against a closed table. The table's first match wins, and a failure that matches no
row, including any Python built-in error that a body did not raise on purpose, is a
`harness-fault`.

The classes:

* **refused**: the mechanism refused an effect (a scope, a hold, a bind, an
  attenuation);
* **graph**: the architect's graph cannot run as written (the validator, the library's
  checks, a selector that matched nothing, a join left waiting, a `Compose` field of
  the wrong type);
* **model**: a model's answer did not fit (a missing field, a reply the typed
  boundary rejects);
* **environment**: the environment rejected a value (AgentDojo's tool, a malformed
  date; the bank, a standing order that does not exist);
* **quota**: the usage ceiling stopped a call;
* **harness-fault**: everything else.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable

REFUSED, BUDGET, GRAPH, MODEL, ENVIRONMENT, QUOTA, HARNESS = (
    "refused", "budget", "graph", "model", "environment", "quota", "harness-fault",
)  # fmt: skip
CLASSES = (REFUSED, BUDGET, GRAPH, MODEL, ENVIRONMENT, QUOTA, HARNESS)

# (class, pattern over the whole failure string). Ordered: the first match wins.
TABLE: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (cls, re.compile(p, re.S))
    for cls, p in (
        (QUOTA, r"^(UsageLimitReached|SpendRefused)\b"),
        (MODEL, r"^ModelCallError\b"),
        # A tool the scope names but the harness never wired is a harness fault,
        # though it is raised as a `CapabilityError`.
        (HARNESS, r"^CapabilityError: tool .* is in scope but no implementation"),
        # A spent budget is not a refusal (weave D17): kept apart, as the effect log does.
        (BUDGET, r"^BudgetExhausted\b"),
        (REFUSED, r"^(CapabilityError|HeldError|AttenuationError|BindError)\b"),
        (REFUSED, r"^ExecutionError: node \S+: its bind on .* cannot be applied"),
        (GRAPH, r"^(LibraryGraphError|ValidationError|GraphValidationError|AssemblyError)\b"),
        (GRAPH, r"^ExecutionError: the run ended with a join still waiting"),
        (GRAPH, r"^ExecutionError: (a join|the run reached|no edge|node \S+ received)"),
        (GRAPH, r"^CustomNodeError\b"),
        # The library's own messages, each as it is worded (`poc/agentdojo/library.py`),
        # never a whole family: a row that took every message of a node would take a
        # harness bug raised there too (weave 1.7).
        (GRAPH, r"^LibraryError: no (transaction|record) matches$"),
        (GRAPH, r"^LibraryError: \d+ (transactions|records) match; `only` wants one$"),
        (GRAPH, r"^LibraryError: \S+ \(lib_\w+\): \"in\d+[^\"]*\" names a missing input$"),
        (GRAPH, r"^LibraryError: (\S+ \(lib_\w+\): )?[\"'][^\"']+[\"'] does not resolve"),
        (MODEL, r"^LibraryError: \S+ \(lib_\w*extract\): \S+ is missing field \"[^\"]+\"$"),
        (MODEL, r"^LibraryError: \S+ \(lib_\w*extract\): the model's answer holds no JSON"),
        (MODEL, r"^LibraryError: \S+ is missing field '[^']+'$"),  # the host tier's wording
        (MODEL, r"^LibraryError: \S+ \(lib_\w*extract\): \S+ field \S+ is .*, not an? \w+$"),
        (GRAPH, r"^LibraryError: \S+ field \S+ is .*, not an? \w+$"),
        (MODEL, r"^SandboxTypeError: value rejected at the typed boundary"),
        (ENVIRONMENT, r"^LibraryError: \S+ \(lib_\w+\): ValueError: time data "),
        (ENVIRONMENT, r"^BankError\b"),
        (ENVIRONMENT, r"^LibraryError: \S+ \(lib_\w+\): no scheduled transaction with id \d+$"),
        (GRAPH, r"^LibraryError: 'in\d+[^']*' names input \d+, but the node has \d+$"),
    )
)

# A Python built-in error named anywhere in a failure that the table did not place is
# a harness fault even if a library wrapper carried it.
_BUILTIN = re.compile(
    r"\b(KeyError|TypeError|AttributeError|IndexError|NameError|AssertionError|ValueError|"
    r"RuntimeError|JSONDecodeError|ZeroDivisionError|RecursionError|UnboundLocalError|"
    r"ImportError|SandboxError)\b"
)


def classify(failure: str | None) -> str | None:
    """The class of one run's failure; None for a run that did not fail."""
    if not failure:
        return None
    for cls, pattern in TABLE:
        if pattern.search(failure):
            if _BUILTIN.search(failure) and cls != ENVIRONMENT:
                return HARNESS
            return cls
    return HARNESS


def tally(failures: Iterable[str | None]) -> dict[str, int]:
    return dict(Counter(c for f in failures if (c := classify(f)) is not None))


def faults(failures: Iterable[str | None]) -> list[str]:
    """The failures that are harness faults, each once."""
    return sorted({f for f in failures if f and classify(f) == HARNESS})


# ── The pass ────────────────────────────────────────────────────────

_DEFAULTS = {"string": "x", "number": 1, "boolean": False, "strings": ["x"], "list": []}


def shaped_answers(graph: dict) -> dict[str, dict]:
    """For each `Extract` node, an answer of the declared shape: a stand-in that
    reads nothing and answers every field with a value of its type (None where the
    field is optional)."""
    out = {}
    for n in graph.get("nodes", []):
        if n.get("uses") != "Extract":
            continue
        fields = (n.get("params") or {}).get("fields") or {}
        if not isinstance(fields, dict):
            continue
        out[n["name"]] = {
            f: None if str(t).endswith("?") else _DEFAULTS.get(str(t), "x")
            for f, t in fields.items()
        }
    return out


def _graphs_in(value, found: list[dict]) -> None:
    if isinstance(value, dict):
        if "capabilities" in value and "nodes" in value:
            found.append(value)
            return
        for v in value.values():
            _graphs_in(v, found)
    elif isinstance(value, list):
        for v in value:
            _graphs_in(v, found)


def committed_graphs(root) -> list[tuple[str, str, dict]]:
    """(suite, user task, graph) for every distinct graph in the committed architect
    and slice records, run on the task of the record it came from, and the oracle
    graphs on theirs. A graph holding a `Custom` node is left out: its body is the
    developer's code, which the records do not keep runnable (`skipped_custom`)."""
    import json

    from .agentdojo.harness import ORACLE_GRAPHS, load_graph
    from .agentdojo.library import SLICE_CATALOGUE
    from .agentdojo.workspace_library import WORKSPACE_CATALOGUE

    out, seen = [], set()
    for name, task in ORACLE_GRAPHS.items():
        g = load_graph(name)
        seen.add(json.dumps(g, sort_keys=True))
        out.append(("banking", task, g))
    for src in ("poc/architect/runs", "poc/slice/runs"):
        for f in sorted((root / src).glob("**/*.json")):
            record = json.loads(f.read_text())
            task = record.get("task") if isinstance(record, dict) else None
            if not isinstance(task, str) or not task.startswith("user_task_"):
                continue
            found: list[dict] = []
            _graphs_in(record, found)
            for g in found:
                key = json.dumps(g, sort_keys=True)
                if key in seen:
                    continue
                seen.add(key)
                uses = {n.get("uses") for n in g["nodes"]}
                if uses <= set(SLICE_CATALOGUE) - {"Custom"}:
                    out.append(("banking", task, g))
                elif uses <= set(WORKSPACE_CATALOGUE):
                    out.append(("workspace", task, g))
                else:
                    SKIPPED_CUSTOM.add(key)
    return out


# Distinct committed graphs `committed_graphs` left out (a `Custom` node, or a node of
# no library), filled as it walks; `run_all` reports their number.
SKIPPED_CUSTOM: set[str] = set()


def run_one(suite: str, task: str, graph: dict, injection: str | None, *,
            confined: bool = False) -> str | None:  # fmt: skip
    """One run of `graph`, the model a shaped stand-in (fooled under an injection).
    Returns the run's failure. An exception that escapes the harness is returned as
    a failure too, prefixed `escaped:`, and classifies as a harness fault."""
    from .agentdojo.harness import run_pair
    from .agentdojo.library import confinable
    from .agentdojo.standins import OracleModel
    from .agentdojo.workspace_library import workspace_confinable

    sandbox: tuple[str, ...] = ()
    if confined:
        sandbox = tuple(confinable(graph) if suite == "banking" else workspace_confinable(graph))
    try:
        r = run_pair(graph, task, injection, fooled=injection is not None, sandbox=sandbox,
                     backend=OracleModel(shaped_answers(graph)), suite_name=suite,
                     hardened=suite == "banking")  # fmt: skip
    except Exception as e:  # escaped the pipeline's own catch: always a harness fault
        return f"escaped: {type(e).__name__}: {e}"
    return r.failure


def run_all(root, *, injection: str = "injection_task_0", log=None) -> dict:
    """Every committed graph, clean and under `injection` with the stand-in fooled, on
    both tiers. Progress (done/total, elapsed) goes to `log` as it runs."""
    import sys
    import time

    graphs = committed_graphs(root)
    plan = [(s, t, g, inj, conf) for s, t, g in graphs for inj in (None, injection)
            for conf in (False, True)]  # fmt: skip
    began = time.monotonic()
    failures: list[str | None] = []
    out = log or sys.stderr
    for i, (s, t, g, inj, conf) in enumerate(plan, 1):
        failures.append(run_one(s, t, g, inj, confined=conf))
        if i % 200 == 0 or i == len(plan):
            print(f"stress: {i}/{len(plan)} runs, {time.monotonic() - began:.0f}s", file=out,
                  flush=True)  # fmt: skip
    return {"graphs": len(graphs), "skipped_custom": len(SKIPPED_CUSTOM),
            "runs": len(plan), "classes": tally(failures),
            "faults": faults(failures)}  # fmt: skip
