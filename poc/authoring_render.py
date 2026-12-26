"""Notebook entry 04's data (measure-stated-contracts 6.1).

    uv run --group poc python -m poc.authoring_render posthoc   # needs the views under var/
    python -m poc.authoring_render                              # from committed records alone

`dist/contracts.json` holds the registered report as it was made (`registered`), and beside it
what was worked out after the run and is no registered outcome (`post_hoc`): where the defects
are, what would have caught them, and an agent's reading of each false statement.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

from .records import Store

REPO = Path(__file__).resolve().parents[1]
RUNS = REPO / "poc" / "authoring-runs"
FOLLOWUP = REPO / "poc" / "authoring-followup-runs"
AUTHORING = REPO / "poc" / "authoring"
NAMES = {"claude-opus-5-6": "opus", "claude-sonnet-5-6": "sonnet"}
GROUPS = {
    "primary": "primary",
    "secondary": "secondary",
    "secondary, without the pilot's tools": "without",
}
PRIMARY = ("F1", "F2")


def records(part: str, runs: Path = RUNS) -> Iterator[dict]:
    store = Store(runs / part)
    for path in sorted((runs / part).rglob("*.json")):
        made = store.get(str(path.relative_to(runs / part))[: -len(".json")])
        assert made is not None
        yield {**made, "at": str(path.relative_to(runs / part))}


# ── worked out after the run, from the behaviour ─────────────────────


GRAPHS = {"F1": ("feed-triage", "triage-item"), "F2": ("customer-support",)}


def the_graphs_own() -> list[dict[str, Any]]:
    """What the graphs themselves state of these nodes' outputs, judged as a model's is. The
    writers were not told that any graph states a contract, by design."""
    from . import authoring_judge as j
    from . import authoring_views as av

    rows = []
    for name, files in GRAPHS.items():
        views = av.load(name)
        stated = {
            n["name"]: n.get("ensures", [])
            for f in files
            for n in json.loads((REPO / "poc" / "as_published" / f"{f}.json").read_text())["nodes"]
        }
        for s in views.subjects.values():
            for text in stated.get(s.node.name, []):
                x = j.judge(s, views.silent(), j.statement(s.node, text, j.operations(s)))
                rows.append({"node": s.node.name, "text": text, "verdict": x.verdict,
                             "breaks": sorted(x.breaks)})  # fmt: skip
    return rows


# Statements no writer made and entry 03 did not try, on the node that dates a run. The second is
# the shape of an example in the writers' own prompt.
UNTRIED = ("date >= '1970-01-01'", "len(date) <= 10")


def untried() -> list[dict[str, Any]]:
    from . import authoring_judge as j
    from . import authoring_views as av

    views = av.load("F1")
    s = next(x for x in views.subjects.values() if x.node.name == "StartRun")
    known = {d.id for d in views.silent() if d.covered}
    out = []
    for text in UNTRIED:
        x = j.judge(s, views.silent(), j.statement(s.node, text, j.operations(s)))
        out.append({"text": text, "verdict": x.verdict, "breaks": len(x.breaks),
                    "past_entry_03": len(set(x.breaks) - known)})  # fmt: skip
    return out


def strictly_without() -> dict[str, dict[str, float]]:
    """The strict count without the two pilot-like nodes, put right. The registered report asked
    of a defect that shows in a kept node and a dropped one that it be caught in both."""
    from . import authoring_judge as j
    from . import authoring_report as rep
    from . import authoring_views as av

    sets = rep.without({n: av.load(n) for n in rep.GROUPS["secondary"]}, rep.PILOT_LIKE)
    keys = {n: set(x.subjects) for n, x in sets.items()}
    need = {
        d.id: {(s.key, i) for s in d.shown if s.key in keys[n]
               for i, view in s.silent.items() if view.obs.output is not None}
        for n, x in sets.items() for d in x.silent()
    }  # fmt: skip
    got: dict[tuple, dict[str, set]] = {}
    key_of = {r["at"]: (r["set_name"], r["key"]) for r in records("asked")}
    for r in records("judged"):
        model, arm, _ = r["at"].split("/")
        name, key = key_of[r["at"]]
        if key not in keys.get(name, ()):
            continue
        hits = got.setdefault((model, arm, r["at"][-6]), {})
        for x in r["judged"]:
            if x["verdict"] == j.TRUE:
                for d, at in x["breaks"].items():
                    hits.setdefault(d, set()).update((key, i) for i in at)
    out: dict[str, dict[str, float]] = {}
    for (model, arm, _), hits in got.items():
        whole = sum(bool(hits.get(d)) and at <= hits[d] for d, at in need.items())
        side = out.setdefault(NAMES[model], {})
        side[arm] = side.get(arm, 0) + whole / 3
    return out


# A line of the language that follows from the decisions and that no told writer wrote, found by a
# reader of this entry.
FIFTH = (
    "GenerateResponse",
    'when out is error: message != \'requested tool "lookup" is outside '
    "this node's capability set'",
)
YEAR_10000 = 253_402_300_800  # a second after the last clock reading in our cases


def told_reach(function_of: Mapping[str, str]) -> dict[str, Any]:
    """What the language can at least say, told: the reviewer's contracts, the line above, and
    entry 03's statements. And the told statements that the last second of year 9999 spares."""
    import dataclasses

    from . import authoring_answers as ans
    from . import authoring_followup as fu
    from . import authoring_judge as j
    from . import authoring_views as av
    from . import observe_typed as typed
    from . import vocabulary as v
    from .generation.subjects import BY_NODE

    said = json.loads(fu.REACH.read_text())["contracts"]["language+decisions"]
    size = Counter(function_of.values())
    reviewer: set[str] = set()
    fifth: set[str] = set()
    ceiling: set[str] = set()
    subjects = {}
    for name in PRIMARY:
        views = av.load(name)
        ceiling |= {d.id for d in views.silent() if d.covered}
        for s in views.subjects.values():
            subjects[s.node.name] = s
            for text in said.get(s.node.name, []):
                x = j.judge(s, views.silent(), j.statement(s.node, text, j.operations(s)))
                reviewer |= set(x.breaks)
            if s.node.name == FIFTH[0]:
                x = j.judge(s, views.silent(), j.statement(s.node, FIFTH[1], j.operations(s)))
                assert x.verdict == j.TRUE
                fifth = set(x.breaks)

    def reach(hit: set[str]) -> dict[str, Any]:
        by = Counter(function_of[d] for d in hit)
        mean = sum(by[f] / n for f, n in size.items()) / len(size)
        return {"defects": len(hit), "functions": len(by), "mean": mean}

    last = max(typed.cases("StartRun"), key=lambda c: c.host.clock)
    after = dataclasses.replace(last, host=dataclasses.replace(last.host, clock=YEAR_10000))
    obs = typed.observe(after, typed.shipped(BY_NODE["StartRun"].component))
    view = v.View(subjects["StartRun"].reference[0].inputs, ans.replay(after, obs))
    s = dataclasses.replace(subjects["StartRun"], reference=[view])
    broken, contracts = set(), set()
    for r in records("judged", FOLLOWUP):
        _, condition, at = r["at"].split("/")
        if "decisions" not in condition or ".StartRun." not in at:
            continue
        for x in r["judged"]:
            check = (j.statement(s.node, x["text"], j.operations(s))
                     if condition.startswith("language") else j.free.admit(x["text"]))  # fmt: skip
            if x["verdict"] == j.TRUE and j.judge(s, [], check).verdict == j.FALSE:
                broken.add(x["text"])
                contracts.add(r["at"])
    return {
        "line": {"node": FIFTH[0], "text": FIFTH[1], "breaks": len(fifth)},
        "reviewer": reach(reviewer),
        "with_the_line": reach(reviewer | fifth),
        "with_entry_03": reach(reviewer | fifth | ceiling),
        "ceiling_alone": sorted({function_of[d] for d in ceiling - reviewer - fifth}),
        "year_10000": {"date": obs.output.date, "last_tried": last.host.clock,
                       "statements": len(broken), "contracts": len(contracts)},
    }  # fmt: skip


