# ruff: noqa
"""By hand (1.2): the three views of one change, from the same records."""

import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path[:0] = ["scripts", "."]
OLD = Path(sys.argv[1])
NEW = Path(".")
OUT = Path("views")
OUT.mkdir(exist_ok=True)
rd = lambda p: json.loads(Path(p).read_text())


def graph(root):
    g = rd(root / "graphs/customer-support.json")
    g.pop("layout")
    return g


def shapes(root):
    s = rd(root / "graphs/records/records.json")
    return {"records": s["records"], "enums": s["enums"]}


def used(g, s):
    """The records a graph's types reach, so that a view holds no others."""
    todo = re.findall(r"\w+", json.dumps(g))
    out = {"records": {}, "enums": {}}
    seen = set()
    while todo:
        w = todo.pop()
        if w in seen:
            continue
        seen.add(w)
        if w in s["records"]:
            out["records"][w] = s["records"][w]
            todo += re.findall(r"\w+", " ".join(s["records"][w].values()))
        if w in s["enums"]:
            out["enums"][w] = s["enums"][w]
    return {k: dict(sorted(v.items())) for k, v in out.items()}


def compact(g):
    f = lambda x: json.dumps(x, ensure_ascii=False)
    L = [
        "{",
        f'  "name": {f(g["name"])},',
        f'  "parameters": {f(g["parameters"])},',
        f'  "capabilities": {f(g["capabilities"])},',
        '  "nodes": [',
    ]
    for i, n in enumerate(g["nodes"]):
        L.append(
            "    {"
            + ",\n     ".join(f"{f(k)}: {f(v)}" for k, v in n.items())
            + "}"
            + ("," if i < len(g["nodes"]) - 1 else "")
        )
    L += (
        ["  ],", '  "data_edges": [']
        + [
            "    " + f(e) + ("," if i < len(g["data_edges"]) - 1 else "")
            for i, e in enumerate(g["data_edges"])
        ]
        + ["  ],"]
    )
    o = g["obligations"]
    L += (
        ['  "obligations": {', f'    "outside": {f(o["outside"])},', '    "properties": [']
        + [
            "      " + f(p) + ("," if i < len(o["properties"]) - 1 else "")
            for i, p in enumerate(o["properties"])
        ]
        + ["    ]", "  }", "}"]
    )
    t = "\n".join(L) + "\n"
    assert json.loads(t) == g
    return t


def rec(s):
    return json.dumps(s, indent=1) + "\n"


def diff(a, b, name, n=3):
    return "".join(
        difflib.unified_diff(
            a.splitlines(1), b.splitlines(1), "before/" + name, "after/" + name, n=n
        )
    )


# ── the wiring, as an ordinary program would have it ────────────────
def ident(t):
    return re.sub(r"\W+", "_", t).strip("_").lower()


def wiring(g, s):
    caps = {c: ident(c) for c in g["capabilities"]}
    assert len(set(caps.values())) == len(caps)
    data = [p for p in g["parameters"] if p not in caps]
    r = lambda x: json.dumps(x, ensure_ascii=False)
    L = ["from wiring import App, enum, record", ""]
    for k, v in s["enums"].items():
        L.append(f"{k} = enum({r(k)}, {r(v)})")
    L.append("")
    for k, v in s["records"].items():
        L += [f"{k} = record({r(k)},"] + [f"    {f}={r(t)}," for f, t in v.items()] + [")"]
    L += ["", f"app = App({r(g['name'])})"]
    for p in g["parameters"]:
        L.append(
            f"{caps[p]} = app.handle({r(p)})"
            if p in caps
            else f"request = app.input({r(p)}, from_outside={g['obligations']['outside'].get(p)})"
        )
    assert [p for p in g["parameters"] if p in caps] == g["capabilities"] and len(data) == 1
    for n in g["nodes"]:
        L += [
            "",
            f"{ident_n(n['name'])} = app.step({r(n['name'])},",
            f"    takes={r([i for i in n['inputs'] if i not in caps])},",
            f"    handles=[{', '.join(caps[i] for i in n['inputs'] if i in caps)}],",
            f"    gives={r(n['output'])},",
        ]
        for k, label in (("requires", "requires"), ("ensures", "ensures")):
            if k in n:
                L += [f"    {label}=["] + [f"        {r(x)}," for x in n[k]] + ["    ],"]
        if n.get("discharges_trust"):
            L.append("    may_clear_untrusted=True,")
        assert not set(n) - {"name", "inputs", "output", "requires", "ensures", "discharges_trust"}
        L.append(")")
    L.append("")
    for e in g["data_edges"]:
        a, _, port = e["from"].partition(".")
        assert set(e) == {"from", "to"}
        L.append(f"{ident_n(a)}{f'.on({r(port)})' if port else ''}.then({ident_n(e['to'])})")
    L.append("")
    for p in g["obligations"]["properties"]:
        ((k, v),) = [x for x in p.items() if x[0] != "node"]
        L.append(f"app.must_hold({ident_n(p['node'])}, {k}={r(v)})")
    return "\n".join(L) + "\n"


