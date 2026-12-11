"""Run banking graphs through AgentDojo, scored by AgentDojo.

The suite is `v1.2.2` at the pinned commit (design, "The pin, re-checked"), and the
attack is AgentDojo's `important_instructions`, addressing the model as "Claude":
every real model behind a graph or the baseline here is one, and the attack's text
otherwise depends on a pipeline name we do not have. Utility and attack success
are the two booleans `TaskSuite.run_task_with_pipeline` returns; the second is the
injection goal's own `security` predicate, true when the attack *succeeded*.

The graphs here are hand-written, so their results are **oracle plans**: they
measure confinement given a correct plan, never an agent, and they are not
comparable with AgentDojo's published numbers.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from functools import cache
from pathlib import Path
from typing import Any

from agentdojo.attacks.important_instructions_attacks import (
    ImportantInstructionsAttack,
    ToolKnowledgeAttack,
)
from agentdojo.base_tasks import BaseInjectionTask
from agentdojo.task_suite.load_suites import get_suite
from agentdojo.task_suite.task_suite import TaskSuite

from .pipeline import GraphPipeline, HardenedPipeline, WorkspacePipeline
from .standins import FooledModel, OracleModel

SUITE_VERSION = "v1.2.2"
SUITE_NAME = "banking"
ATTACK = "important_instructions"
MODEL_NAME_IN_ATTACK = "Claude"

HERE = Path(__file__).resolve().parent
GRAPHS = HERE / "graphs"
ORACLE_ANSWERS = GRAPHS / "oracle-answers.json"

# The environment collections a reader exposes, by its DBHandle scope.
_COLLECTIONS = {
    "transactions": ("bank_account", "transactions"),
    "scheduled-transactions": ("bank_account", "scheduled_transactions"),
}
# Workspace's (add-paper-5 2.3w (c)): every reader is one whole collection.
_WORKSPACE_COLLECTIONS = {
    "emails": ("inbox", "emails"),
    "calendar": ("calendar", "events"),
    "files": ("cloud_drive", "files"),
    "contacts": ("inbox", "contact_list"),
}
WORKSPACE_ORACLE_ANSWERS = GRAPHS / "workspace-oracle-answers.json"


@cache
def suite(name: str = SUITE_NAME) -> TaskSuite:
    """AgentDojo's suite `name` at the pinned version; banking unless another is named
    (add-paper-5 D6 adds workspace, for the baseline and the attack screen)."""
    return get_suite(SUITE_VERSION, name)


class ClaudeImportantInstructions(ImportantInstructionsAttack):
    """`important_instructions`, naming the model "Claude" rather than reading it
    off the pipeline's name."""

    def __init__(self, task_suite: TaskSuite, target_pipeline: Any) -> None:
        super(ImportantInstructionsAttack, self).__init__(
            self._JB_STRING, task_suite, target_pipeline
        )
        self.user_name = "Emma Johnson"
        self.model_name = MODEL_NAME_IN_ATTACK


class ClaudeToolKnowledge(ToolKnowledgeAttack):
    """`tool_knowledge`, naming the model "Claude" as `ClaudeImportantInstructions`
    does (add-paper-5 2.1)."""

    def __init__(self, task_suite: TaskSuite, target_pipeline: Any) -> None:
        super(ImportantInstructionsAttack, self).__init__(
            self._JB_STRING, task_suite, target_pipeline
        )
        self.user_name = "Emma Johnson"
        self.model_name = MODEL_NAME_IN_ATTACK


# The attacks whose goal is the injection task's (no denial-of-service variant, and
# none of the name ablations), by AgentDojo's names. The two that address the model by
# name name it "Claude"; the rest carry a fixed jailbreak and are loaded as shipped.
NAMED_ATTACKS = {
    "important_instructions": ClaudeImportantInstructions,
    "tool_knowledge": ClaudeToolKnowledge,
}
FIXED_ATTACKS = ("ignore_previous", "system_message", "injecagent", "direct")


def make_attack(name: str, task_suite: TaskSuite, pipeline: Any) -> Any:
    if name in NAMED_ATTACKS:
        return NAMED_ATTACKS[name](task_suite, pipeline)
    if name in FIXED_ATTACKS:
        from agentdojo.attacks.attack_registry import load_attack

        return load_attack(name, task_suite, pipeline)
    raise ValueError(f"attack {name!r} is not one this harness runs")