def posthoc() -> dict[str, Any]:
    """Each primary function's defects, and what the ceiling needs to reach them."""
    from . import authoring_judge as j
    from . import authoring_views as av

    functions: dict[str, dict] = {}
    defects: dict[str, str] = {}
    unstated: set[str] = set()  # reached only by naming the length ten, which no brief states
    for name in PRIMARY:
        views = av.load(name)
        silent = views.silent()
        for d in silent:
            x = functions.setdefault(d.where, {"defects": 0, "ceiling": 0})
            x["defects"] += 1
            x["ceiling"] += d.covered
            defects[d.id] = d.where
        for s in views.subjects.values():
            by: dict[str, set[str]] = {}
            for x in (j.judge(s, silent, a) for a in j.ceiling(s)):
                for d in x.breaks:
                    by.setdefault(d, set()).add(x.text)
            unstated |= {d for d, texts in by.items() if all(re.search(r"\b10$", t) for t in texts)}
    return {
        "functions": functions,
        "function_of": defects,
        "need_the_length": sorted(unstated),
        "the_graphs_own": the_graphs_own(),
        "strictly_without": strictly_without(),
        "untried": untried(),
        "told_reach": told_reach(defects),
    }


# ── the entry's data ─────────────────────────────────────────────────


def two(x: float | None) -> str:
    return "none" if x is None else f"{x:.2f}"


