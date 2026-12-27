"""What each graph under obligation is held to, and how (close-missing-obligations 5.3).

    python -m poc.obligations_report        writes dist/obligations.md and .json

One line for each obligation, held in exactly one of four ways. Where one rests on several
facts, the weakest of them names the whole:

- **proved**: the kernel accepted a proof, for every input that meets its assumptions, of
  the node's core. The component on the confined tier either is that core in a shell, or is
  held to it by a differential test, and each line says which;
- **checked on the graph**: decided from the graph alone. The check is tested, by a fuzz of
  runs against its verdicts, and is not itself proved;
- **enforced in the run**: a check stops the run if it fails, and nothing says beforehand
  that it will not;
- **not held**: nothing here holds it.

It reads committed files only and calls no model.
"""

from __future__ import annotations

import copy
import json
import sys
from collections import Counter
from collections.abc import Collection, Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import graph_obligations

from . import obligations, receipts
from .obligations import cc, cl

PROVED, CHECKED, ENFORCED, UNHELD = HOW = (
    "proved",
    "checked on the graph",
    "enforced in the run",
    "not held",
)
TESTED = "decided by a check of the graph, which is tested and not proved"
RUN = "a check in the run, which stops it on a failure"


@dataclass(frozen=True)
class Row:
    """One obligation, and the one way it is held."""

    graph: str
    node: str
    kind: str  # "sends", "promise", "need", "property", "outside"
    says: str
    how: str
    why: str

    def __post_init__(self) -> None:
        if self.how not in HOW:
            raise ValueError(f"{self.how!r} is not one of {HOW}")
        if self.how == PROVED and self.kind not in ("sends", "promise"):
            raise ValueError(f"a {self.kind} is decided on the graph or in the run, never proved")


def _node(graph: Mapping[str, Any], name: str) -> dict:
    return next(n for n in graph["nodes"] if n["name"] == name)


def _lines(node: Mapping[str, Any], clause: str) -> list[str]:
    return [s.strip() for s in node.get(clause) or []]


def _link(node: str) -> str:
    """What ties the proof to the component that runs."""
    entry = json.loads((obligations.ROOT / "proofs/receipts.json").read_text())["nodes"][node]
    if entry.get("component"):
        return "of the core that the confined component is built from"
    return "of a core that a differential test holds the confined component to"


def proved_lines(graph: dict, runs: Collection[str] = ()) -> dict[str, set[str]]:
    """The promises of each node that its accepted proof covers. None of a node in `runs`,
    which runs a graph of its name and no body of its own."""
    out = {}
    for n in graph["nodes"]:
        if n["name"] in runs:
            out[n["name"]] = set()
            continue
        held = receipts.receipt(graph, n["name"])["guaranteed"]
        out[n["name"]] = {h["subject"].strip() for h in held if h["how"] == receipts.PROVED}
    return out


def _met(graph: dict, children: dict[str, dict]) -> set[tuple[str, str]]:
    """The needs that the contracts before them imply, on every edge that brings the value."""
    verdicts: dict[tuple[str, str], set[str]] = {}
    for f in cc.check(graph, children):
        if f.source is not None:
            verdicts.setdefault((f.node, f.contract.strip()), set()).add(f.verdict)
    return {k for k, v in verdicts.items() if v == {cc.IMPLIED}}


def met_by_proofs(
    graph: dict, children: dict[str, dict], proved: Mapping[str, set[str]]
) -> set[tuple[str, str]]:
    """The needs implied by proved promises alone. A proof speaks of inputs that meet its
    node's needs, so its promises count only once those needs are met by proofs too."""
    strong: set[tuple[str, str]] = set()
    while True:
        kept = copy.deepcopy(graph)
        for n in kept["nodes"]:
            sure = all((n["name"], need) in strong for need in _lines(n, "requires"))
            n["ensures"] = [s for s in _lines(n, "ensures") if sure and s in proved[n["name"]]]
        found = set()
        for n in graph["nodes"]:
            for need in _lines(n, "requires"):
                # Alone, so that no other need, kept only by the run, is a fact here.
                one = copy.deepcopy(kept)
                for m in one["nodes"]:
                    m["requires"] = [need] if m["name"] == n["name"] else []
                if (n["name"], need) in _met(one, children):
                    found.add((n["name"], need))
        if found <= strong:
            return strong
        strong |= found


