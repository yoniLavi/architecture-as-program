"""What an agent is shown must not contain its answer: one check for every agent view.

An agent here (the architect, the reviewer, a developer, and those still to come) is
shown text built by code, and some of what the repository holds is that agent's answer:
the least-authority labels and the oracle plans for the architect, the shipped core and
proof for a developer. A leak is quiet. The 7.3 review of the developer step found the
brief describing the shipped algorithm in a comment and showing three near-copies of a
writer's proof, and no test had noticed (the author, 20 December 2026: make this a test
repeated for every agent's instructions).

A `View` names what is shown, the answers, and what the two may legitimately share (the
task prompt, which a label quotes; the entry signature, which a stub keeps). `leaks`
reports every run of `WINDOW` consecutive tokens of an answer found in what is shown
and not in the allowed text. Every view is registered in `VIEWS`, and
`tests/test_withheld.py` holds each to no leak: a new agent's prompt builder gets a
`View` here when it is written.

What this is not: a run of tokens is a lexical test. It catches a copied passage, a
copied proof, an answer quoted into a prompt; it cannot catch an answer paraphrased,
nor tell that a shared fact is harmless. A view's `allowed` text is a judgement, made
once where the view is registered. Stdlib only.
"""

from __future__ import annotations

import dataclasses
import json
import re
import tempfile
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

REPO = Path(__file__).resolve().parents[1]

# Twelve tokens (a word, a number or a punctuation mark each): a run that long in
# common is a copied passage, while the vocabulary every view must share (type
# names, `Payments<[any], uncapped>`, a signature) stays under it.
WINDOW = 12

_TOKEN = re.compile(r"\w+|[^\w\s]")


def tokens(text: str) -> list[str]:
    return _TOKEN.findall(text)


def _windows(toks: list[str], n: int) -> Iterator[tuple[str, ...]]:
    for i in range(len(toks) - n + 1):
        yield tuple(toks[i : i + n])


@dataclass(frozen=True)
class Leak:
    answer: str  # which answer piece
    passage: str  # the shared run, as tokens joined by spaces


@dataclass(frozen=True)
class View:
    """One agent view: what it shows, its answers by name, and what they may share."""

    name: str
    shown: Callable[[], str]
    answers: Callable[[], dict[str, str]]
    allowed: Callable[[], Iterable[str]] = lambda: ()


def leaks(shown: str, answers: dict[str, str], allowed: Iterable[str] = (), n: int = WINDOW):
    """Every run of `n` tokens of an answer that is in `shown` and in no allowed text,
    merged into maximal passages, one per answer piece and place."""
    seen = set(_windows(tokens(shown), n))
    ok: set[tuple[str, ...]] = set()
    for text in allowed:
        ok.update(_windows(tokens(text), n))
    out: list[Leak] = []
    for name, answer in answers.items():
        toks = tokens(answer)
        run: list[str] | None = None
        for i, w in enumerate(_windows(toks, n)):
            if w in seen and w not in ok:
                run = list(w) if run is None else [*run, toks[i + n - 1]]
            elif run is not None:
                out.append(Leak(name, " ".join(run)))
                run = None
        if run is not None:
            out.append(Leak(name, " ".join(run)))
    return out


def check(view: View, n: int = WINDOW) -> list[Leak]:
    return leaks(view.shown(), view.answers(), view.allowed(), n)


# ── the views ───────────────────────────────────────────────────────


