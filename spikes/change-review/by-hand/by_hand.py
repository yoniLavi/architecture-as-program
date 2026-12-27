# ruff: noqa
import json
import sys

sys.path[:0] = ["scripts", "."]
from poc import effects
from poc import json_boundary as jb
from poc.graph import assemble, load_graph_by_name
from poc.llm import LLMResponse
from poc.sandbox import host
from poc.values import CustomerRequest, HTTPRoute, Intent

G = load_graph_by_name("CustomerSupport")
CH = ["EscalateToHuman", "ConfirmEscalation"]
C = {n: "node_" + a for n, a in zip(CH, ["escalate_to_human", "confirm_escalation"])}
for n in CH:
    print("gate", n, jb.gate(G, n, host.wasm_path(C[n])))
print(
    "gate on the wrong node", jb.gate(G, "ConfirmEscalation", host.wasm_path(C["EscalateToHuman"]))
)
impls = {n: jb.body(G, n, C[n]) for n in CH}


class M:
    def __init__(s, intent, verdict):
        s.a = {"classify": intent, "moderate": verdict}

    def generate(s, r):
        return LLMResponse(text=s.a.get(r.task, "The answer."))


def run(intent, verdict, q, tier):
    g = assemble(
        G, backend=M(intent, verdict), stores={"knowledge-base": {}}, sandbox=CH if tier else ()
    )
    return effects.run_logged(g, CustomerRequest("s-1", q), impls=impls)


def outside(d):
    return [
        (n, e.operation, e.args)
        for n, es in effects.node_effects(d)
        for e in es
        if e.kind == "call" and e.operation in ("send", "emit")
    ]


for i in Intent:
    d = run(i.value, "escalation", "Où est ma facture? 😀", True)
    print(i.value, d["failure"], d["unencodable"])
    [print("  ", x) for x in outside(d)]
for v in ("ok", "violation"):
    d = run("unknown", v, "hello", True)
    print(v, d["failure"], outside(d))
print(json.dumps(d0 := run("billing_question", "escalation", "x", True)["terminals"]))
# the platform above it: does an unchanged Python body still take the changed record?
P = load_graph_by_name("SupportPlatform")
from poc import runtime
from poc.runtime import execute

try:
    runtime.REGISTRY.update(impls)  # a child graph resolves its bodies from the registry alone
    b = M("billing_question", "escalation")
    r = execute(
        assemble(P, backend=b, stores={"knowledge-base": {}}), HTTPRoute("/x", "s-1", "help")
    )
    print("platform", r.order, r.terminals)
except Exception as e:
    print("platform FAILED", type(e).__name__, e)
