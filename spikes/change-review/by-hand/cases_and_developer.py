# ruff: noqa
import sys
import time

sys.path[:0] = ["scripts", "."]
from pathlib import Path

from type_parser import parse_type

from poc import contracts
from poc import developer as dv
from poc import json_boundary as jb
from poc import observe_typed as ot
from poc.graph import load_graph_by_name
from poc.handles import World, provision

G = load_graph_by_name("CustomerSupport")
for n, c in (
    ("EscalateToHuman", "node_escalate_to_human"),
    ("ConfirmEscalation", "node_confirm_escalation"),
):
    node = next(x for x in G["nodes"] if x["name"] == n)
    shape = jb.python_type(parse_type(node["inputs"][0]))
    made = ot.inputs((shape,), [], 60, 1)
    t0 = time.time()
    b = jb.body(G, n, c)
    bad = 0
    msgs = set()
    ens = [contracts.parse(s) for s in node["ensures"]]
    for (v,) in made:
        h = provision(node["inputs"][1], backend=None, stores={}, world=World())
        out = b(v, h)
        contracts.check(ens, out, node=n, kind="ensures", inputs=(v,), sent=[])
    print(n, len(made), "generated cases, contracts hold, %.2fs" % (time.time() - t0), made[1])
T = dv.Target(
    "ConfirmEscalation",
    "customer-support",
    "ConfirmEscalation",
    "node_confirm_escalation",
    "confirm_escalation",
    "confirm_escalation",
    "Proofs/ConfirmEscalation.lean",
    "Proofs.confirm_escalation_holds",
    "Statements.confirm_escalation_spec",
)
E_ = dv.Target(
    "EscalateToHuman",
    "customer-support",
    "EscalateToHuman",
    "node_escalate_to_human",
    "escalate_to_human",
    "escalate_to_human",
    "Proofs/EscalateToHuman.lean",
    "Proofs.escalate_to_human_holds",
    "Statements.escalate_to_human_spec",
)
for T in (T, E_):
    print("==", T.node)

    lib = Path("proofs/cores/src/lib.rs").read_text()
    s, e = dv.section_span(lib, T.section)
    sub = dv.Submission(lib[s:e], Path("proofs/lean", T.proof).read_text())
    try:
        v = dv.gate(
            T,
            sub,
            Path("../gatework").resolve() / T.node,
            cache=Path("../gatecache").resolve(),
            until="contract",
        )
        print(v.stage, v.reason[:500])
    except BaseException as x:
        print("RAISED", type(x).__name__, str(x)[-400:])