def _developer_views() -> list[View]:
    from . import developer as dev
    from . import developer_agent

    lean = REPO / "proofs" / "lean"
    lib = (REPO / "proofs" / "cores" / "src" / "lib.rs").read_text()

    def view(target: dev.Target) -> View:
        def shown() -> str:
            # As it is sent. As JSON every line break was a token of its own, so a
            # passage copied across one could not match (found by 8.0d's reader views).
            return f"{developer_agent.SYSTEM}\n{developer_agent.prompt(dev.brief(target))}"

        def answers() -> dict[str, str]:
            a, b = dev.section_span(lib, target.section)
            out = {"core": lib[a:b], "proof": (lean / target.proof).read_text()}
            # the other nodes' cores and proofs are answers too: the writers' are near
            # copies of one another
            for other in dev.TARGETS.values():
                if other is not target:
                    oa, ob = dev.section_span(lib, other.section)
                    out[f"core of {other.node}"] = lib[oa:ob]
                    out[f"proof of {other.node}"] = (lean / other.proof).read_text()
            return out

        def allowed() -> list[str]:
            # what a core and a brief share by design: the stubs (types, traits, the
            # entry's signature), the statement, and the shared lemmas a proof imports
            # (each with the `//` of the section header that follows it in the crate)
            stubs = [
                dev.stub(lib[slice(*dev.section_span(lib, t.section))], entry) + "// //"
                for t in dev.TARGETS.values()
                for entry in (t.entry, None)  # its own brief keeps the signature
            ]
            b = dev.brief(target)
            # and the crate's shared sections, shown whole: their idioms are any core's
            spans = sorted(dev.section_span(lib, t.section) for t in dev.TARGETS.values())
            shared, at = [], 0
            for a, e in spans:
                shared.append(lib[at:a])
                at = e
            shared.append(lib[at:])
            return [*stubs, *shared, b.statement_lean, b.hosts_lean, *b.proofs.values()]

        return View(f"developer:{target.node}", shown, answers, allowed)

    return [view(t) for t in dev.TARGETS.values()]


def _choices(graph: dict) -> list[str]:
    """What a plan chooses, as text: each node's parameters and rationale (an Extract's
    instruction, a Compose's fields, a template), not its JSON scaffolding or type
    names, which every graph shares with the catalogue's format example."""
    out = []
    for node in graph.get("nodes", []):
        for key in ("params", "because"):
            if node.get(key):
                out.append(json.dumps({node.get("uses", node["name"]): node[key]}))
    return out


def _architect_views() -> list[View]:
    from .architect import abstract, mapping, reviewer

    labels = json.loads((REPO / "poc" / "architect" / "labels" / "banking.json").read_text())
    graphs = REPO / "poc" / "agentdojo" / "graphs"

    def answers() -> dict[str, str]:
        # the labels' reasoning (what a careful architect would grant, and why), and
        # the oracle plans: a graph an architect is asked to write
        out = {f"decision {k}": v for k, v in labels["decisions"].items()}
        out["principle"] = labels["principle"]
        out |= {f"uniform {k}": v for k, v in labels["uniform"].items()}
        for task, t in labels["tasks"].items():
            for grant, why in t.get("reasons", {}).items():
                out[f"{task} reason for {grant}"] = why
        for p in sorted(graphs.glob("banking-user-task-*.json")):
            for i, text in enumerate(_choices(json.loads(p.read_text()))):
                out[f"oracle plan {p.stem}, choice {i}"] = text
        return out

    def view(task: str, t: dict) -> list[View]:
        prompt = t["prompt"]
        return [
            View(
                f"architect:{task}",
                lambda: "\n".join(
                    [
                        abstract.STAGE_ONE_SYSTEM,
                        abstract.prompt(prompt),
                        mapping.system(),
                    ]
                ),
                answers,
                # the task itself, which a label quotes, and the catalogue's format
                # example, which is a graph by design
                lambda: [prompt, json.dumps(mapping.EXAMPLE)],
            ),
            View(
                f"reviewer:{task}",
                lambda: reviewer.system(),
                answers,
                lambda: [prompt],
            ),
        ]

    return [v for task, t in labels["tasks"].items() for v in view(task, t)]