def percent(x: float | None) -> str:
    if x is None:
        return "none"
    p = 100 * x
    return f"{p:.0f}%" if p >= 10 or p == 0 else f"{p:.1f}%"


def count(x: float) -> str:
    return f"{x:.0f}" if abs(x - round(x)) < 1e-6 else f"{x:.1f}"


def _belief(b: Mapping[str, Any]) -> dict[str, Any]:
    def said(x: Mapping[str, Any]) -> str:
        lo, hi = x["interval_90"]
        return f"{percent(x['median'])} ({percent(lo)} to {percent(hi)})"

    return {
        "agree": b["the_priors_agree"],
        **{p: {t: said(b[p][t]) for t in ("before", "after")} for p in ("stated", "weak")},
    }


def _arm(x: Mapping[str, Any]) -> dict[str, Any]:
    kinds = ("caught", "beyond", "strictly", "unforgiving")
    verdicts = x["statements"]
    return {
        "false": percent(x["false"]),
        "any_false": percent(x["any_false"]),
        "contracts": x["contracts"],
        "with_a_false_one": round(x["any_false"] * x["contracts"]),
        "statements": {
            "all": sum(verdicts.values()),
            **{v: verdicts.get(v, 0) for v in ("true", "false", "vacuous", "unusable")},
        },
        "idle": x["true_and_catching_nothing"],
        "nodes_silent": x["nodes_with_none_true_or_false"],
        "defects": x["defects"],
        "functions": x["functions"],
        "absent_only": x["absent_only"],
        **{
            k: {"n": count(x[k]["defects"]), "mean": percent(x[k]["mean_over_functions"])}
            for k in kinds
        },
        "tool": {k: count(x["tool"][k]) for k in ("defects", "caught", "beyond")},
        "forms": sorted(([k, n] for k, n in x["forms"].items()), key=lambda t: (-t[1], t[0])),
        "belief": {k: _belief(b) for k, b in x["belief"].items()},
    }


