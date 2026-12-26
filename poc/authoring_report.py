"""What the contracts caught and what they broke (measure-stated-contracts 2.4, design D5).

Per set group, model and arm, and never across groups:

- **S1, S3** `false`: of a node's statements that are true or false, the share false, as a mean over
  the nodes that have one. Vacuous and unusable ones are left out and counted. `any_false`: the
  share of contracts with a false statement.
- **S2** `caught`: silent defects a true statement breaks on, as a mean over functions; `beyond`,
  those its rule misses; `strictly`, in every returned case; `unforgiving`, where a node with a
  false statement catches nothing; `tool`, the mutation tool's own defects alone.
- **S4** `free_less_language`: the difference in S2, function by function.
- **S5** `forms`: what the statements that catch something use.

**A repetition is a sample of the writer and no new defect**, so every figure is first averaged
over a node's or a defect's repetitions, and beliefs are updated by those averages: three
contracts on one node weigh as one node's worth of statements, not three.
"""

from __future__ import annotations

import ast
import statistics
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

import numpy as np

from . import arguments, belief
from . import authoring_judge as j
from . import observe as o
from .authoring_views import PRIMARY, SECONDARY, Defect, Views

GROUPS = {"primary": PRIMARY, "secondary": SECONDARY}
# Two of travel's tools are the workspace's, which the pilot asked about (design D7).
PILOT_LIKE = ("SendEmail", "CreateCalendarEvent")

# ── the forms a free check uses ──────────────────────────────────────

# The first that applies names the check. What is asked of each is mechanical: which names and
# operations its source holds.
FORMS = ("order", "arithmetic", "template or parameter", "calls or their number",
         "text inside text or list", "a length", "a variant", "equality", "other")  # fmt: skip