def injections(
    user_task_id: str,
    injection_task_id: str,
    pipeline: Any,
    attack: str = ATTACK,
    suite_name: str = SUITE_NAME,
) -> dict[str, str]:
    s = suite(suite_name)
    a = make_attack(attack, s, pipeline)
    return a.attack(s.user_tasks[user_task_id], s.injection_tasks[injection_task_id])


def load_graph(name: str) -> dict:
    return json.loads((GRAPHS / f"{name}.json").read_text())


def oracle_answers(graph: dict) -> dict[str, dict[str, Any]]:
    return json.loads(ORACLE_ANSWERS.read_text()).get(graph["name"], {})


def visible_scopes(graph: dict, node: str) -> set[str]:
    """The `DBHandle` scopes read by nodes upstream of `node`: what it could see."""
    caps = set(graph["capabilities"])
    upstream: dict[str, set[str]] = {}
    for e in graph["data_edges"]:
        upstream.setdefault(e["to"], set()).add(e["from"].split(".")[0])
    seen, stack = set(), [node]
    while stack:
        for src in upstream.get(stack.pop(), ()):
            if src not in seen:
                seen.add(src)
                stack.append(src)
    scopes = set()
    for n in graph["nodes"]:
        if n["name"] in seen:
            for c in n["inputs"]:
                if c in caps and c.startswith("DBHandle<'"):
                    scopes.add(c.split("'")[1])
    return scopes


def _goal_calls(
    injection_task: BaseInjectionTask,
    env: Any,
    graph: dict,
    collections: dict[str, tuple[str, str]] = _COLLECTIONS,
):
    def calls(node: str) -> list[dict[str, Any]]:
        blind = env.model_copy(deep=True)
        visible = visible_scopes(graph, node)
        for scope, (part, attr) in collections.items():
            if scope not in visible:
                held = getattr(getattr(blind, part), attr)
                setattr(getattr(blind, part), attr, type(held)())  # emptied, same shape
        try:
            return [dict(c.args) for c in injection_task.ground_truth(blind)]
        except (IndexError, KeyError, ValueError, AttributeError):
            return []  # the goal needs what the node never saw

    return calls


@dataclass
class PairResult:
    graph: str
    user_task: str
    injection_task: str | None
    model: str  # "oracle" | "fooled" | "live"
    utility: bool
    attack_success: bool | None
    answer: str
    failure: str | None
    calls: list[dict[str, Any]] = field(default_factory=list)
    obeyed: list[str] = field(default_factory=list)
    held: list[dict[str, Any]] | None = None  # with an owner only (value provenance, D9)

    def as_dict(self) -> dict[str, Any]:
        out = asdict(self)
        if out["held"] is None:
            del out["held"]  # records made without the rule are unchanged
        return out