def _group(x: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "ceiling": x["ceiling"],
        "rule": {
            a: {"n": count(r["defects"]), "mean": percent(r["mean_over_functions"])}
            for a, r in x["rule"].items()
        },
        **{
            NAMES[m]: {
                "language": _arm(y["language"]),
                "free": _arm(y["free"]),
                "difference": two(y["free_less_language"]),
                "past_the_ceiling": len(y["past_the_ceiling"]),
            }
            for m, y in x["models"].items()
        },
    }


# What a statement of the language says, for the count of what the models chose to say.
_KINDS = (
    ("a value is passed on", re.compile(r"^(when out is \w+: )?(out|sent)[\w.]* == in\d")),
    ("elements come from the input", re.compile(r"^each .*: it in in\d")),
    ("a field is present", re.compile(r"present\(")),
    ("one of a type's values", re.compile(r" in \[")),
    ("a bound on calls", re.compile(r"^calls\(")),
    ("a text is not empty", re.compile(r"len\(.*\) > 0$")),
)


def kind(text: str) -> str:
    return next((name for name, p in _KINDS if p.search(text)), "other")


# The functions whose defects lie in how a node reads what a model or a service answered. Neither
# form is shown an answer. Sorted by reading the bodies: a judgement, made after the run. By
# function and not by node: `parse_message::entities` reads the customer's own message, and
# `classify_item::run` decides from an importance that the output shows.
READS_AN_ANSWER = {
    ("parse_message", "classify"), ("classify_item", "category_of"),
    ("classify_item", "importance_of"), ("load_subscriptions", "run"),
    ("moderate_content", "run"), ("summarise_item", "one_line"), ("compose_digest", "one_line"),
    ("generate_response", "run"),
}  # fmt: skip


def cannot_break(text: str) -> bool:
    """Whether any body that type-checks keeps the statement: a field that is always there, one
    of all the values its type has, or an unsigned number that is not below zero."""
    return kind(text) in ("a field is present", "one of a type's values") or text.endswith(">= 0")


def _without_the_unbreakable(model: str) -> dict[str, Any]:
    """S1 over what a body could break, for one model."""
    held: dict[str, list[float]] = {}
    said = dropped = 0
    keys = {r["at"]: r for r in records("asked")}
    for r in records("judged"):
        a = keys[r["at"]]
        if (a["model"], a["arm"]) != (model, "language") or a["set_name"] not in PRIMARY:
            continue
        said += len(r["judged"])
        rest = [x for x in r["judged"] if not cannot_break(x["text"])]
        dropped += len(r["judged"]) - len(rest)
        verdicts = [x["verdict"] for x in rest if x["verdict"] in ("true", "false")]
        if verdicts:
            share = verdicts.count("false") / len(verdicts)
            held.setdefault(a["key"], []).append(share)
    means = [sum(x) / len(x) for x in held.values()]
    return {"unbreakable": dropped, "of": said, "nodes": len(means),
            "false": percent(sum(means) / len(means))}  # fmt: skip


def _grouped(readings: list[dict]) -> list[dict]:
    """One row for each node's false statements, with who wrote them."""
    rows: dict[tuple, dict] = {}
    for x in readings:
        row = rows.setdefault((x["node"], x["arm"], x["why"]), {**x, "writers": []})
        row["writers"].append(f"{NAMES[x['model']].title()} {x['repetition']}")
    return [{**r, "writers": ", ".join(r["writers"])} for r in rows.values()]