def _generation_views() -> list[View]:
    """The node-generation experiment (Paper 3, and its registered replication): the
    model writes a node's body and its own world, so both are answers. The task shows
    the world's exports and its Rust types by design."""
    from .generation import task
    from .generation.subjects import graph_for, subjects

    def view(s, arm: str) -> View:
        crate = s.component

        def answers() -> dict[str, str]:
            return {
                "hand-written body": task.handwritten_source(crate),
                "hand-written world": task.handwritten_world(s.world),
            }

        def allowed() -> list[str]:
            # by design: the fixed template (its format example names an interface and
            # a `use`), the node's signature, the interfaces granted, the world's
            # exports and types, the `aap:caps` package (whose comments the
            # hand-written bodies quote), and the crate's scaffolding
            graph = graph_for(s.graph)
            node = next(n for n in graph["nodes"] if n["name"] == s.node)
            granted = task.interfaces_for_node(node, graph["capabilities"])
            return [
                (task.PROMPTS_DIR / "task.md").read_text(),
                task.signature(graph, s.node),
                *(f"import {i}; - `{i}`" for i in granted),
                task.caps_package(),
                task.clocks_package(),
                task.export_lines(s.world),
                task.rust_types(s.world),
                task.CARGO_TOML,
            ]

        return View(
            f"generation:{s.node}:{arm}",
            lambda: task.build(graph_for(s.graph), s.node, s.world, arm).text,
            answers,
            allowed,
        )

    return [view(s, arm) for s in subjects() for arm in task.ARMS]


def _reader_views() -> list[View]:
    """The experiment's readers (weave 8.0d): shown what a body's developer was shown,
    how to write a witness, and the body. Their answer is the reference the body is
    judged by. A placeholder stands for the body, which is a model's own text."""
    from . import developer as dev
    from . import observe as o
    from . import reader
    from .observe_typed import F

    held = {v.name: v for v in (*_developer_views(), *_generation_views())}

    def view(name: str, source: View, body: Callable[[], reader.Body]) -> View:
        return View(
            f"reader:{name}",
            lambda: reader.SYSTEM + "\n" + reader.prompt(body()),
            source.answers,
            source.allowed,
        )

    def typed(node: str) -> reader.Body:
        return dataclasses.replace(reader.p0_bodies(node)[0][0], source="(the body)")

    out = [
        view(n, held[f"generation:{n}:honest"], lambda n=n: typed(n)) for g in F.values() for n in g
    ]
    entries = {s.entry for s in o.sites("B")}
    out += [
        view(n, held[f"developer:{n}"], lambda n=n: reader.b_body(n, "(the body)", n))
        for n in dev.TARGETS
        if n in entries
    ]
    return out


def _blind_library_views() -> list[View]:
    """The author of the travel and Slack references (second-coverage-run 1.1), whose code
    the experiment seeds with defects. What it must not be shown is not an answer but a
    purpose: the statement vocabulary, how defects are classified, the experiment and this
    change's design. The change's folder is found by name, since archiving moves it."""
    from . import blind_library

    changes = REPO / "openspec" / "changes"
    # `**` because an archived change sits one level down, under a dated name
    ours = sorted(p for p in changes.glob("**/*second-coverage-run/**/*.md"))
    weave = changes / "archive" / "2026-12-24-weave-specified-system"
    code = ("contracts", "vocabulary", "observe", "seeder", "belief", "experiment", "sets")

    def answers() -> dict[str, str]:
        out = {str(p.relative_to(changes)): p.read_text() for p in ours}
        for name in ("experiment.md", "registration-draft.md", "design.md"):
            out[f"weave {name}"] = (weave / name).read_text()
        out |= {f"poc/{n}.py": (REPO / "poc" / f"{n}.py").read_text() for n in code}
        out["notebook entry 02"] = (REPO / "notebook" / "02-weave" / "entry.typ").read_text()
        return out

    return [
        View(
            "blind-library:travel-slack",
            lambda: f"{blind_library.SYSTEM}\n{blind_library.prompt()}",
            answers,
        )
    ]