def rows(
    graph: dict,
    graphs: Mapping[str, dict],
    exempt: Mapping[str, str],
    proved: Mapping[str, set[str]] | None = None,
) -> list[Row]:
    name = graph["name"]
    children = {n: g for n, g in graphs.items() if n != name}
    proved = proved if proved is not None else proved_lines(graph, children)
    met, sure = _met(graph, children), met_by_proofs(graph, children, proved)
    out: list[Row] = []

    def need(node: str, line: str) -> tuple[str, str]:
        if (node, line) in sure:
            return CHECKED, (
                f"implied by proved promises before it; {TESTED}; where a body before it runs on "
                "the host tier, enforced in the run"
            )
        if (node, line) in met:
            return ENFORCED, "implied by promises before it, not all of them proved, so " + RUN
        return ENFORCED, "nothing before it implies it; " + RUN

    for node, grants in obligations.outward(graph, graphs).items():
        held = PROVED
        if reason := exempt.get(f"{name}.{node}"):
            held, why = UNHELD, f"exempt from proof: {reason}"
        elif node in children or not receipts.receipt(graph, node)["proof"]:
            held, why = UNHELD, "neither proved nor exempt"
        else:
            stater = next(n for n in graph["nodes"] if n["name"] == node)
            lines = [cl.parse(s) for s in _lines(stater, "ensures")]
            stated = any(x.calls for x in lines)
            host = "only what the graph's lines say of it, in the run" if stated else "not held"
            why = f"{_link(node)}; on the host tier, {host}"
        out.append(
            Row(name, node, "sends", f"what it sends or writes by {', '.join(grants)}", held, why)
        )
    for n in graph["nodes"]:
        # A proof speaks of inputs that meet the node's needs, so it is worth what they are.
        weak = [s for s in _lines(n, "requires") if need(n["name"], s)[0] == ENFORCED]
        for line in _lines(n, "ensures"):
            if line in proved[n["name"]] and weak:
                why = f"proved given `{'` and `'.join(weak)}`, which only the run enforces"
                out.append(Row(name, n["name"], "promise", line, ENFORCED, why))
            elif line in proved[n["name"]]:
                why = f"{_link(n['name'])}; on the host tier, enforced in the run"
                out.append(Row(name, n["name"], "promise", line, PROVED, why))
            else:
                out.append(Row(name, n["name"], "promise", line, ENFORCED, RUN))
        for line in _lines(n, "requires"):
            out.append(Row(name, n["name"], "need", line, *need(n["name"], line)))
    for p in graph["obligations"].get("properties", []):
        why = f"{TESTED}; it says that the port was passed, not that what passed it was right"
        says = f"runs only after {p['after']}"
        out.append(Row(name, p["node"], "property", says, CHECKED, why))
    for n in graph["nodes"]:
        for i in n["inputs"]:
            if i in graph["capabilities"] and i.startswith("HTTPClient<"):
                out.append(Row(name, n["name"], "outside", "what it fetches is marked",
                               CHECKED, TESTED))  # fmt: skip
    for value, is_outside in graph["obligations"]["outside"].items():
        if is_outside:
            out.append(Row(name, "(input)", "outside", f"{value} is marked where it enters",
                           CHECKED, TESTED))  # fmt: skip
        else:
            out.append(Row(name, "(input)", "outside", f"{value} is not from outside", UNHELD,
                           "taken on the graph's word"))  # fmt: skip
    return out


def sending(graph: dict, graphs: Mapping[str, dict]) -> list[dict]:
    """For each node that acts outside: what the graph says of its calls, and what it leaves
    unsaid. A clause added at the gate may still speak of the rest: it is proved where the
    node is, and the graph does not say it."""
    bindings = json.loads((obligations.ROOT / "proofs/lean/nodes.json").read_text())["nodes"]
    out = []
    for node in obligations.outward(graph, graphs):
        n = _node(graph, node)
        by_hand = []
        if node not in graphs and receipts.receipt(graph, node)["proof"]:
            by_hand = [s["prose"] for s in bindings[node]["supplement"] if s.get("sends")]
        out.append(
            {
                "node": node,
                "says": [s for s in _lines(n, "ensures") if cl.parse(s).calls is not None],
                "unsaid": graph_obligations.unsaid(graph, n),
                "by_hand": by_hand,
            }
        )
    return out


def by_declaration(graph: dict) -> list[str]:
    """What the graph is trusted about, with nothing here that checks it."""
    out = []
    for n in graph["nodes"]:
        for i in n["inputs"]:
            if i in graph["capabilities"] and i.startswith(("StateHandle<", "DBHandle<")):
                out.append(
                    f"{n['name']} reads {i}, and what it reads is not marked as from outside"
                )
        if n.get("discharges_trust"):
            out.append(f"{n['name']} may raise trust, and nothing checks that it earns it")
    return out


