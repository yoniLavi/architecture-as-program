"""Receipts: what is proved, what is checked, what is enforced (weave tasks 4.4 and 5.1;
design D3, D8).

A receipt says, per node and per property, how the property is held. There are three
ways, and a receipt names exactly one for each property:

- **proved**: for every input, by a kernel-checked proof against a statement generated
  from the graph (strand 5);
- **checked**: over generated inputs, by a test (the noninterference check of
  `poc/noninterference.py`, or the wiring fuzz of `poc/wirefuzz.py`). It holds of the
  inputs tried, not of every input;
- **enforced**: at run time only. A check stands between the value and the crossing
  (the hold, a scope, a contract), and nothing says beforehand that it will pass.

A property held by none of the three reads **not held** (`UNHELD`): a value classed
structured that the check's runs never reached, so neither the check nor the hold
holds it.

**Provenance is never proved in this change** (D8): a Lean proof of the classifier over
a graph semantics is later work. So a provenance property is `checked` (its class is
prompt or structured, and the noninterference check held it) or `enforced` (its class
is content, and the hold puts the write to the owner). `Held` refuses to be built as
proved for provenance, so no receipt can render a checked property as proved.

This module holds the vocabulary, the provenance part of a receipt (4.4), and the whole
receipt (5.1), in the sections of a threat model (D21): what is guaranteed, and how;
what is trusted; what is assumed; the known holes; and how it was tested. A proved
node's receipt is rendered from the gate's record (`proofs/accepted.json`), its
generated statement (`proofs/statements.json`, each clause's prose and Lean from one
tree) and `proofs/receipts.json` (its shell and its differential test). A node with no
proof gets a receipt that says so.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

PROVED, CHECKED, ENFORCED = "proved", "checked", "enforced"
# Not one of the three: the property is held by nothing this change has, and the
# receipt says so rather than borrow a stronger word (a value the check never reached).
UNHELD = "unheld"
HOW = (PROVED, CHECKED, ENFORCED, UNHELD)

LABELS = {
    # Of the core, on the confined tier, for every input that meets the statement's
    # `requires` and assumptions (the 5.9 adversarial review: "for every input" read as
    # unconditional, and as true of the host tier's Python body too).
    PROVED: "proved of the core, for every input meeting its assumptions",
    CHECKED: "checked over generated inputs",
    ENFORCED: "enforced at run time only",
    UNHELD: "not held",
}

PROVENANCE = "provenance"  # the property kind strand 4 holds
# The property kinds a proof may hold (strand 5). Provenance is not among them (D8).
PROVABLE = frozenset({"authority", "contract", "budget"})
KINDS = PROVABLE | {PROVENANCE}


class ReceiptError(ValueError):
    """A receipt that would claim more than holds."""


@dataclass(frozen=True)
class Held:
    """One property of one node, and how it is held."""

    node: str
    kind: str  # "provenance", "authority", "contract", "budget"
    subject: str  # what the property is about, e.g. "amount"
    how: str
    by: str  # what holds it: the check, the proof, the run-time mechanism
    detail: str = ""

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ReceiptError(f"{self.kind!r} is not one of {sorted(KINDS)}")
        if self.how not in HOW:
            raise ReceiptError(f"{self.how!r} is not one of {HOW}")
        if self.how == PROVED and self.kind not in PROVABLE:
            raise ReceiptError(
                f"{self.kind} is not proved in this change (design D8): "
                f"{self.node}.{self.subject} can be checked or enforced, never proved"
            )

    @property
    def label(self) -> str:
        return LABELS[self.how]

    def as_dict(self) -> dict[str, Any]:
        return {"node": self.node, "kind": self.kind, "subject": self.subject,
                "how": self.how, "label": self.label, "by": self.by,
                "detail": self.detail}  # fmt: skip


NI_CHECK = "the noninterference check (poc/noninterference.py)"
HOLD = "the hold (poc/hold.py): the write goes to the owner first"


def provenance(graph: dict, domain: Any, report: Any) -> list[Held]:
    """The provenance properties of `graph`'s money writers under `domain` (the weave's
    is `hardened.domain(control=True)`), given `report`, the noninterference check of
    the same graph under the same domain.

    - A content-class value is `enforced`, by the hold.
    - A value classed prompt or structured is `checked` if the base run reached its
      writer and at least one varied run was compared with it (or the graph has no
      content source to vary); the detail counts only those runs, and names the
      sources lost to termination.
    - Otherwise it is `unheld`: nothing compared it.
    - A graph whose classes the check refutes gets no receipt."""
    from .architect import hardened

    if report.graph != graph.get("name", "?") or report.control != domain.control:
        raise ReceiptError("the report is not the check of this graph under this domain")
    if report.interference:
        raise ReceiptError(
            "the noninterference check refutes this graph's classes: "
            + "; ".join(str(f) for f in report.interference)
        )
    checked = {(w, f) for w, f, _cls in report.checked}
    reached = set(report.exercised)
    out: list[Held] = []
    for w in hardened.classify_writers(graph, domain):
        for f, v in w["fields"].items():
            if not isinstance(v, dict):
                continue  # a field the write leaves out
            cls = v["class"]
            key = (w["node"], f)
            if cls == "content":
                unclassified = any(o.get("unclassified") for o in v["origins"])
                detail = "content" + (", by a dependence the classifier cannot see"
                                      if unclassified else "")  # fmt: skip
                out.append(Held(w["node"], PROVENANCE, f, ENFORCED, HOLD, detail))
                continue
            if key not in checked:
                raise ReceiptError(f"{w['node']}.{f} is classed {cls} but was not checked")
            compared = report.compared.get(key, [])
            varied = len(report.sources) - len(report.unvaried)
            lost = report.terminated.get(key, [])
            if key not in reached:
                detail = f"{cls}, but the check's base run never reached the writer"
                out.append(Held(w["node"], PROVENANCE, f, UNHELD, NI_CHECK, detail))
            elif varied == 0:
                detail = f"{cls}: the graph has no content source to vary"
                out.append(Held(w["node"], PROVENANCE, f, CHECKED, NI_CHECK, detail))
            elif not compared:
                detail = f"{cls}, but every varied run failed before the writer"
                out.append(Held(w["node"], PROVENANCE, f, UNHELD, NI_CHECK, detail))
            else:
                detail = (f"{cls}: unchanged in the runs varying {len(compared)} of "
                          f"{varied} content sources")  # fmt: skip
                if lost:
                    detail += f"; not compared (the run failed first): {', '.join(lost)}"
                out.append(Held(w["node"], PROVENANCE, f, CHECKED, NI_CHECK, detail))
    return out


# ── The whole receipt (5.1) ────────────────────────────────────────

ROOT = __import__("pathlib").Path(__file__).resolve().parents[1]
RUNTIME_CHECK = "the runtime's contract check (poc/contracts.py), on every run"
CROSSING = (
    "the handle's scope, at the crossing: unforgeable on the confined tier, host "
    "discipline on the host tier"
)
NO_PROOF = (
    "no proof: nothing about this node's body is proved; its contracts are enforced at "
    "run time only, and its authority at the crossing"
)

# The trusted base of every proof (D3), in the order a reader should doubt it. Extended
# by the 5.9 adversarial review (wasmtime, the host adapters, the contract checker,
# Aeneas's library and Mathlib were missing).
TRUSTED_BASE = (
    "the shell around the core, unproved: {shell}",
    "the link from the proved core to the shipped body ({body}): {link}, over the "
    "inputs it generates and no others",
    "Charon and Aeneas, which translate the Rust core to Lean (proofs/translate.sh)",
    "rustc and wit-bindgen, which compile the shipped body: the proof is about the Rust "
    "source, not the wasm that runs",
    "wasmtime, which runs the component, and the runtime's host adapters, which lift "
    "and lower its WIT values (poc/sandbox/host.py)",
    "the runtime's contract checker (poc/contracts.py): a proved `ensures` it reports "
    "failed is classed a trusted-base fault, so its own error lands here too",
    "the Lean kernel, and Lean's three standard axioms (propext, Classical.choice, "
    "Quot.sound), the only ones the gate's audit accepts",
    "Aeneas's Lean library and Mathlib, compiled: the gate pins their sources' hashes "
    "(proofs/lean/deps.sha256) but does not replay them in the kernel; it replays the "
    "translated cores, the statements and the proofs",
    "the proof gate (proofs/gate/check.sh): its sandbox, its scan for forbidden "
    "constructs, its hash pins (the statements, the hosts, the translated cores, the "
    "lakefile, manifest and toolchain), and its kernel replay",
)


def _json(rel: str) -> dict:
    import json

    return json.loads((ROOT / rel).read_text())


def _proved_key(graph: dict, node: dict) -> str | None:
    """The proved statement this graph node is an instance of, if any: a graph node by
    its graph and name, a library node by the entry it uses."""
    accepted = _json("proofs/accepted.json")["nodes"]
    entry = accepted.get(node["name"])
    if (
        entry
        and "graph" in entry["source"]
        and _json(entry["source"]["graph"]).get("name") == graph.get("name")
    ):
        return node["name"]
    uses = node.get("uses")
    entry = accepted.get(uses) if uses else None
    if entry and entry["source"].get("library") == uses:
        return uses
    return None


def _kind_of_clause(clause: dict) -> str:
    form = clause["atom"][0]
    if form in ("host", "tools", "mode"):
        return "authority"
    return "budget" if form == "calls" else "contract"


def _holes(clauses: list[dict], library: bool) -> list[str]:
    """The entries of `statements.MISLEADING` that bear on this statement."""
    from . import statements

    forms = {c["atom"][0] for c in clauses}
    paths = {p for c in clauses for p in c["atom"][1:] if isinstance(p, str)}
    keys = set()
    if "present" in forms:
        keys.add("present")
    if any(p.startswith("sent.") for p in paths):
        keys.add("sent-vacuous")
    if "sent.amount" in paths:
        keys.add("amount-bits")
    if "len" in forms:
        keys.add("len-code-points")
    if "mode" in forms:
        keys.add("instance-name")
    if "tools" in forms:
        keys.add("tool-scope-template")
    if any(c["origin"] == statements.AS_OVERLAID for c in clauses):
        keys.add("overlay-unchecked")
    if library:
        keys.add("library-scope")
    if any("one of its reply's" in c.get("prose", "") for c in clauses):
        keys.add("reply-form")
    return [f"{what} ({done})" for key, what, done in statements.MISLEADING if key in keys]


def receipt(graph: dict, node_name: str, provenance_held: list[Held] = ()) -> dict:
    """The receipt of one node of `graph`, in the threat model's sections (D21).

    `provenance_held` is `provenance(graph, domain, report)`'s output, if the graph's
    money writers were checked; each entry for this node is shown as given, "not held"
    included."""
    node = next((n for n in graph["nodes"] if n["name"] == node_name), None)
    if node is None:
        raise ReceiptError(f"{graph.get('name')!r} has no node {node_name!r}")
    key = _proved_key(graph, node)
    held: list[Held] = []
    out: dict[str, Any] = {"graph": graph.get("name"), "node": node_name, "proof": None}
    proved_lines: set[str] = set()
    if key is None:
        out["summary"] = NO_PROOF
        out["trusted"], out["assumed"], out["holes"] = [], [], []
        out["tested"] = {"gate": "no proof submitted"}
    else:
        st = _json("proofs/statements.json")["statements"][key]
        accepted = _json("proofs/accepted.json")["nodes"][key]
        extra = _json("proofs/receipts.json")["nodes"][key]
        theorem = accepted["theorem"]
        partial = st["correctness"] == "partial"
        out["proof"] = {"theorem": theorem, "statement": st["definition"],
                        "sha256": st["sha256"], "correctness": st["correctness"]}  # fmt: skip
        out["summary"] = (
            f"{'partial' if partial else 'total'} correctness, proved by {theorem}: "
            + (
                "if the core returns, the clauses below hold"
                if partial
                else "the core returns, and the clauses below hold"
            )
            + f", for every host it is given{' (as ' + key + ')' if key != node_name else ''}"
            + "; of the confined component only: on the host tier its Python body runs, "
            "and nothing about that body is proved"
        )
        for c in st["clauses"]:
            if c["part"] in ("assumed", "pre"):
                continue
            detail = (
                f"{'partial: if the core returns, ' if partial else ''}{c['prose']} [{c['origin']}]"
            )
            if c["part"] == "post" and c["origin"] == "from the graph":
                proved_lines.add(c["source"])
                detail += "; still evaluated at run time (D9)"
            held.append(Held(node_name, _kind_of_clause(c), c["source"], PROVED, theorem, detail))
        out["assumed"] = [c["prose"] for c in st["clauses"] if c["part"] in ("assumed", "pre")]
        link = f"the differential test `{extra['differential']}` (differential.rs)"
        if extra.get("shell_test"):
            link += f", and `{extra['shell_test']}` (shells.rs) for the shell's parsing"
        out["trusted"] = [t.format(link=link, **extra) for t in TRUSTED_BASE]
        if extra.get("component"):  # no second body: the component links the core
            out["trusted"][1] = (
                f"the build of {extra['component']}, which links the proved core itself: "
                "`make proofs` rebuilt it from this source and got the same bytes"
            )
        out["holes"] = _holes(st["clauses"], "library" in accepted["source"])
        out["tested"] = {
            "gate": f"accepted (proofs/accepted.json), {theorem} checked in the kernel",
            "differential": f"{extra['differential']}, on 5,000 generated inputs"
            + (f"; {extra['shell_test']}, the shipped shell on 5,000 generated JSON inputs"
               if extra.get("shell_test") else ""),
            "statement": "equal by rfl to a hand-written reference (proofs/lean/Agree.lean), "
                         "written apart from the generator but not before it, and with each "
                         "supplement copied, so it checks the graph's clauses, not the "
                         "gate's",
        }  # fmt: skip
    for kind in ("requires", "ensures"):
        for line in node.get(kind, []):
            if line not in proved_lines:
                held.append(Held(node_name, "contract", line, ENFORCED, RUNTIME_CHECK,
                                 f"the node's {kind}"))  # fmt: skip
    if key is None:
        held.append(Held(node_name, "authority", "its with clause", ENFORCED, CROSSING))
    held.extend(h for h in provenance_held if h.node == node_name)
    out["guaranteed"] = [h.as_dict() for h in held]
    return out


def render(r: dict) -> str:
    """A receipt as text, section by section."""
    lines = [f"Receipt: {r['graph']}.{r['node']}", f"  {r['summary']}", "", "Guaranteed:"]
    entries = [
        f"  - [{h['label']}] {h['kind']}: {h['subject']}: {h['detail'] or h['by']}"
        for h in r["guaranteed"]
    ]
    lines += entries or ["  (nothing)"]
    for title, key in (("Trusted", "trusted"), ("Assumed", "assumed"), ("Known holes", "holes")):
        lines += ["", f"{title}:"] + ([f"  - {x}" for x in r[key]] or ["  (none)"])
    lines += ["", "How it was tested:"] + [f"  - {k}: {v}" for k, v in r["tested"].items()]
    return "\n".join(lines) + "\n"


def assumptions() -> str:
    """Each proved node's assumptions, one block per node: the file the build prints
    (D21)."""
    sts = _json("proofs/statements.json")["statements"]
    blocks = []
    for node, st in sts.items():
        assumed = [c["prose"] for c in st["clauses"] if c["part"] in ("assumed", "pre")]
        blocks.append(f"{node} ({st['correctness']}, {st['definition']}):\n"
                      + "\n".join(f"  - {a}" for a in assumed))  # fmt: skip
    return "Proved nodes assume:\n" + "\n".join(blocks) + "\n"