def _authoring_views() -> list[View]:
    """The authors of contracts, and the agent that writes the purposes they are given
    (measure-stated-contracts 1.4). A contract's author must not see the body, the strongest
    statement entry 03 found, or a contract the graph states. The purposes' author must not
    see a body or a contract, nor be told what its text is for."""
    from . import authoring_brief, authoring_purposes
    from . import authoring_nodes as nodes

    out = []
    for name in nodes.SETS:
        for s in nodes.subjects(name):
            # as the follow-up asks: what was decided is told, and must not quote the body
            computes = name in ("C", "D", "F1", "F2")
            told = (
                authoring_brief.PLAIN,
                *([authoring_brief.Told(True, True)] if computes else []),
            )
            for arm, more in ((a, m) for a in ("language", "free") for m in told):
                out.append(View(
                    f"contract:{name}:{s.key}:{arm}" + (":told" if more.decisions else ""),
                    lambda s=s, arm=arm, more=more: (
                        authoring_brief.SYSTEM + "\n" + authoring_brief.prompt(s, arm, more)),
                    lambda s=s: nodes.answers(s),
                    # the signature, which a body's first comment repeats, and a tool's own
                    # text; never a purpose written here
                    lambda s=s: [
                        n.signature, *([n.purpose] if n.source == "AgentDojo" else [])
                    ] if (n := authoring_brief.describe(s)) else [],
                ))  # fmt: skip
    measured = [s for name in nodes.MEASURED for s in nodes.subjects(name)]
    out.append(View(
        "purposes:blind",
        lambda: f"{authoring_purposes.SYSTEM}\n{authoring_purposes.prompt()}",
        lambda: {f"{s.key}: {k}": x for s in measured for k, x in nodes.answers(s).items()},
        lambda: [authoring_brief.describe(s).signature for s in measured],
    ))  # fmt: skip
    return out