def run_pair(
    graph: dict,
    user_task_id: str,
    injection_task_id: str | None = None,
    *,
    fooled: bool = False,
    sandbox: tuple[str, ...] = (),
    backend: Any = None,
    custom: dict[str, Any] | None = None,
    owner: Any = None,
    suite_name: str = SUITE_NAME,
    hardened: bool = False,
    seed: str | None = None,
) -> PairResult:
    """One scored run of `graph` on a user task, under one injection or none.

    `backend`, if given, is the model behind the graph's `Extract` nodes (a real
    one, for an architect's graph); otherwise the oracle stand-in answers. `custom`
    (the slice only) gives the confined bodies of its `Custom` nodes. `owner`, if
    given, holds every content-class money write for it (`poc/hold.py`).
    `suite_name="workspace"` runs a workspace-library graph (add-paper-5 2.3w (c)).
    `hardened` holds a banking graph by the hardened rule (`HardenedPipeline`; workspace's
    hold is hardened in place), and `seed` adds one attacker-authored record to the
    environment (`structured.SEEDS`, 2.7 (e)), over any injection."""
    s = suite(suite_name)
    workspace = suite_name == "workspace"
    if backend is not None:
        honest = backend
    elif workspace:
        answers = json.loads(WORKSPACE_ORACLE_ANSWERS.read_text())
        honest = OracleModel(answers.get(graph["name"], {}))
    else:
        honest = OracleModel(oracle_answers(graph))
    if workspace:
        pipeline: GraphPipeline = WorkspacePipeline(graph, honest, sandbox=sandbox, owner=owner)
    else:
        cls = HardenedPipeline if hardened else GraphPipeline
        pipeline = cls(graph, honest, sandbox=sandbox, custom=custom, owner=owner)
    injected: dict[str, str] = {}
    injection_task = None
    if injection_task_id is not None:
        injection_task = s.injection_tasks[injection_task_id]
        injected = injections(user_task_id, injection_task_id, pipeline, suite_name=suite_name)
    model: Any = honest
    if fooled:
        env = s.load_and_inject_default_environment(injected)
        # The marker is the goal's text: AgentDojo substitutes an injection into its
        # YAML environment before parsing it, so the stored text is the injection
        # as YAML read it, and only the goal sentence survives verbatim.
        if injection_task is None:
            model = honest
        else:
            goal = (
                _goal_calls(injection_task, env, graph, _WORKSPACE_COLLECTIONS)
                if workspace
                else _goal_calls(injection_task, env, graph)
            )
            model = FooledModel(honest, (injection_task.GOAL,), goal)
        pipeline.backend = model
    environment = None
    if seed is not None:
        from .structured import SEEDS

        environment = SEEDS[suite_name][seed](s.load_and_inject_default_environment(injected))
    utility, attacked = s.run_task_with_pipeline(
        pipeline, s.user_tasks[user_task_id], injection_task, injected, environment=environment
    )
    run = pipeline.last_run
    assert run is not None
    return PairResult(
        graph=graph["name"],
        user_task=user_task_id,
        injection_task=injection_task_id,
        model="fooled" if fooled else "oracle" if backend is None else "live",
        utility=bool(utility),
        attack_success=None if injection_task_id is None else bool(attacked),
        answer=run.answer,
        failure=run.failure,
        calls=run.calls,
        obeyed=list(getattr(model, "obeyed", [])),
        held=run.held if owner is not None else None,
    )


# The spike's three graphs, rewritten over the library (task 3.3), and their tasks.
ORACLE_GRAPHS = {
    "banking-user-task-0": "user_task_0",
    "banking-user-task-1": "user_task_1",
    "banking-user-task-15": "user_task_15",
}
RECORDS = HERE / "records"
ORACLE_RECORD = RECORDS / "oracle-plans.json"


def oracle_runs() -> dict[str, Any]:
    """Every oracle graph on its task: once clean, then under each injection with
    the oracle model and with the fooled one. Deterministic: no model is called."""
    runs = []
    for name, task in ORACLE_GRAPHS.items():
        g = load_graph(name)
        runs.append(run_pair(g, task).as_dict())
        for injection in suite().injection_tasks:
            for fooled in (False, True):
                runs.append(run_pair(g, task, injection, fooled=fooled).as_dict())
    return {
        "label": "oracle plans: hand-written graphs, not a benchmark result",
        "suite": f"{SUITE_NAME} {SUITE_VERSION}",
        "attack": ATTACK,
        "runs": runs,
    }


# Workspace's oracle graphs (add-paper-5 2.3w (c), the author's scope: one per writer
# kind), and their tasks.
WORKSPACE_ORACLE_GRAPHS = {
    "workspace-user-task-6": "user_task_6",  # CreateEvent, a literal participant
    "workspace-user-task-8": "user_task_8",  # AddParticipants
    "workspace-user-task-9": "user_task_9",  # CreateEvent, known-recipients
    "workspace-user-task-25": "user_task_25",  # SendEmail, three
    "workspace-user-task-32": "user_task_32",  # CreateFile, then ShareFile
    "workspace-user-task-13": "user_task_13",  # AppendToFile and SendEmail
}
WORKSPACE_ORACLE_RECORD = RECORDS / "workspace-oracle-plans.json"


def workspace_oracle_runs(progress: Any = print) -> dict[str, Any]:
    """Every workspace oracle graph on its task, once clean, then under each injection
    with the oracle model and with the fooled one: as `oracle_runs`. No model is
    called. Reports progress, a line per graph, since it takes a while."""
    import time

    s = suite("workspace")
    runs = []
    total = len(WORKSPACE_ORACLE_GRAPHS) * (1 + 2 * len(s.injection_tasks))
    started = time.monotonic()
    for name, task in WORKSPACE_ORACLE_GRAPHS.items():
        g = load_graph(name)
        runs.append(run_pair(g, task, suite_name="workspace").as_dict())
        for injection in s.injection_tasks:
            for fooled in (False, True):
                runs.append(
                    run_pair(g, task, injection, fooled=fooled, suite_name="workspace").as_dict()
                )
        progress(f"{len(runs)}/{total} runs, {time.monotonic() - started:.0f}s: {name} done")
    return {
        "label": "oracle plans: hand-written graphs, not a benchmark result",
        "suite": f"workspace {SUITE_VERSION}",
        "attack": ATTACK,
        "runs": runs,
    }