def proofs(graph: dict, runs: Collection[str] = ()) -> list[dict]:
    """For each proved node: what it states beyond the graph's own lines, what it assumes,
    and what links it to what runs."""
    out = []
    for n in graph["nodes"]:
        r = receipts.receipt(graph, n["name"])
        if r["proof"] and n["name"] not in runs:
            beyond = [
                h["detail"].rpartition(" [")[0]
                for h in r["guaranteed"]
                if h["how"] == receipts.PROVED and "[from the graph]" not in h["detail"]
            ]
            out.append({"node": n["name"], "theorem": r["proof"]["theorem"],
                        "beyond": beyond,
                        "assumes": r["assumed"], "link": r["trusted"][1],
                        "holes": r["holes"]})  # fmt: skip
    return out


def report(graphs: Mapping[str, dict] | None = None) -> dict:
    live = graphs if graphs is not None else obligations.live_graphs()
    exempt = json.loads((obligations.ROOT / obligations.EXEMPTIONS).read_text())["nodes"]
    out: dict[str, Any] = {"graphs": {}}
    for name, g in sorted(live.items()):
        if "obligations" not in g:
            continue
        rs = rows(g, live, exempt)
        out["graphs"][name] = {
            "rows": [asdict(r) for r in rs],
            "counts": {h: Counter(r.how for r in rs)[h] for h in HOW},
            "sending": sending(g, live),
            "by_declaration": by_declaration(g),
            "proofs": proofs(g, live),
        }
    return out


def render(data: dict) -> str:
    def cell(s: str) -> str:
        return s.replace("|", "\\|")

    out = [
        "# What each graph is held to, and how",
        "",
        "Generated by `poc/obligations_report.py`. Each obligation is held in one of four ways,",
        "and the weakest fact it rests on decides which:",
        "",
        "- **proved**: for every input that meets the proof's assumptions, of the node's core. The",
        "  component on the confined tier either is built from that core, or is held to it by a",
        "  differential test on generated inputs. On the host tier nothing is proved, and only",
        "  the run's checks hold.",
        "- **checked on the graph**: decided from the graph alone, by a check that is tested and",
        "  not itself proved.",
        "- **enforced in the run**: a check stops the run on a failure. Nothing says beforehand",
        "  that it will pass.",
        "- **not held**: nothing here holds it.",
        "",
        "A proof says that a node does what its statement says. It does not say that this is the",
        "right thing to do, or that a model judged well.",
    ]
    for name, g in data["graphs"].items():
        counts = ", ".join(f"{n} {how}" for how, n in g["counts"].items() if n)
        out += ["", f"## {name}", "", f"{len(g['rows'])} obligations: {counts}.", "",
                "| Node | Obligation | Held | Why |", "|---|---|---|---|"]  # fmt: skip
        for r in g["rows"]:
            says = r["says"] if r["kind"] in ("sends", "property", "outside") else f"`{r['says']}`"
            out.append(
                f"| {r['node']} | {r['kind']}: {cell(says)} | {r['how']} | {cell(r['why'])} |"
            )
        if g["sending"]:
            out += [
                "",
                "What each node sends, in the graph's own lines, and what they leave unsaid:",
            ]
        for s in g["sending"]:
            out += ["", f"**{s['node']}**", ""]
            out += [f"- `{line}`" for line in s["says"]] or ["- The graph says nothing of it."]
            if s["unsaid"]:
                out.append(f"- Not said in the graph: {'; '.join(s['unsaid'])}.")
            out += [
                f"- Added by hand at the gate, and proved: {h.rstrip('.')}." for h in s["by_hand"]
            ]
        if g["by_declaration"]:
            out += ["", "Trusted by declaration only:", ""]
            out += [f"- {s}." for s in g["by_declaration"]]
        if g["proofs"]:
            out += [
                "",
                "What each proof states beyond the lines above, what it assumes, and what links it",
                "to the code that runs:",
            ]
        for p in g["proofs"]:
            out += ["", f"**{p['node']}** (`{p['theorem']}`)", ""]
            out += [f"- {s.rstrip('.')}." for s in p["beyond"]]
            out += [f"- {a.rstrip('.')}." for a in p["assumes"]] or ["- Assumes nothing."]
            out.append(f"- Linked by {p['link'].removeprefix('the link from ').rstrip('.')}.")
            out += [f"- To read with care: {h.rstrip('.')}." for h in p["holes"]]
    return "\n".join(out) + "\n"


def main() -> int:
    dist = Path("dist")
    dist.mkdir(exist_ok=True)
    data = report()
    (dist / "obligations.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    (dist / "obligations.md").write_text(render(data))
    for name, g in data["graphs"].items():
        print(f"{name}: " + ", ".join(f"{n} {how}" for how, n in g["counts"].items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