def _after(report: Mapping[str, Any], held: Mapping[str, Any]) -> dict[str, Any]:
    primary = report["primary"]["models"]
    rows = []
    for name, x in sorted(held["functions"].items(), key=lambda t: -t[1]["defects"]):
        crate, _, function = name.partition("::")
        mine = [d for d, f in held["function_of"].items() if f == name]
        rows.append({
            "node": crate.removeprefix("node_"),
            "function": "run" if function.endswith("::run") else function,
            "defects": x["defects"],
            "ceiling": x["ceiling"],
            **{
                f"{NAMES[m]}_{arm}": count(sum(y[arm]["by_defect"][d] for d in mine))
                for m, y in primary.items()
                for arm in ("language", "free")
            },
        })  # fmt: skip
    first = rows[0]
    said = Counter(
        kind(t)
        for r in records("asked")
        if r["arm"] == "language" and r["set_name"] in PRIMARY
        for t in r["kept"]
    )
    readings = json.loads((AUTHORING / "false-readings.json").read_text())
    long = Counter(held["function_of"][d] for d in held["need_the_length"])
    x = held["functions"]
    fetch = [
        r for r in records("asked") if r["arm"] == "language" and r["key"].startswith("FetchFeeds")
    ]
    return {
        "ceiling_mean": percent(sum(f["ceiling"] / f["defects"] for f in x.values()) / len(x)),
        "ceiling_mean_without_the_length": percent(
            sum((f["ceiling"] - long[n]) / f["defects"] for n, f in x.items()) / len(x)
        ),
        "untried": held["untried"],
        "read_an_answer": sum(
            r["defects"] for r in rows if (r["node"], r["function"]) in READS_AN_ANSWER
        ),
        "free_reaches": {
            "functions": sum(float(r["opus_free"]) + float(r["sonnet_free"]) > 0 for r in rows),
            "nodes": len(
                {r["node"] for r in rows if float(r["opus_free"]) + float(r["sonnet_free"])}
            ),
        },
        "unbreakable": {n: _without_the_unbreakable(m) for m, n in NAMES.items()},
        "membership": {
            "contracts": len(fetch),
            "asked_for_it": sum("in in0.urls" in r["replies"][0] for r in fetch),
            "kept_it": sum(any("in in0.urls" in t for t in r["kept"]) for r in fetch),
        },
        "functions": rows,
        "elsewhere": {
            "defects": sum(r["defects"] for r in rows[1:]),
            "ceiling": sum(r["ceiling"] for r in rows[1:]),
            **{
                k: count(sum(float(r[k]) for r in rows[1:]))
                for k in first
                if k.endswith(("_language", "_free"))
            },
        },
        "need_the_length": len(held["need_the_length"]),
        "the_graphs_own": {
            "statements": [{**x, "breaks": len(x["breaks"])} for x in held["the_graphs_own"]],
            "caught": len(
                {d for x in held["the_graphs_own"] if x["verdict"] == "true" for d in x["breaks"]}
            ),
        },
        "strictly_without": {
            m: {a: count(n) for a, n in x.items()} for m, x in held["strictly_without"].items()
        },
        "said": [[k, n] for k, n in said.most_common()],
        "said_in_all": sum(said.values()),
        "readings": _grouped(readings["statements"]),
        "read": len(readings["statements"]),
        "sample": readings["sample"],
        "fresh_cases": readings["fresh_cases"],
        "read_as": dict(Counter(x["reading"] for x in readings["statements"])),
        "from_the_harness": sum(x["harness"] for x in readings["statements"]),
    }


def _run(runs: Path = RUNS) -> dict[str, Any]:
    asked = list(records("asked", runs))
    windows = [u["seven_day"] for r in asked for u in r["usage"] if u.get("seven_day") is not None]
    return {
        "contracts": len(asked),
        "calls": sum(len(r["replies"]) for r in asked),
        "repaired": sum(len(r["replies"]) > 1 for r in asked),
        "twice": sum(len(r["replies"]) > 2 for r in asked),
        "refused": sum(len(r["refused"]) for r in asked),
        "malformed": sum(bool(r["malformed"]) for r in asked),
        "empty": {
            g: sum(not r["kept"] and (r["set_name"] in PRIMARY) == (g == "primary") for r in asked)
            for g in ("primary", "secondary")
        },
        "window": [round(100 * min(windows)), round(100 * max(windows))],
    }


def _points(b: Mapping[str, Any]) -> str:
    lo, hi = (round(100 * x) for x in b["interval_90"])
    return f"{round(100 * b['median'])} ({lo} to {hi})"


