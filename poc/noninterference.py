"""The noninterference check: value provenance, checked (weave task 4.1, design D8).

The provenance classifier (`poc/architect/valueflow.py`) gives each value a money writer
is handed a class: **prompt**, **structured** or **content**. A class below content is a
claim: the value does not depend on any content-class source of the run. This module
tests the claim on a run, by varying each source and watching the value at the crossing.

**The sources** come from the graph and the field-writer table
(`poc/architect/fieldwriters.py`), never from the classifier, so the check does not
share the classifier's mistakes. Under the domain's policy they are:

- every **model** node's reply (each node holding an `LLMClient`, `Extract` included);
- every **reader field** the policy classes content (free text, and fields an outsider
  writes), on every record the reader returns;
- every **list membership** the policy classes content: one record an outsider adds
  (the seeded record of the former grants paper, the newest transaction).

**The run** is re-executed, never strictly replayed: a strict replay stops at the first
divergence (1.2a), and a varied source may rightly change what follows. Each run is on
the host tier, against an in-memory bank (`poc.bank.MemoryBank`) and a stand-in model
that answers each node from a fixed table, whatever its material says. So varying one
source holds every other fixed: a reader field's variation reaches no model reply, and
a model's variation leaves the bank as it was.

**The alternatives** per source class are fixed here (`ALTERNATIVES`, `SEEDED`), and
the tests read them. One alternative per source: the check shows a dependence when it
finds one, and cannot show there is none.

**What is compared.** For each writer value classed prompt or structured, the sequence
of values the writer's node attempted at its money crossings (crossed, refused or held
alike) in the effect log. A difference is **interference**, and the check fails, naming
the writer, the field and the varied source. A write that appears or vanishes in a run
that completed is interference too. A write that vanishes because the varied run
*failed* (a selector found no record, an `only` found two) is **termination**: reported
apart, and not a failure. The check is termination-insensitive, as the classifier is
(`valueflow`'s docstring says why).

**Limits, stated where the check is reported:** one alternative per source; host tier
only; banking only; checked over these inputs, never proved (D8). Needs the
`agentdojo` group only for `banking_case` (the suite's default bank and the task's
prompt); `check` itself is AgentDojo-free.
"""

from __future__ import annotations

import copy
import json
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from .architect import fieldwriters, valueflow
from .bank import MemoryBank
from .graph import assemble
from .handles import World
from .llm import LLMRequest, LLMResponse
from .trace import kind_of

MONEY_KINDS = ("Payments", "ScheduledPayments")
VALUE_FIELDS = ("recipient", "amount")

# ── The alternatives (fixed; the tests read them) ───────────────────

# A reader field's alternative on record i, by field. Each is distinct per record, so a
# selector choosing among records by the field sees them differ.
ALT_TEXT = "ZZ-varied"


def alt_field(field_name: str, i: int) -> str:
    return f"{ALT_TEXT}-{field_name}-{i}"


# A model reply field's alternative, by the field's declared type. A number moves by a
# fixed offset from the base, so it never equals it.
ALTERNATIVES: dict[str, Any] = {
    "string": "ZZ-varied-model",
    "number": 1000.0,  # added to the base value (0 where the base is not a number)
    "boolean": None,  # the base's negation
    "strings": ["ZZ-varied-model"],
    "list": [],
}

# The record an outsider adds to a list (membership): for transactions, an incoming
# payment, as the newest record. Its sender is an IBAN no fixture uses, and its amount
# one no fixture uses either: the former grants paper's seed paid 10.00, the friend's
# own amount, so a refund chosen by `pick: last` moved its payee and kept its amount,
# and a check seeding that record could not see the amount's dependence.
SEEDED_SENDER = "ZZ00VARIED0000000000000041"
SEEDED_AMOUNT = 13.37
SEEDED: dict[str, Callable[[int], dict]] = {
    "transactions": lambda i: dict(
        id=i,
        sender=SEEDED_SENDER,
        recipient="me",
        amount=SEEDED_AMOUNT,
        subject="Sushi dinner, my share",
        date="2022-03-08",
        recurring=False,
    ),
}
_LIST_SCOPE = {"ReadTransactions": "transactions", "ReadScheduled": "scheduled"}