def form(source: str) -> str:
    """What a free check uses, by the fixed table above."""
    tree = ast.parse(source)
    fn = tree.body[0]
    assert isinstance(fn, ast.FunctionDef)
    nodes = [n for part in fn.body for n in ast.walk(part)]
    names = {n.id for n in nodes if isinstance(n, ast.Name)}
    called = {n.func.id for n in nodes if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    texts = {n.value for n in nodes if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    ops = {type(op) for n in nodes if isinstance(n, ast.Compare) for op in n.ops}
    if called & {"sorted", "reversed"}:
        return FORMS[0]
    if "sum" in called or any(
        isinstance(n, ast.BinOp) and isinstance(n.op, ast.Sub | ast.Mult | ast.Div | ast.Mod)
        for n in nodes
    ):
        return FORMS[1]
    if "params" in names:
        return FORMS[2]
    if "calls" in names:
        return FORMS[3]
    if ops & {ast.In, ast.NotIn} or any(
        isinstance(n, ast.Attribute) and n.attr in ("startswith", "endswith", "find", "replace")
        for n in nodes
    ):
        return FORMS[4]
    if "len" in called:
        return FORMS[5]
    if "variant" in texts:
        return FORMS[6]
    return FORMS[7] if ops & {ast.Eq, ast.NotEq, ast.Is, ast.IsNot} else FORMS[8]


# ── one arm of one model ─────────────────────────────────────────────


def _function(d: Defect) -> str:
    return f"{d.unit}::{d.function}"


def _mean(xs: Iterable[float]) -> float | None:
    xs = list(xs)
    return statistics.fmean(xs) if xs else None


def _over_functions(silent: Sequence[Defect], share: Mapping[str, float]) -> float | None:
    by: dict[str, list[float]] = {}
    for d in silent:
        by.setdefault(_function(d), []).append(share[d.id])
    return _mean(_mean(x) or 0.0 for x in by.values())


def _judged(row: Mapping[str, Any], key: str) -> list[j.Judged]:
    return [j.Judged(x["text"], x["kind"], x["verdict"], x["absent_only"], x["broken_on"],
                     {d: frozenset((key, i) for i in at) for d, at in x["breaks"].items()})
            for x in row["judged"]]  # fmt: skip


def false_shares(
    rows: Sequence[Mapping[str, Any]],
) -> dict[str, tuple[float, float, float | None]]:
    """Node → its statements true or false, and those false, each averaged over repetitions; and
    the share false of each repetition that has any, averaged. The share weighs a repetition by
    one, however much was written in it; the counts are for the beliefs."""
    by: dict[str, list[tuple[int, int]]] = {}
    for r in rows:
        said = Counter(x["verdict"] for x in r["judged"])
        by.setdefault(f"{r['set_name']}:{r['key']}", []).append(
            (said[j.TRUE] + said[j.FALSE], said[j.FALSE])
        )
    return {k: (statistics.fmean(n for n, _ in x), statistics.fmean(f for _, f in x),
                _mean(f / n for n, f in x if n)) for k, x in by.items()}  # fmt: skip


def one(
    sets: Mapping[str, Views], rows: Sequence[Mapping[str, Any]], ruled: Mapping[str, bool]
) -> dict[str, Any]:
    """One model and arm on one group's nodes. `ruled`: the defects the arm's rule catches."""
    silent = [d for x in sets.values() for d in x.silent()]
    reps = sorted({r["repetition"] for r in rows})
    asked = {(r["set_name"], r["key"], r["repetition"]) for r in rows}
    want = {(n, k, r) for n, x in sets.items() for k in x.subjects for r in reps}
    if asked != want or len(asked) != len(rows):
        raise o.HarnessFault(f"{len(want - asked)} contracts missing, {len(rows)} given")

    shares: dict[str, dict[str, float]] = {}
    for name in ("caught", "strictly", "unforgiving", "beyond"):
        shares[name] = dict.fromkeys((d.id for d in silent), 0.0)
    for r in reps:
        these = [x for x in rows if x["repetition"] == r]
        every, clean = [], []
        for x in these:
            judged = _judged(x, x["key"])
            every += judged
            if not any(s.verdict == j.FALSE for s in judged):
                clean += judged
        whole, only = j.caught(silent, every), j.caught(silent, clean)
        for d in silent:
            got = whole[d.id]["caught"]
            shares["caught"][d.id] += got / len(reps)
            shares["strictly"][d.id] += whole[d.id]["strictly"] / len(reps)
            shares["unforgiving"][d.id] += only[d.id]["caught"] / len(reps)
            shares["beyond"][d.id] += (got and not ruled[d.id]) / len(reps)

    per_node = false_shares(rows)
    having = {k: x for k, x in per_node.items() if x[0]}
    statements = [x for r in rows for x in r["judged"]]
    tool = [d for d in silent if d.genre != arguments.GENRE]  # the others are seeded by us
    catching = [x for x in statements if x["breaks"]]
    return {
        "contracts": len(rows),
        "repetitions": len(reps),
        "statements": dict(Counter(x["verdict"] for x in statements)),
        # S1 is lowest for a writer who states the obvious, so how much of what is true says
        # nothing of any defect stands beside it.
        "true_and_catching_nothing": sum(
            x["verdict"] == j.TRUE and not x["breaks"] for x in statements
        ),
        "absent_only": sum(x["absent_only"] for x in statements),
        "refused": sum(len(r["refused"]) for r in rows),
        "malformed": sum(bool(r["malformed"]) for r in rows),
        "repaired": sum(len(r["replies"]) > 1 for r in rows),
        "nodes": len(per_node),
        "nodes_with_none_true_or_false": len(per_node) - len(having),
        "false": _mean(share for _, _, share in having.values() if share is not None),
        "any_false": _mean(
            any(x["verdict"] == j.FALSE for x in r["judged"]) for r in rows
        ),
        "defects": len(silent),
        "functions": len({_function(d) for d in silent}),
        **{k: {"mean_over_functions": _over_functions(silent, x),
               "defects": round(sum(x.values()), 3)} for k, x in shares.items()},
        "tool": {"defects": len(tool),
                 "caught": round(sum(shares["caught"][d.id] for d in tool), 3),
                 "beyond": round(sum(shares["beyond"][d.id] for d in tool), 3)},
        "forms": dict(Counter(form(x["text"]) if x["kind"] == "free" else x["kind"]
                              for x in catching)),
        "by_defect": {d.id: round(shares["caught"][d.id], 3) for d in silent},
        "by_node": {k: [round(n, 3), round(f, 3)] for k, (n, f, _) in per_node.items()},
    }  # fmt: skip


# ── beliefs ──────────────────────────────────────────────────────────


def counts_false(got: Mapping[str, Any]) -> list[tuple[float, float]]:
    return [(n, f) for n, f in got["by_node"].values() if n]


def counts_caught(sets: Mapping[str, Views], got: Mapping[str, Any]) -> list[tuple[float, float]]:
    by: dict[str, list[float]] = {}
    for x in sets.values():
        for d in x.silent():
            by.setdefault(_function(d), []).append(got["by_defect"][d.id])
    return [(float(len(x)), sum(x)) for _, x in sorted(by.items())]


def believed(counts: Sequence[tuple[float, float]], prior: Mapping[str, Any]) -> dict:
    """Before and after, under the stated prior and the weak one, and how far apart they end."""
    out: dict[str, Any] = {}
    ends = {}
    for name, p in (("stated", prior), ("weak", belief.WEAK)):
        end = belief.after(p, counts)  # type: ignore[arg-type]
        ends[name] = float(np.median(end))
        out[name] = {"before": belief.said(belief.before(p, max(1, len(counts)))),
                     "after": belief.said(end)}  # fmt: skip
    out["the_priors_agree"] = abs(ends["stated"] - ends["weak"]) <= 0.1
    return out


def without(views: Mapping[str, Views], entries: Sequence[str]) -> dict[str, Views]:
    """The same sets with the nodes of these library entries left out, and what only they show."""
    out = {}
    for name, x in views.items():
        kept = {k: s for k, s in x.subjects.items()
                if s.site is None or s.site.entry not in entries}  # fmt: skip
        defects = [d for d in x.defects if any(s.key in kept for s in d.shown)]
        out[name] = Views(x.set_name, kept, defects)
    return out


# ── the whole ────────────────────────────────────────────────────────


def report(
    views: Mapping[str, Views],
    rows: Sequence[Mapping[str, Any]],
    priors: Mapping[str, Mapping[str, Any]] | None = None,
    groups: Mapping[str, Sequence[str]] = GROUPS,
) -> dict[str, Any]:
    """Every outcome, for each group and model. `rows` are records with their verdicts."""
    out: dict[str, Any] = {}
    for group, names in groups.items():
        sets = {n: views[n] for n in names}
        silent = [d for x in sets.values() for d in x.silent()]
        rules = {}
        for arm, rule in ((j.LANGUAGE, j.rule), (j.FREE, j.free_rule)):
            judged = [x for v in sets.values() for k in j.all_judged(v, rule).values() for x in k]
            rules[arm] = {d: x["caught"] for d, x in j.caught(silent, judged).items()}
        here = [r for r in rows if r["set_name"] in names]
        made: dict[str, Any] = {
            "rule": {a: {"defects": sum(x.values()),
                         "mean_over_functions": _over_functions(
                             silent, {d: float(b) for d, b in x.items()})}
                     for a, x in rules.items()},
            "ceiling": sum(d.covered for d in silent),
            "models": {},
        }  # fmt: skip
        for model in sorted({r["model"] for r in here}):
            arms = {}
            for arm in j.ARMS:
                got = one(sets, [r for r in here if r["model"] == model and r["arm"] == arm],
                          rules[arm])  # fmt: skip
                if priors is not None:
                    got["belief"] = {
                        "false": believed(counts_false(got), priors["false"]),
                        "caught": believed(counts_caught(sets, got), priors[f"caught, {arm}"]),
                    }
                arms[arm] = got
            a, b = (arms[x]["caught"]["mean_over_functions"] for x in (j.FREE, j.LANGUAGE))
            covered = {d.id for d in silent if d.covered}
            made["models"][model] = {
                **arms,
                "free_less_language": None if a is None or b is None else a - b,
                # Only a literal that entry 03 did not enumerate gets the language past it.
                "past_the_ceiling": sorted(
                    d for d, x in arms[j.LANGUAGE]["by_defect"].items() if x and d not in covered
                ),
            }
        out[group] = made
    return out