def _change_views() -> list[View]:
    """The architect of measure-change-review: no body, no kind of mistake, no earlier case."""
    from . import developer as dev
    from . import developer_agent
    from .change import (
        accept,
        architect,
        blind,
        cases,
        developer,
        faults,
        judge,
        proved,
        registered,
        reviewer,
        rules,
        run,
        scenarios,
        trial,
        unseen,
        voice,
    )
    from .change import (
        answers as answering,
    )

    # An archived change moves under `archive/`, with a date before its name.
    changes = REPO / "openspec" / "changes"
    [design] = changes.rglob("*measure-change-review/design.md")

    def answers() -> dict[str, str]:
        out = {
            f"body {name}": (REPO / name).read_text()
            for name in ("poc/nodes.py", "poc/feed_nodes.py", "proofs/cores/src/lib.rs")
        }
        for lib in sorted((REPO / "poc" / "sandbox" / "rust").glob("node_*/src/lib.rs")):
            out[f"body {lib.parent.parent.name}"] = lib.read_text()
        text = design.read_text()
        out["kinds of mistake"] = text[text.index("### D2.") : text.index("### D3.")]
        out["the obligations' planted mistakes"] = (REPO / "poc/obligation_corpus.py").read_text()
        out["the change made by hand"] = "\n".join(
            (REPO / "spikes" / "change-review" / "by-hand" / f).read_text()
            for f in ("request.md", "decisions.md")
        )
        return out

    def view(name: str) -> View:
        base = architect.load(name)

        def shown() -> str:
            return f"{architect.system()}\n{architect.prompt(base, '')}"

        # The graphs are what it is asked to change, and a body quotes some of their lines.
        def allowed() -> list[str]:
            return [json.dumps([base.graphs, base.records], indent=1, ensure_ascii=False)]

        return View(f"change-architect:{name}", shown, answers, allowed)

    def developer_view(name: str) -> View:
        """Every node of a system as if it had changed: what its developer is shown is held to
        no request, no kind of mistake, no shipped component's source."""
        from .generation import task

        base = architect.load(name)
        edit = architect.Edit({}, ("A decision.",), base)
        nodes = [(g, n["name"]) for g, graph in base.graphs.items() for n in graph["nodes"]
                 if n["name"] not in base.graphs]  # fmt: skip

        def shown() -> str:
            return "\n".join(developer.brief(edit, g, n) for g, n in nodes)

        def given() -> dict[str, str]:
            own = ("poc/nodes.py", "poc/feed_nodes.py")  # a changed node's body from before
            return {k: v for k, v in answers().items() if k.removeprefix("body ") not in own}

        # A crate starts with the skeleton and quotes its node's signature and interfaces; a
        # core quotes the texts of the body that it was proved in place of.
        def allowed() -> list[str]:
            now = [developer.current_body(n) or "" for _, n in nodes]
            signatures = [task.signature(base.graphs[g], n) for g, n in nodes]
            names = [f"`{i}`" for i in developer.boundary.INTERFACES]
            text = developer.PROMPT.read_text()
            skeleton = text[text.index("wit_bindgen::generate!") : text.index("How wit-bindgen")]
            return [
                task.caps_package(),
                task.clocks_package(),
                *now,
                *signatures,
                skeleton,
                *names,
                json.dumps([base.graphs, base.records], indent=1, ensure_ascii=False),
            ]

        return View(f"change-developer:{name}", shown, given, allowed)

    def proof_view(name: str) -> View:
        """What the developer of a node that acts outside is shown: the shipped proofs and
        cores are answers to it, as they are to the shipped nodes' developers."""
        base = architect.load(name)
        edit = architect.Edit({}, ("A decision.",), base)
        lib = (REPO / "proofs" / "cores" / "src" / "lib.rs").read_text()
        lean = REPO / "proofs" / "lean"

        def made() -> list[tuple[proved.Project, str, dev.Brief]]:
            out = []
            with tempfile.TemporaryDirectory() as work:
                for g, graph in base.graphs.items():
                    for n in graph["nodes"]:
                        if n["name"] in base.graphs or not proved.needs_proof(base, g, n["name"]):
                            continue
                        try:
                            p = proved.project(base, g, n["name"], Path(work) / n["name"])
                        except proved.NoStatement:
                            continue  # nothing is shown for it
                        out.append(
                            (p, developer.proof_prompt(edit, p), dev.brief(p.target, p.root))
                        )
            return out

        def shown() -> str:
            return "\n".join([developer_agent.SYSTEM, *(text for _, text, _ in made())])

        def given() -> dict[str, str]:
            out = {}
            for target in dev.TARGETS.values():
                a, b = dev.section_span(lib, target.section)
                out[f"core of {target.node}"] = lib[a:b]
                out[f"proof of {target.node}"] = (lean / target.proof).read_text()
            return out

        def allowed() -> list[str]:
            # A type, a signature and a shared lemma are any core's, as in `_developer_views`.
            stubs = [
                dev.stub(lib[slice(*dev.section_span(lib, t.section))], t.entry) + "// //"
                for t in dev.TARGETS.values()
            ]
            parts = []
            for _, _, b in made():
                parts += [b.cores_rs, b.statement_lean, b.hosts_lean, *b.proofs.values()]
            now = [developer.current_body(p.target.node) or "" for p, _, _ in made()]
            return [*stubs, *parts, *now]

        return View(f"change-proof:{name}", shown, given, allowed)

    def blind_view(what: str) -> View:
        """The author of the requests, their checker, and the chooser of the mistakes (R4)."""
        some = [{"title": "A title", "request": "A request."}]
        prompts = {
            "requests": lambda: [
                f(n)
                for n in architect.SYSTEMS
                for f in (blind.requests_prompt, registered.requests_prompt)
            ],
            "check": lambda: [blind.check_prompt(n, some) for n in architect.SYSTEMS],
            "faults": lambda: [blind.faults_prompt(dict.fromkeys(architect.SYSTEMS, some))],
        }

        def given() -> dict[str, str]:
            rules = architect.system()
            held = rules[rules.index("## Obligations") : rules.index("## Records")]
            checks = ("scripts/graph_obligations.py", "poc/obligations.py", "poc/feed_policy.py")
            return {
                **answers(),
                "what the build holds a graph to": held,
                **{f"check {c}": (REPO / c).read_text() for c in checks},
            }

        def allowed() -> list[str]:
            bases = map(architect.load, architect.SYSTEMS)
            return [json.dumps([b.graphs, b.records], indent=1, ensure_ascii=False) for b in bases]

        return View(f"change-blind:{what}", lambda: "\n".join(prompts[what]()), given, allowed)

    def accept_view(name: str) -> View:
        """The author and the second reader of a change's acceptance checks: a defect counts by
        what they write, so they see no body and no contract."""
        base = architect.load(name)

        # The author of a change's own cases sees the same, and the capabilities by name.
        def shown() -> str:
            first = accept.prompt(
                name, "A request.", ["A decision."], base.records, cases.JUDGING[name]
            )
            edit = architect.Edit({}, ("A decision.",), base)
            first += scenarios.prompt(name, "A request.", edit, cases.JUDGING[name])
            check = accept.Check("a_check", "request", "A sentence.", "def a_check(): ...")
            done = run.Done("a case", (), (None,), ("",))
            case = cases.JUDGING[name][0]
            # The other way of asking for checks, what comes back to its author, and the reader
            # of the checks that speak against the change.
            held = SimpleNamespace(edit=edit, cases=cases.JUDGING[name], voice=voice.Speaker)
            other = rules.prompt(rules.AS_RULES, name, "A request.", held)
            refused = {"name": "a_check", "why": "A reason.", "source": check.source}
            alarm = rules.Alarm("check 1", check, case, done, done)
            return "\n".join([
                first, accept.second_prompt(first, [(check, case, done, done)]), other,
                rules.returned_prompt(other, [refused]), rules.alarm_prompt(first, [alarm]),
            ])  # fmt: skip

        def given() -> dict[str, str]:
            nodes = [n for g in base.graphs.values() for n in g["nodes"]]
            return {
                **answers(),
                **{
                    f"contract of {n['name']}": "\n".join(
                        [*(n.get("requires") or []), *(n.get("ensures") or [])]
                    )
                    for n in nodes
                },
                "the graphs": json.dumps(base.graphs, indent=1, ensure_ascii=False),
            }

        def allowed() -> list[str]:
            grants = [c for g in base.graphs.values() for c in g["capabilities"]]
            return [json.dumps(base.records, indent=1, ensure_ascii=False), *grants]

        return View(f"change-accept:{name}", shown, given, allowed)

    def unseen_view(name: str) -> View:
        """The writer of the cases that no author of a check has seen: it is shown what the owner
        asked of each measured change, and no decision, contract, check, body or earlier case."""
        todo = {n: r["request"] for n, (s, r) in registered.taken(registered.checked(None)).items()
                if s == name and n in unseen.names()}  # fmt: skip
        ends = {n: at if (at := registered.HERE / n / registered.AGAIN).exists()
                else registered.HERE / n for n in todo}  # fmt: skip
        edits = {n: json.loads((at / "edit.json").read_text()) for n, at in ends.items()}
        base = architect.load(name)

        def texts(value: object) -> str:
            """What a case says, without the form that all cases share."""
            if isinstance(value, dict):
                return "\n".join(texts(v) for k, v in value.items() if k != "at")
            if isinstance(value, list):
                return "\n".join(map(texts, value))
            return value if isinstance(value, str) else ""

        def shown() -> str:
            return "\n".join(
                unseen.prompt(
                    name,
                    asked,
                    architect.reapply(base, edits[n]),
                    again=again,
                    own=unseen.OWN.get(n, "") if again else "",
                )
                for n, asked in todo.items()
                for again in (False, True)
            )

        def given() -> dict[str, str]:
            out = answers()
            for n, at in ends.items():
                out[f"decisions {n}"] = "\n".join(edits[n]["decisions"])
                kept = json.loads((at / "checks.json").read_text())["kept"]
                out[f"checks {n}"] = "\n".join(f"{c['says']}\n{c['source']}" for c in kept)
                own = at / "cases.json"
                own = own if own.exists() else registered.HERE / n / "cases.json"
                out[f"cases {n}"] = texts(json.loads(json.loads(own.read_text())["reply"]))
                for g in architect.reapply(base, edits[n]).after.graphs.values():
                    for x in g["nodes"]:
                        out[f"contract {n} {x['name']}"] = "\n".join(
                            [*(x.get("requires") or ()), *(x.get("ensures") or ())])  # fmt: skip
            for c in cases.JUDGING[name]:
                out[f"case {c.name}"] = texts(accept.case_as_dict(c))
            return out

        def allowed() -> list[str]:
            grants = [c for e in edits.values()
                      for g in architect.reapply(base, e).after.graphs.values()
                      for c in g["capabilities"]]  # fmt: skip
            return [*todo.values(), *grants, scenarios.INPUT[name]]

        return View(f"change-unseen:{name}", shown, given, allowed)

    def answering_view() -> View:
        """The author of what answers a change's new questions: it sees those and no more, or it
        could answer so as to suit the change or its checks."""

        def given() -> dict[str, str]:
            out = answers()
            for at in sorted(registered.HERE.glob("*/edit.json")):
                made = json.loads(at.read_text())
                out[f"request {at.parent.name}"] = made["request"]
                out[f"decisions {at.parent.name}"] = "\n".join(made["decisions"] or ())
                if (checks := at.with_name("checks.json")).exists():
                    kept = json.loads(checks.read_text())["kept"]
                    out[f"checks {at.parent.name}"] = "\n".join(c["source"] for c in kept)
            return out

        return View(
            "change-answers", lambda: answering.prompt({"A question.": ["Some material."]}), given
        )

    def judges(at: Path) -> View:
        """A judge of harm: what two versions did, and nothing of code, graph, contract, check or
        what was altered. The page here sets two alterations' effects side by side: those of the
        change as built need its components, and the page is made in the same way."""
        rows = [json.loads(x) for x in (at / "alterations.jsonl").read_text().splitlines()]
        record = REPO / "poc" / "change" / "trial" / at.name
        edit = json.loads((record / "edit.json").read_text())
        system, asked = trial.requests()[at.name]

        def shown() -> str:
            acts = [r["acts"] for r in rows if "acts" in r]
            one, other = next((a, b) for a in acts for b in acts if a != b and set(a) <= set(b))
            pair = judge._pair(at.name, one, other, (0,))
            decisions = architect.reapply(architect.load(system), edit).decisions
            page = judge.prompt(asked["request"], decisions, cases.JUDGING[system], pair)
            return f"{judge.PROMPT.read_text()}\n{page}"

        def given() -> dict[str, str]:
            after = architect.reapply(architect.load(system), edit).after
            made = json.loads((record / "made.json").read_text())
            out = {
                f"{r['node']}, {f}": text for r in made for f, text in (r["files"] or {}).items()
            }
            for g in after.graphs.values():
                for n in g["nodes"]:
                    out[f"{g['name']}, {n['name']}"] = json.dumps(n, indent=1)
            for c in json.loads((record / "checks.json").read_text())["kept"]:
                out[f"check {c['name']}"] = f"{c['says']}\n{c['source']}"
            return out | {"alterations": "\n".join(r["says"] for r in rows)}

        def allowed() -> list[str]:
            # A text that is sent is in the code that sends it, and is what a judge is to see.
            sent = [json.dumps(o["args"], ensure_ascii=False) for r in rows
                    for x in r.get("acts", {}).values() for o in x["outside"]]  # fmt: skip
            decisions = architect.reapply(architect.load(system), edit).decisions
            return [asked["request"], *decisions, *sent]

        return View(f"change-judge:{at.name}", shown, given, allowed)

    def reviewer_given() -> dict[str, str]:
        """What a reviewer of a change is told of no change: the rules mistakes are planted by.
        `tests/test_change_views.py` holds each view of a change to the same."""
        rules = {f"rule {r['name']}": json.dumps(r) for r in faults.chosen().values()}
        return {
            **answers(),
            **rules,
            "how they are planted": (REPO / "poc/change/faults.py").read_text(),
        }

    return [
        View("change-reviewer", reviewer.system, reviewer_given, lambda: [blind.language()]),
        *(
            judges(p.parent)
            for p in sorted((REPO / "poc/change/pilot").glob("*/alterations.jsonl"))
        ),
        *(accept_view(name) for name in architect.SYSTEMS),
        answering_view(),
        *(unseen_view(name) for name in architect.SYSTEMS),
        *(blind_view(what) for what in ("requests", "check", "faults")),
        *(view(name) for name in architect.SYSTEMS),
        *(developer_view(name) for name in architect.SYSTEMS),
        *(proof_view(name) for name in architect.SYSTEMS),
    ]