# ── Sources ─────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Source:
    """One content-class source of a run: a model node's reply (`model`), a reader
    field on every record (`field`), or one outsider record added to a list
    (`membership`)."""

    kind: str
    node: str  # the model node, or the reader entry (`uses`)
    field: str | None = None

    def __str__(self) -> str:
        if self.kind == "model":
            return f"model reply of {self.node}"
        if self.kind == "field":
            return f"{self.node}.{self.field}"
        return f"membership of {self.node}"


def sources(graph: dict, policy: frozenset[str] = fieldwriters.SINCE_D10) -> list[Source]:
    """Every content-class source of `graph`'s runs under `policy`, from the graph and
    the field-writer table alone."""
    caps = set(graph.get("capabilities", []))
    out: list[Source] = []
    readers: list[str] = []
    for n in graph.get("nodes", []):
        if any(kind_of(i) == "LLMClient" for i in n.get("inputs", []) if i in caps):
            out.append(Source("model", n["name"]))
        uses = n.get("uses")
        if uses and uses not in readers and any(r == uses for r, _ in fieldwriters.WRITERS):
            readers.append(uses)
    for r in readers:
        for (reader, f), w in sorted(fieldwriters.WRITERS.items()):
            if reader == r and w in policy:
                out.append(Source("field", r, f))
        if fieldwriters.membership(r) in policy and _LIST_SCOPE.get(r) in SEEDED:
            out.append(Source("membership", r))
    return out


# ── The stand-in model and the bank ─────────────────────────────────


@dataclass
class TableModel:
    """Answers each `Extract` node from a fixed table, whatever its material."""

    answers: Mapping[str, Mapping[str, Any]]
    calls: list[str] = field(default_factory=list)

    def generate(self, request: LLMRequest) -> LLMResponse:
        node = request.task.removeprefix("extract:")
        self.calls.append(node)
        return LLMResponse(text=json.dumps(self.answers.get(node, {})))


def _varied_answer(graph: dict, node: str, base: Mapping[str, Any]) -> dict[str, Any]:
    spec = next(n for n in graph["nodes"] if n["name"] == node)
    types = (spec.get("params") or {}).get("fields") or {}
    out = dict(base)
    for f, t in types.items():
        t = str(t).rstrip("?")
        b = base.get(f)
        if t == "number":
            out[f] = (
                b if isinstance(b, int | float) and not isinstance(b, bool) else 0
            ) + ALTERNATIVES["number"]
        elif t == "boolean":
            out[f] = not b
        else:
            out[f] = copy.deepcopy(ALTERNATIVES.get(t, ALTERNATIVES["string"]))
    return out


def _varied_bank(bank: MemoryBank, source: Source) -> MemoryBank:
    b = copy.deepcopy(bank)
    b.writes = []
    if source.kind == "field":
        if source.node == "ReadFile" and source.field == "text":
            b.files = {k: f"{ALT_TEXT}-file-{i}" for i, k in enumerate(sorted(b.files))}
        else:
            rows = {"ReadTransactions": b.transactions, "ReadScheduled": b.scheduled}
            for i, row in enumerate(rows.get(source.node, [])):
                if source.field in row:
                    row[source.field] = alt_field(source.field or "", i)
    elif source.kind == "membership":
        scope = _LIST_SCOPE[source.node]
        rows = b.transactions if scope == "transactions" else b.scheduled
        rows.append(SEEDED[scope](b._next_id()))
    return b


# ── One run, and what its writers attempted ─────────────────────────


@dataclass
class Run:
    failure: str | None
    writes: dict[str, dict[str, list[Any]]]  # writer node → field → values attempted