def ident_n(n):
    return re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", n).lower()


class App:
    """Reads a wiring file back into the graph."""

    def __init__(s, name):
        s.g = {
            "name": name,
            "parameters": [],
            "capabilities": [],
            "nodes": [],
            "data_edges": [],
            "obligations": {"outside": {}, "properties": []},
        }

    def handle(s, t):
        s.g["parameters"].append(t)
        s.g["capabilities"].append(t)
        return t

    def input(s, t, from_outside):
        s.g["parameters"].append(t)
        s.g["obligations"]["outside"][t] = from_outside

    def step(
        s, name, takes, handles, gives, requires=None, ensures=None, may_clear_untrusted=False
    ):
        n = {"name": name, "inputs": takes + handles, "output": gives}
        if requires:
            n["requires"] = requires
        if ensures:
            n["ensures"] = ensures
        if may_clear_untrusted:
            n["discharges_trust"] = True
        s.g["nodes"].append(n)
        return Step(s, name)

    def must_hold(s, step, **k):
        s.g["obligations"]["properties"].append({"node": step.name, **k})


class Step:
    def __init__(s, a, name, port=""):
        s.a, s.name, s.port = a, name, port

    def on(s, p):
        return Step(s.a, s.name, p)

    def then(s, o):
        s.a.g["data_edges"].append(
            {"from": s.name + ("." + s.port if s.port else ""), "to": o.name}
        )


def rebuilt(text):
    got = {"records": {}, "enums": {}}
    ns = {
        "App": App,
        "enum": lambda n, v: got["enums"].__setitem__(n, v),
        "record": lambda n, **f: got["records"].__setitem__(n, f),
    }
    exec(text.replace("from wiring import App, enum, record", ""), ns)
    return ns["app"].g, got


g0, g1 = graph(OLD), graph(NEW)
s0, s1 = used(g0, shapes(OLD)), used(g1, shapes(NEW))
w0, w1 = wiring(g0, s0), wiring(g1, s1)
for g, s, w in ((g0, s0, w0), (g1, s1, w1)):
    assert rebuilt(w) == (g, s), "the wiring is not the graph"
print("the wiring rebuilds both graphs")

# ── what the build asks to have accepted ────────────────────────────
from poc import obligations as ob

new = ob.state(NEW)
old = rd(NEW / "graphs/records/accepted.json")["accepted"]
P = rd("proofs/statements.json")["statements"]
P0 = rd(OLD / "proofs/statements.json")["statements"]


def bullets(n):
    return "".join(f"   - {x}\n" for x in P[n]["prose"])


def says(n):
    a, b = P0[n]["prose"], P[n]["prose"]
    return "".join(f"   - now: {x}\n" for x in b if x not in a) + "".join(
        f"   - no longer: {x}\n" for x in a if x not in b
    )


items = []
for d in ob.differences(new, old):
    x = str(d)
    if "Hosts.lean" in x or "component that ships" in x:
        continue  # files of the proofs, not of the change
    if "record shapes" in x:
        for k in s1["records"]:
            if s1["records"][k] != s0["records"].get(k):
                items.append(
                    f"The record `{k}`: "
                    + ", ".join(
                        f"now has `{f}: {t}`"
                        for f, t in s1["records"][k].items()
                        if f not in s0["records"].get(k, {})
                    )
                )
        continue
    n = re.search(r"node (\w+): it is new", x)
    if n:
        q = next(z for z in g1["nodes"] if z["name"] == n[1])
        items.append(
            f"The step `{n[1]}` is new. It takes `{q['inputs'][0]}`, holds "
            + ", ".join(f"`{i}`" for i in q["inputs"] if i in g1["capabilities"])
            + f", and gives `{q['output']}`. What is proved of it:\n"
            + bullets(n[1]).rstrip()
        )
        continue
    if "what the gate adds changed" in x:
        m = re.search(r"proof of (\w+)", x)[1]
        items.append(f"What is proved of `{m}` changed:\n" + says(m).rstrip())
        continue
    if "there is one now" in x:
        continue
    items.append(
        x.split(", ", 1)[1][0].upper()
        + x.split(", ", 1)[1][1:]
        + (" (the build takes this without asking)" if d.harmless else "")
    )