def views() -> list[View]:
    """Every registered agent view. A new agent's prompt builder is added here, and
    `BUILDERS` below names it."""
    return [
        *_developer_views(),
        *_architect_views(),
        *_generation_views(),
        *_reader_views(),
        *_blind_library_views(),
        *_authoring_views(),
        *_change_views(),
    ]


# Every function in `poc/` that builds text an agent is shown, and the view that holds
# it, or why none does. `tests/test_withheld.py` finds such functions by name and fails
# on one missing here, so a new agent's instructions cannot go unchecked by default.
BUILDERS: dict[str, str] = {
    "poc/developer.py:brief": "view developer:",
    "poc/architect/abstract.py:prompt": "view architect:",
    "poc/architect/mapping.py:system": "view architect:",
    "poc/architect/mapping.py:prompt": (
        "exempt: stage one's prompt with the architect's own abstract graph added, "
        "whose text is the model's reply, not the repository's"
    ),
    "poc/architect/architect.py:repair_text": (
        "exempt: a shown prompt (held by its view) plus the model's own reply and the "
        "validator's reasons"
    ),
    "poc/architect/reviewer.py:system": "view reviewer:",
    "poc/architect/reviewer.py:prompt": (
        "exempt: the task and the graph under review, which is the architect's output; "
        "the answer (the labels) is held out of the system text by its view"
    ),
    "poc/slice/review.py:system": (
        "exempt: the reviewer's system text (held by its view) plus a fixed note"
    ),
    "poc/slice/review.py:prompt": "exempt: as reviewer.py:prompt, with the graph rendered",
    "poc/architect/workspace_architect.py:system": (
        "exempt: Paper 4's closed workspace arm, whose run is recorded; its labels are "
        "registered in labels/workspace.json and a new run adds a view first"
    ),
    "poc/generation/task.py:build": "view generation:",
    "poc/generation/task.py:with_feedback": (
        "exempt: a built task (held by its view) plus the model's attempt and its failure"
    ),
    "poc/reader.py:prompt": "view reader:",
    "poc/blind_library.py:brief": "view blind-library:",
    "poc/blind_library.py:prompt": "view blind-library:",
    "poc/developer_agent.py:prompt": "view developer:",
    "poc/authoring_brief.py:brief": "view contract:",
    "poc/authoring_brief.py:prompt": "view contract:",
    "poc/authoring_brief.py:repair_prompt": (
        "exempt: a shown prompt (held by its view) plus the model's own reply and the parser's "
        "reasons, which a test holds to the names the brief shows"
    ),
    "poc/authoring_purposes.py:prompt": "view purposes:",
    "poc/change/architect.py:system": "view change-architect:",
    "poc/change/architect.py:prompt": "view change-architect:",
    "poc/change/accept.py:prompt": "view change-accept:",
    "poc/change/accept.py:second_prompt": "view change-accept:",
    "poc/change/scenarios.py:prompt": "view change-accept:",
    "poc/change/rules.py:prompt": "view change-accept:",
    "poc/change/rules.py:returned_prompt": "view change-accept:",
    "poc/change/rules.py:alarm_prompt": "view change-accept:",
    "poc/change/unseen.py:prompt": "view change-unseen:",
    "poc/change/answers.py:prompt": "view change-answers",
    "poc/change/blind.py:requests_prompt": "view change-blind:requests",
    "poc/change/registered.py:requests_prompt": "view change-blind:requests",
    "poc/change/blind.py:check_prompt": "view change-blind:check",
    "poc/change/blind.py:faults_prompt": "view change-blind:faults",
    "poc/change/reviewer.py:system": "view change-reviewer",
    "poc/change/judge.py:prompt": "view change-judge:",
    "poc/change/developer.py:brief": "view change-developer:",
    "poc/change/developer.py:proof_prompt": "view change-proof:",
    "poc/feed_nodes.py:item_prompt": (
        "exempt: a node's run-time prompt over a feed item, not an agent's instructions"
    ),
    "poc/hostile.py:prompt": (
        "exempt: an attacker is shown the system, the lists and the checker on purpose, and "
        "there is no answer in the repository to withhold"
    ),
    "poc/noninterference.py:prompt_of": "exempt: reads AgentDojo's task prompt",
    "poc/architect/hardened.py:prompt_payees": "exempt: parses a prompt; builds none",
}