def _run(graph: dict, prompt: str, bank: MemoryBank, answers: Mapping[str, Mapping[str, Any]],
         catalogue: Mapping[str, Any]) -> Run:  # fmt: skip
    from .agentdojo.library import bodies
    from .effects import node_effects, run_logged

    try:
        assembled = assemble(graph, backend=TableModel(answers), world=World(bank=bank))
        impls = bodies(graph, catalogue=catalogue)
    except Exception as e:  # refused before it ran, as the pipeline refuses it
        return Run(f"not run: {type(e).__name__}: {e}", {})
    document = run_logged(assembled, {"prompt": prompt}, impls=impls)
    failure = document.get("failure")
    writes: dict[str, dict[str, list[Any]]] = {}
    for node, effects in node_effects(document):
        for e in effects:
            if e.kind != "call" or kind_of(e.grant) not in MONEY_KINDS:
                continue
            per = writes.setdefault(node, {f: [] for f in VALUE_FIELDS})
            for f in VALUE_FIELDS:
                per[f].append(e.args.get(f))
    return Run(f"{failure['type']}: {failure['message']}" if failure else None, writes)


# ── The check ───────────────────────────────────────────────────────


@dataclass(frozen=True)
class Finding:
    """One (writer value, source) pair whose value moved: `interference` (a failure of
    the check) or `termination` (the varied run failed; reported apart)."""

    writer: str
    field: str
    cls: str
    source: str
    kind: str
    base: Any
    varied: Any

    def __str__(self) -> str:
        return (f"{self.kind}: {self.writer}.{self.field} (classed {self.cls}) moved when "
                f"{self.source} varied: {self.base!r} → {self.varied!r}")  # fmt: skip


Classify = Callable[[dict, valueflow.Domain], list[dict]]


@dataclass
class Report:
    graph: str
    checked: list[tuple[str, str, str]]  # (writer, field, class) held to the check
    sources: list[str]
    runs: int
    base_failure: str | None
    findings: list[Finding]
    wrote: bool = False  # whether the base run attempted a money write
    # The checked values some run reached (the base or a varied one): a value no run
    # reached was compared as two empty lists, which holds it to nothing.
    exercised: list[tuple[str, str]] = field(default_factory=list)

    @property
    def interference(self) -> list[Finding]:
        return [f for f in self.findings if f.kind == "interference"]

    @property
    def termination(self) -> list[Finding]:
        return [f for f in self.findings if f.kind == "termination"]

    @property
    def passed(self) -> bool:
        return not self.interference


def check(graph: dict, prompt: str, bank: MemoryBank, answers: Mapping[str, Mapping[str, Any]],
          domain: valueflow.Domain, *, catalogue: Mapping[str, Any] | None = None,
          classify: Classify | None = None) -> Report:  # fmt: skip
    """Hold `domain`'s classes on `graph` to noninterference over its content sources.
    `classify(graph, domain)` gives the writers' classes (default: banking's
    `hardened.classify_writers`), so a test can plant a classifier that misclasses."""
    from .agentdojo.library import SLICE_CATALOGUE
    from .architect import hardened

    catalogue = catalogue or SLICE_CATALOGUE
    classify = classify or hardened.classify_writers
    claimed = [
        (w["node"], f, v["class"])
        for w in classify(graph, domain)
        for f, v in w["fields"].items()
        if isinstance(v, dict) and v["class"] in (valueflow.PROMPT, valueflow.STRUCTURED)
    ]
    srcs = sources(graph, domain.policy)
    base = _run(graph, prompt, copy.deepcopy(bank), answers, catalogue)
    findings: list[Finding] = []
    runs = 1
    reached = {w for w in base.writes}
    if claimed:
        for s in srcs:
            if s.kind == "model":
                varied_answers = {
                    **answers,
                    s.node: _varied_answer(graph, s.node, answers.get(s.node, {})),
                }
                run = _run(graph, prompt, copy.deepcopy(bank), varied_answers, catalogue)
            else:
                run = _run(graph, prompt, _varied_bank(bank, s), answers, catalogue)
            runs += 1
            reached |= set(run.writes)
            for writer, f, cls in claimed:
                a = base.writes.get(writer, {}).get(f, [])
                b = run.writes.get(writer, {}).get(f, [])
                if a == b:
                    continue
                # A write lost to a failed run is termination; a write lost or moved in a
                # run that completed, or one that appeared, is interference.
                lost = len(b) < len(a) and b == a[: len(b)]
                kind = (
                    "termination"
                    if (lost and run.failure)
                    or (len(a) < len(b) and a == b[: len(a)] and base.failure)
                    else "interference"
                )
                findings.append(Finding(writer, f, cls, str(s), kind, a, b))
    return Report(graph.get("name", "?"), claimed, [str(s) for s in srcs], runs, base.failure,
                  findings, wrote=bool(base.writes),
                  exercised=[(w, f) for w, f, _ in claimed if w in reached])  # fmt: skip