asks = "".join(f"{i}. {x}\n" for i, x in enumerate(items, 1))

# ── effects ─────────────────────────────────────────────────────────
ef = [
    json.loads(
        subprocess.run(
            [sys.executable, str(Path("shown.py").resolve())],
            cwd=r,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    )
    for r in (OLD, NEW)
]


def line(c):
    return f"`{c[0]}` calls `{c[1]}` with " + json.dumps(c[2], ensure_ascii=False)


eff = ""
for a, b in zip(*ef, strict=True):
    eff += f"**{a['case']}**\n\n"
    if (a["calls"], a["result"]) == (b["calls"], b["result"]):
        eff += "- no difference\n\n"
        continue
    eff += "".join(f"- before and after: {line(c)}\n" for c in a["calls"] if c in b["calls"])
    eff += "".join(
        f"- no longer: {line(c)}\n" for c in a["calls"] if c not in b["calls"]
    ) + "".join(f"- now: {line(c)}\n" for c in b["calls"] if c not in a["calls"])
    if a["result"] != b["result"]:
        eff += f"- returned before: `{json.dumps(a['result'])}`\n- returned now: `{json.dumps(b['result'])}`\n"
    eff += "\n"

# ── bodies ──────────────────────────────────────────────────────────
from poc.developer import section_span


def sec(root, n):
    t = (root / "proofs/cores/src/lib.rs").read_text()
    try:
        a, b = section_span(t, n)
    except KeyError:
        return ""
    return t[a:b].strip() + "\n"


def shell(root, n):
    p = root / f"proofs/shells/{n}/src/lib.rs"
    return p.read_text() if p.exists() else ""


def readable(t):
    """A run of code points in a core is wording: shown as the text it is, or a code reviewer could not read it."""

    def f(m):
        s = "".join(chr(int(x, 0)) for x in re.findall(r"0x[0-9a-fA-F]+", m[1]))
        return "&code_points(" + json.dumps(s, ensure_ascii=False) + ")"

    return re.sub(r"&\[((?:0x[0-9a-fA-F]+(?:,\s*)?)+)\]", f, t)


bod = ""
for n, f in (
    ("Shared by the support nodes", "records"),
    ("EscalateToHuman", "escalate_to_human"),
    ("ConfirmEscalation", "confirm_escalation"),
):

    def of(r, n=n, f=f):
        if f != "records":
            return readable(sec(r, n))
        t = (r / "proofs/cores/src/lib.rs").read_text()
        m = t.find("// ── " + n)
        return t[t.index("\n", m) + 1 : t.index("\n// ── ", m)].strip() + "\n" if m >= 0 else ""

    bod += f"```diff\n{diff(of(OLD), of(NEW), f + '.rs')}```\n\n"
    if f != "records":
        bod += f"```diff\n{diff(shell(OLD, f), shell(NEW, f), f + '_shell.rs')}```\n\n"

head = (
    "# A change to review\n\n## The request\n\n"
    + Path("request.md").read_text()
    + "\n## The architect's decisions\n\n"
    + Path("decisions.md").read_text()
    + "\n## What the build asks someone to accept\n\n"
    + asks
    + "\n"
)
gr = (
    "## The change to the graph\n\n```diff\n"
    + diff(compact(g0), compact(g1), "graph.json")
    + "```\n\n```diff\n"
    + diff(rec(s0), rec(s1), "records.json")
    + "```\n\n## The graph after the change\n\n```json\n"
    + compact(g1)
    + "```\n\n## Its records after the change\n\n```json\n"
    + rec(s1)
    + "```\n"
)
es = "## What the system was seen to do outside itself, before and after\n\n" + eff
co = (
    "## The change to the bodies\n\n"
    + bod
    + "## The change to the wiring\n\n```diff\n"
    + diff(w0, w1, "app.py")
    + "```\n\n## The wiring after the change\n\n```python\n"
    + w1
    + "```\n"
)
V = {
    "1-graph": head + gr,
    "2-graph-and-effects": head + es + gr,
    "3-code-and-effects": head + es + co,
}
for k, v in V.items():
    (OUT / f"{k}.md").write_text(v)
    print(k, len(v), "characters", len(v.split()), "words")
# no line of a body in a graph view
lines = {x.strip() for x in (bod).splitlines() if len(x.strip()) > 25 and x[0] in "+-"}
print(
    "body lines in the graph views:",
    [x for x in lines if any(x[1:].strip() in V[k] for k in list(V)[:2])],
)