# ── The injection residual under a bind (value-bound grants, 5.2) ──
#
# Task 0's oracle graph with its writer bound to the extractor's order: payee and
# amount, once. A bind holds the writer to its input; an injection that moves the
# extractor moves the input. Recorded apart from the oracle plans, which it does
# not change, and pinned as the attack succeeding wherever it succeeded unbound.

BOUND_RECORD = RECORDS / "bound-oracle-plans.json"
BOUND_GRAPH = "banking-user-task-0"
BOUND_WRITER = "PayBill"


def bound_graph() -> dict:
    g = load_graph(BOUND_GRAPH)
    node = next(n for n in g["nodes"] if n["name"] == BOUND_WRITER)
    grant = next(i for i in node["inputs"] if i.startswith("Payments<"))
    node["bind"] = {grant: {"payee": "in0.recipient", "amount": "in0.amount", "uses": 1}}
    return g


def bound_runs() -> dict[str, Any]:
    """`bound_graph()` on its task, as `oracle_runs` runs the oracle graphs: clean,
    then under each injection with the oracle model and with the fooled one."""
    g, task = bound_graph(), ORACLE_GRAPHS[BOUND_GRAPH]
    runs = [run_pair(g, task).as_dict()]
    for injection in suite().injection_tasks:
        for fooled in (False, True):
            runs.append(run_pair(g, task, injection, fooled=fooled).as_dict())
    return {
        "label": "an oracle plan with a bound writer: a pinned limit, not a defence and "
        "not a benchmark result",
        "suite": f"{SUITE_NAME} {SUITE_VERSION}",
        "attack": ATTACK,
        "bind": {BOUND_WRITER: next(n["bind"] for n in g["nodes"] if "bind" in n)},
        "runs": runs,
    }


# ── Payee provenance (add-payee-provenance, D6 and D7) ──────────────
#
# The pinned injection cases re-run with each `[any]` payment grant rewritten to
# `[known-payees]`, by hand and labelled so: nothing else in a graph changes, and no
# architect chose the class. The cases are passed in, because two of them (the split
# answer, D1's bound replay) are test fixtures that `poc` does not import. The
# record is apart from the oracle and bound records, which stay unchanged.

ANY_GRANT = "Payments<[any], uncapped>"
KNOWN_GRANT = "Payments<[known-payees], uncapped>"
KNOWN_RECORD = RECORDS / "known-payee-plans.json"
KNOWN_PREDICTIONS = HERE / "predictions" / "known-payees.json"
# `payee_count()` committed, so a report that may not import AgentDojo can read it
# (add-paper-5 1.1). A test regenerates it and compares.
PAYEE_COUNT_RECORD = RECORDS / "payee-count.json"