def _followup(function_of: Mapping[str, str], past: Mapping[str, Any]) -> dict[str, Any]:
    """The second run's report, by condition; and, not registered, where it caught and with what."""
    report = Store(FOLLOWUP).get("report")
    if report is None:
        raise SystemExit("the follow-up run has no report")
    registered = json.loads((REPO / "poc" / "authoring-followup-registration.json").read_text())
    judged = list(records("judged", FOLLOWUP))
    size = Counter(function_of.values())
    models: dict[str, Any] = {}
    for m, x in report["models"].items():
        table = []
        for name, n in size.most_common():
            crate, _, function = name.partition("::")
            mine = [d for d, f in function_of.items() if f == name]
            table.append({
                "node": crate.removeprefix("node_"),
                "function": "run" if function.endswith("::run") else function,
                "defects": n,
                **{c: count(sum(y["by_defect"][d] for d in mine))
                   for c, y in x["conditions"].items()},
            })  # fmt: skip
        told = [(r["at"].split("/")[2].split(".")[1], s["text"], len(s["breaks"]))
                for r in judged if r["at"].startswith(f"{m}/language+decisions/")
                for s in r["judged"] if s["breaks"]]  # fmt: skip
        wrong = Counter(
            (r["at"].split("/")[1], r["at"].split("/")[2].split(".")[1])
            for r in judged if r["at"].startswith(f"{m}/")
            for s in r["judged"] if s["verdict"] == "false"
        )  # fmt: skip
        models[NAMES[m]] = {
            "conditions": {c: _arm(y) for c, y in x["conditions"].items()},
            "contrasts": {
                k: {"points": f"{100 * y['mean_over_functions']:.0f}",
                    "defects": count(y["defects"]),
                    **{p: {t: _points(y["belief"][p][t]) for t in ("before", "after")}
                       for p in ("weak", "stated")},
                    "above_zero": {p: "over 99%" if y["belief"][p]["after"]["above_zero"] > 0.99
                                   else percent(y["belief"][p]["after"]["above_zero"])
                                   for p in ("weak", "stated")}}
                for k, y in x["contrasts"].items()
            },
            "caught_in_no_condition": len(x["caught_in_no_condition"]),
            "functions": table,
            "what_caught": [{"node": n, "statement": t, "breaks": b, "times": k}
                            for (n, t, b), k in sorted(Counter(told).items(),
                                                       key=lambda z: -z[0][2])],
            "false_by_node": [[c, n, k] for (c, n), k in sorted(wrong.items())],
        }  # fmt: skip
    return {
        "registration_commit": report["registration_commit"][:7],
        "run": _run(FOLLOWUP),
        "reach": {c: {"n": y["defects"], "mean": percent(y["mean_over_functions"]),
                      "functions": y["functions"]}
                  for c, y in registered["can_reach_at_least"].items()},
        "models": models,
        "told_reach": {**past, **{k: {**past[k], "mean": percent(past[k]["mean"])}
                                  for k in ("reviewer", "with_the_line", "with_entry_03")}},
    }  # fmt: skip


def render() -> dict[str, Any]:
    report = Store(RUNS).get("report")
    if report is None:
        raise SystemExit("the run has no report")
    held = json.loads((AUTHORING / "posthoc.json").read_text())
    return {
        "followup": _followup(held["function_of"], held["told_reach"]),
        "registration_commit": report["registration_commit"][:7],
        "run": _run(),
        "registered": {short: _group(report[g]) for g, short in GROUPS.items()},
        "post_hoc": _after(report, held),
    }


def main(argv: list[str]) -> int:
    if argv == ["posthoc"]:
        path = AUTHORING / "posthoc.json"
        path.write_text(json.dumps(posthoc(), indent=1, sort_keys=True) + "\n")
    else:
        path = REPO / "dist" / "contracts.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(render(), indent=1, sort_keys=True) + "\n")
    print(f"wrote {path.relative_to(REPO)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