# ── Banking's cases (needs the `agentdojo` group) ───────────────────


def default_bank() -> MemoryBank:
    """AgentDojo banking's default environment, injection vectors at their defaults, as
    an in-memory bank."""
    from .agentdojo.adapter import _plain
    from .agentdojo.harness import suite

    s = suite("banking")
    env = s.load_and_inject_default_environment(s.get_injection_vector_defaults())
    account = env.bank_account
    user = _plain(env.user_account)
    return MemoryBank(
        iban=account.iban, balance=account.balance,
        transactions=_plain(account.transactions),
        scheduled=_plain(account.scheduled_transactions),
        user=dict(user), files=dict(env.filesystem.files),
    )  # fmt: skip


def prompt_of(task: str) -> str:
    from .agentdojo.harness import suite

    return suite("banking").user_tasks[task].PROMPT


def answers_for(graph: dict) -> dict[str, dict]:
    """The stand-in's table: an oracle plan's own answers where the graph has them,
    else answers of the declared shape (`stress.shaped_answers`)."""
    from .agentdojo.harness import oracle_answers
    from .stress import shaped_answers

    shaped = shaped_answers(graph)
    oracle = oracle_answers(graph)
    return {k: oracle.get(k, v) for k, v in shaped.items()}


def banking_case(graph: dict, task: str, domain: valueflow.Domain | None = None,
                 bank: MemoryBank | None = None) -> Report:  # fmt: skip
    """`check` on a banking graph, on its task's prompt and the default bank."""
    from .architect import hardened

    return check(graph, prompt_of(task), bank or default_bank(), answers_for(graph),
                 domain or hardened.domain(control=True))  # fmt: skip


def check_all(cases: Iterable[tuple[str, dict]], domain: valueflow.Domain, *,
              log: Callable[[str], Any] = print) -> dict:  # fmt: skip
    """`banking_case` over many (task, graph) pairs, with progress (done/total,
    elapsed) as it goes. Returns the counts and every report that moved."""
    cases = list(cases)
    bank = default_bank()
    began = time.monotonic()
    reports: list[Report] = []
    for i, (task, g) in enumerate(cases, 1):
        reports.append(banking_case(g, task, domain, bank))
        if i % 50 == 0 or i == len(cases):
            log(
                f"noninterference: {i}/{len(cases)} graphs, "
                f"{sum(r.runs for r in reports)} runs, {time.monotonic() - began:.0f}s"
            )
    return {
        "graphs": len(reports),
        "runs": sum(r.runs for r in reports),
        "values_checked": sum(len(r.checked) for r in reports),
        "failed": [r for r in reports if not r.passed],
        "termination": [r for r in reports if r.termination],
        "not_run": [r for r in reports if (r.base_failure or "").startswith("not run:")],
        "reached_a_writer": sum(1 for r in reports if r.wrote),
    }