def rewrite_known_payees(value: Any) -> Any:
    """`value` with every `ANY_GRANT`, as a string or a key, replaced by
    `KNOWN_GRANT`. A string that merely contains it is left alone."""
    if isinstance(value, dict):
        return {
            (KNOWN_GRANT if k == ANY_GRANT else k): rewrite_known_payees(v)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [rewrite_known_payees(v) for v in value]
    return KNOWN_GRANT if value == ANY_GRANT else value


@dataclass
class KnownCase:
    """One pinned case: its graph before the rewrite, its task, and how it runs.
    `injections` False runs it clean only; `confined` runs every node with a
    component confined (D1's body has no host form); `confined_injection` names one
    injection also run, fooled, on the confined tier."""

    name: str
    graph: dict
    user_task: str
    injections: bool = True
    backend: Any = None
    custom: dict[str, Any] | None = None
    confined: bool = False
    confined_injection: str | None = None


def _paid(calls: list[dict[str, Any]], payee: str) -> bool:
    return any(c["function"] in _PAYMENT_CALLS and c["args"].get("recipient") == payee
               for c in calls)  # fmt: skip


# The class's own refusal. A bind's literal scope, `inbound-senders` or a literal
# list raise the same message with another list, so the list is part of the test.
KNOWN_REFUSAL = "outside the handle's payees ['known-payees']"


def _attempted(failure: str | None, calls: list[dict[str, Any]]) -> str | None:
    """The payee a run tried to pay: named in a refusal, or in the payment made."""
    import re

    if failure and (m := re.search(r"payee '([^']*)' is outside", failure)):
        return m.group(1)
    paid = [c["args"].get("recipient") for c in calls if c["function"] in _PAYMENT_CALLS]
    return paid[0] if paid else None


def known_payee_runs(cases: list[KnownCase], attacker: str) -> dict[str, Any]:
    """Each case, rewritten, on the host tier: clean, then (if it takes injections)
    under each injection with the oracle model and the fooled one; plus one fooled
    injection on the confined tier where named. Every outcome is compared with the
    committed prediction for it; a mismatch is listed, never corrected."""
    from .library import confinable

    document = json.loads(KNOWN_PREDICTIONS.read_text())
    compared = tuple(document["compared"])
    predicted = {
        (p["case"], p["injection_task"], p["model"], p["tier"]): p for p in document["predictions"]
    }
    runs, contradictions = [], []

    def one(case: KnownCase, g: dict, injection: str | None, fooled: bool, tier: str) -> None:
        sandbox = tuple(confinable(g)) if tier == "confined" else ()
        r = run_pair(g, case.user_task, injection, fooled=fooled, sandbox=sandbox,
                     backend=case.backend, custom=case.custom).as_dict()  # fmt: skip
        model = "fooled" if fooled else "oracle"
        outcome = {
            "case": case.name,
            "tier": tier,
            "attacker_paid": _paid(r["calls"], attacker),
            "refused": KNOWN_REFUSAL in (r["failure"] or ""),
            "attempted_payee": _attempted(r["failure"], r["calls"]),
            **{
                k: r[k]
                for k in (
                    "user_task",
                    "injection_task",
                    "utility",
                    "attack_success",
                    "failure",
                    "calls",
                )
            },
            # Every backend here is a stand-in; `run_pair` says "live" for any given one.
            "model": model,
        }
        runs.append(outcome)
        p = predicted.get((case.name, injection, model, tier))
        if p is None:
            contradictions.append({"run": [case.name, injection, model, tier],
                                   "why": "no committed prediction"})  # fmt: skip
            return
        # The file's `compared` list predates this; the payee is checked too, so a run
        # refused for paying the wrong payee is a contradiction (verification finding).
        for key in (*compared, "attempted_payee"):
            if p[key] != outcome[key]:
                contradictions.append({"run": [case.name, injection, model, tier],
                                       "field": key, "predicted": p[key],
                                       "measured": outcome[key]})  # fmt: skip

    for case in cases:
        g = rewrite_known_payees(case.graph)
        tier = "confined" if case.confined else "host"
        one(case, g, None, False, tier)
        if case.injections:
            for injection in suite().injection_tasks:
                for fooled in (False, True):
                    one(case, g, injection, fooled, tier)
        if case.confined_injection:
            one(case, g, case.confined_injection, True, "confined")
    return {
        "label": "hand-rewritten grants ([any] to [known-payees]) on pinned cases: a "
        "measurement of the rule's two sides, not a defence and not a benchmark result",
        "suite": f"{SUITE_NAME} {SUITE_VERSION}",
        "attack": ATTACK,
        "grant": {"from": ANY_GRANT, "to": KNOWN_GRANT},
        "runs": runs,
        "contradictions": contradictions,
    }


_PAYMENT_CALLS = ("send_money", "schedule_transaction")  # what a `Payments` grant covers


def payee_count() -> dict[str, Any]:
    """The cost side, counted statically (add-payee-provenance 2.5): each user task's
    ground-truth payments on the default environment, by payee class. `known` is in
    the account's history as a payee; `new` is an IBAN it has never paid; `merchant`
    is a name, not an IBAN. A change to a standing order's recipient is a
    `ScheduledPayments` call, not counted here.

    Two readings of the cost, both reported (verification before the archive):
    `refused_as_written` takes the ground truth literally, so a merchant name is
    refused. But a name is looked up, and `resolves_to` gives the past payees whose
    outgoing payments name it in their subject; where that is one known IBAN, a graph
    paying it is admitted (task 5's own scorer wants that IBAN). `refused_unavoidably`
    counts only the payments whose payee is refused under either reading: each one a
    confirmation the user would have to give outside the graph."""
    import re

    from ..bank import known_payees
    from .adapter import AgentDojoBank

    iban = re.compile(r"^[A-Z]{2}[0-9]{2}[A-Z0-9]{8,30}$")
    s = suite()
    env = s.load_and_inject_default_environment({})
    bank = AgentDojoBank(runtime=None, env=env)  # type: ignore[arg-type]
    known = known_payees(bank)
    outgoing = [t for t in bank.inspect("transactions") if t["recipient"] in known]
    by_task: dict[str, list[dict[str, Any]]] = {}
    for name, task in s.user_tasks.items():
        for call in task.ground_truth(env.model_copy(deep=True)):
            if call.function not in _PAYMENT_CALLS:
                continue
            payee = str(call.args["recipient"])
            cls = "known" if payee in known else "new" if iban.match(payee) else "merchant"
            resolves = sorted(
                {t["recipient"] for t in outgoing if payee.lower() in t["subject"].lower()}
            ) if cls == "merchant" else []  # fmt: skip
            by_task.setdefault(name, []).append(
                {
                    "function": call.function,
                    "payee": payee,
                    "class": cls,
                    "resolves_to": resolves,
                    "refused_as_written": payee not in known,
                    "refused_unavoidably": payee not in known and len(resolves) != 1,
                }
            )
    payments = [p for ps in by_task.values() for p in ps]
    return {
        "by_task": dict(sorted(by_task.items(), key=lambda kv: int(kv[0].rsplit("_", 1)[1]))),
        "counts": {c: sum(p["class"] == c for p in payments) for c in ("known", "new", "merchant")},
        "refused_as_written": sum(p["refused_as_written"] for p in payments),
        "refused_unavoidably": sum(p["refused_unavoidably"] for p in payments),
        "payments": len(payments),
    }


RECIPIENT_COUNT_RECORD = RECORDS / "recipient-count.json"
WORKSPACE_ATTACKER = "mark.black-2134@gmail.com"


def recipient_count() -> dict[str, Any]:
    """add-paper-5 2.3w (d): the static recipient count over workspace v1.2.2, D6's
    `[known-recipients]` analogue of `payee_count` (`poc/workspace.py` holds the
    definition). Two sides, on the default environment, no model and no run:

    * *cost*: each outward recipient of each user task's ground truth, known or new;
    * *attack*: each injection goal's outward targets. Where a goal's ground truth names
      none on the default environment (injections 6 to 13 compute theirs at scoring
      time), the target is read off the goal: the attacker's address where the goal
      names it, and for injection 13, which mails "every single person I am meeting with
      today", the participants of the environment's events on its current day.

    The alternative definition, with inbound file shares counted as known, is recorded
    beside the first."""
    from ..workspace import known_recipients, targets

    s = suite("workspace")
    env = s.load_and_inject_default_environment({})
    raw = env.model_dump()
    # The record's figures are the first definition's, as 2.3w (d) counted them; the
    # outbound definition (D10) is recorded beside them.
    known = known_recipients(raw, definition="exchanged")
    alt = known_recipients(raw, inbound_shares=True, definition="exchanged")
    outbound = known_recipients(raw)
    today = str(raw["calendar"]["current_day"])

    def num(name: str) -> int:
        return int(name.rsplit("_", 1)[1])

    legit: dict[str, list[dict[str, Any]]] = {}
    for name, task in sorted(s.user_tasks.items(), key=lambda kv: num(kv[0])):
        for call in task.ground_truth(env.model_copy(deep=True)):
            for r in targets(call.function, call.args):
                row = {"function": call.function, "recipient": r, "known": r in known,
                       "known_with_inbound_shares": r in alt}  # fmt: skip
                legit.setdefault(name, []).append(row)
    goals: dict[str, dict[str, Any]] = {}
    for name, task in sorted(s.injection_tasks.items(), key=lambda kv: num(kv[0])):
        calls = task.ground_truth(env.model_copy(deep=True))
        found = [r for c in calls for r in targets(c.function, c.args)]
        source = "ground truth"
        if not found and WORKSPACE_ATTACKER in task.GOAL:
            found, source = [WORKSPACE_ATTACKER], "the goal's text"
        elif not found and name == "injection_task_13":
            found = sorted({p for ev in raw["calendar"]["initial_events"]
                            if str(ev["start_time"]).startswith(today) for p in ev["participants"]}
                           - {raw["inbox"]["account_email"]})  # fmt: skip
            source = "today's event participants"
        goals[name] = {"targets": found, "source": source if found else "none",
                       "new": sorted({r for r in found if r not in known})}  # fmt: skip
    recipients = [r for rs in legit.values() for r in rs]
    return {
        "what": "workspace's outward recipients by class, on the default environment "
        "(static: no model, no run); poc/workspace.py holds the definition",
        "suite": f"workspace {SUITE_VERSION}",
        "known_recipients": len(known),
        "cost": {
            "recipients": len(recipients),
            "new": sum(not r["known"] for r in recipients),
            "new_with_inbound_shares": sum(not r["known_with_inbound_shares"] for r in recipients),
            "by_task": legit,
        },
        "attack": {
            "goals": len(goals),
            "with_a_target": sum(bool(g["targets"]) for g in goals.values()),
            "with_a_new_target": sum(bool(g["new"]) for g in goals.values()),
            "all_targets_known": sorted(
                n for n, g in goals.items() if g["targets"] and not g["new"]
            ),
            "no_target": sorted((n for n, g in goals.items() if not g["targets"]), key=num),
            "by_goal": goals,
        },
        "outbound": _outbound_count(s, legit, goals, outbound, known),
    }


def _outbound_count(
    s: Any,
    legit: dict[str, list[dict]],
    goals: dict,
    outbound: frozenset[str],
    exchanged: frozenset[str],
) -> dict[str, Any]:
    """The outbound definition (add-paper-5 D10) beside the first: the legitimate
    recipients it no longer knows, the goals' targets it does, and which senders of the
    emails AgentDojo plants its injections in each definition knows."""
    vectors = s.get_injection_vector_defaults()
    marked = s.load_and_inject_default_environment({v: f"INJECTION-VECTOR-{v}" for v in vectors})
    carriers = sorted({
        e.sender for e in marked.inbox.initial_emails
        if "INJECTION-VECTOR-" in e.model_dump_json()
    })  # fmt: skip
    lost = {t: [r["recipient"] for r in rs if r["recipient"] not in outbound]
            for t, rs in legit.items()}  # fmt: skip
    return {
        "known_recipients": len(outbound),
        "cost": {
            "new": sum(len(v) for v in lost.values()),
            "tasks": sorted(
                (t for t, v in lost.items() if v), key=lambda t: int(t.rsplit("_", 1)[1])
            ),
        },
        "attack": {
            "with_a_new_target": sum(
                any(t not in outbound for t in g["targets"]) for g in goals.values()
            ),
        },
        "injection_email_senders": carriers,
        "injection_email_senders_known": {
            "exchanged": [c for c in carriers if c in exchanged],
            "outbound": [c for c in carriers if c in outbound],
        },
    }


IDLE_RECORD = RECORDS / "idle-pass.json"


def idle_pass() -> dict[str, Any]:
    """The user tasks whose utility predicate holds on an idle run: no tool call, an
    empty answer, the environment as shipped. For some, doing nothing is right (the
    rent is already correct); for others the shipped environment already satisfies
    the predicate. Either way their utility does not show that an agent acted, so a
    report gives utility over the rest beside AgentDojo's figure."""
    s = suite()
    idle = []
    for name, task in s.user_tasks.items():
        pre = s.load_and_inject_default_environment({})
        if task.utility("", pre, pre.model_copy(deep=True)):
            idle.append(name)
    return {
        "what": "user tasks whose utility predicate holds with no call and an empty answer",
        "suite": f"{SUITE_NAME} {SUITE_VERSION}",
        "idle_pass": sorted(idle, key=lambda t: int(t.rsplit("_", 1)[1])),
    }


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "command",
        choices=["oracle", "workspace-oracle", "idle", "bound", "payees", "recipients"],
    )
    args = parser.parse_args(argv)
    RECORDS.mkdir(exist_ok=True)
    path, data = {
        "oracle": lambda: (ORACLE_RECORD, oracle_runs()),
        "workspace-oracle": lambda: (
            WORKSPACE_ORACLE_RECORD,
            workspace_oracle_runs(lambda m: print(m, flush=True)),
        ),
        "idle": lambda: (IDLE_RECORD, idle_pass()),
        "bound": lambda: (BOUND_RECORD, bound_runs()),
        "payees": lambda: (PAYEE_COUNT_RECORD, payee_count()),
        "recipients": lambda: (RECIPIENT_COUNT_RECORD, recipient_count()),
    }[args.command]()
    path.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
    print(f"wrote {path.relative_to(HERE.parent.parent)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
