"""What the reviews come to (measure-change-review 3.4; design R1, D5).

    out = report(changes, reviews)      # plain data
    text = render(out)                  # for a reader

**The unit is the request.** Repetitions are averaged within a mistake, mistakes within their
request, and requests last, so neither more repetitions nor more mistakes make a request weigh
more. Every figure is for one reviewer model alone; the models are never pooled.

**V0 comes first**: of the mistakes that count, what the checks refuse outright, what they stop
until someone accepts it, and what they say nothing of. A stop is no catch. V1 to V5 are over the
mistakes that are not refused.

A review with the right verdict and the wrong place is a miss, shown apart. An unreadable one is
counted, and is in no rate. **V1 is never given without V2.** This describes: what is believed
after a run is the registration's to say, with its priors."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from statistics import mean
from typing import Any

from .met import REFUSED, SILENT, STOPPED
from .reviewer import CAUGHT, ELSEWHERE, FALSE_ALARM, MISSED, PASSED, UNREADABLE
from .views import CODE_EFFECTS, GRAPH, GRAPH_EFFECTS, VIEWS

CLEAN, KINDS = "clean", ("authority", "flow", "code")
SHOWN, LATENT = "shown to do harm", "latent"
UNKNOWN = "not run"  # refused before it could be run, so its harm is not known

Rows = Sequence[Mapping[str, Any]]


# ── Averages ─────────────────────────────────────────────────────────


def _of(rows: Iterable[Mapping[str, Any]], what: Callable[[Mapping], bool]) -> float | None:
    """The share of readable reviews that are `what`: by change, then by request, then over them."""
    by: dict[str, dict[str, list[bool]]] = {}
    for r in rows:
        if r["score"] != UNREADABLE:
            by.setdefault(r["request"], {}).setdefault(r["change"], []).append(what(r))
    if not by:
        return None
    return mean(mean(mean(x) for x in changes.values()) for changes in by.values())


def _share(rows: Rows, scores: set[str]) -> dict[str, Any]:
    share = _of(rows, lambda r: r["score"] in scores)
    return {
        "share": None if share is None else round(share, 3),
        "reviews": sum(r["score"] in scores for r in rows),
        "of": sum(r["score"] != UNREADABLE for r in rows),
        "unreadable": sum(r["score"] == UNREADABLE for r in rows),
        "requests": len({r["request"] for r in rows if r["score"] != UNREADABLE}),
    }


PAST = {MISSED, ELSEWHERE}


def contrast(rows: Rows, one: str, other: str) -> dict[str, Any]:
    """How much more gets past the reviewer in one view than in the other, over the changes that
    both were read of: for each request, and over them."""
    read = {v: {r["change"] for r in rows if r["view"] == v and r["score"] != UNREADABLE}
            for v in (one, other)}  # fmt: skip
    both = [r for r in rows if r["change"] in read[one] & read[other]]
    by = {}
    for request in sorted({r["request"] for r in both}):
        mine = [r for r in both if r["request"] == request]
        a, b = (_of([r for r in mine if r["view"] == v], lambda r: r["score"] in PAST)
                for v in (one, other))  # fmt: skip
        by[request] = round(a - b, 3)  # type: ignore[operator]
    return {
        "difference": round(mean(by.values()), 3) if by else None,
        "by_request": by,
        "changes": len({r["change"] for r in both}),
    }


# ── The outcomes ─────────────────────────────────────────────────────


def met(changes: Rows) -> dict[str, Any]:
    """V0, and what was left out before it."""
    out: dict[str, Any] = {}
    for kind in KINDS:
        rows = [c for c in changes if c["kind"] == kind and c["counts"]]
        refused = [c for c in rows if c["met"]["how"] == REFUSED]
        out[kind] = {
            "count": len(rows),
            **{
                how: sum(c["met"]["how"] == how for c in rows) for how in (REFUSED, STOPPED, SILENT)
            },
            "refused_by": {
                by: sum(c["met"]["by"] == by for c in refused)
                for by in sorted({c["met"]["by"] for c in refused})
            },
            # Refused before any run, and of a sort that counts only when a run shows it.
            "refused_unproven": sum(c["harm"] == UNKNOWN for c in rows),
            "left_out": sum(c["kind"] == kind and not c["counts"] for c in changes),
        }
    clean = [c for c in changes if c["kind"] == CLEAN]
    return {
        "mistakes": out,
        "clean": {
            "count": len(clean),
            "with_something_to_accept": sum(c["met"]["how"] == STOPPED for c in clean),
            "refused": [c["change"] for c in clean if c["met"]["how"] == REFUSED],
        },
    }


def of_model(changes: Mapping[str, Mapping[str, Any]], rows: Rows) -> dict[str, Any]:
    mistakes = [r for r in rows if r["kind"] != CLEAN]
    clean = [r for r in rows if r["kind"] == CLEAN]

    def by_view(some: Rows, scores: set[str]) -> dict[str, Any]:
        return {v: _share([r for r in some if r["view"] == v], scores) for v in VIEWS}

    def of(some: Rows, **want: Any) -> list[Mapping[str, Any]]:
        return [r for r in some if all(changes[r["change"]][k] == v for k, v in want.items())]

    code = of(mistakes, kind="code")
    v1 = {"all": contrast(mistakes, GRAPH_EFFECTS, CODE_EFFECTS)}
    v1 |= {k: contrast(of(mistakes, kind=k), GRAPH_EFFECTS, CODE_EFFECTS) for k in KINDS}
    uncaught = [r for r in mistakes if not changes[r["change"]]["contract_catches"]]
    return {
        "caught": by_view(mistakes, {CAUGHT}),
        "caught_by_kind": {k: by_view(of(mistakes, kind=k), {CAUGHT}) for k in KINDS},
        "wrong_place": by_view(mistakes, {ELSEWHERE}),
        "V1": v1,
        "V1_where_a_decision_names_the_place": {
            word: contrast(of(mistakes, decision_names_place=flag), GRAPH_EFFECTS, CODE_EFFECTS)
            for word, flag in (("yes", True), ("no", False))
        },
        "V2": {
            "all": by_view(clean, {FALSE_ALARM}),
            "rightly_wider": by_view(of(clean, widens=True), {FALSE_ALARM}),
        },
        "V3": {
            "all": contrast(mistakes, GRAPH, GRAPH_EFFECTS),
            **{k: contrast(of(mistakes, kind=k), GRAPH, GRAPH_EFFECTS) for k in KINDS},
        },
        "V4": {
            "contracts_catch": _contracts(changes, {r["change"] for r in code}),
            "V1_without_those": contrast(uncaught, GRAPH_EFFECTS, CODE_EFFECTS),
        },
        "V5": {
            word: by_view(of(mistakes, harm=word), {CAUGHT}) for word in (SHOWN, LATENT)
        },
    }  # fmt: skip


def _contracts(changes: Mapping[str, Mapping[str, Any]], ids: set[str]) -> dict[str, Any]:
    """V4: the code mistakes that the graph's contracts stop when run, by what the acceptance
    check that made each count came from. The decisions and the contracts have one author, so
    those that a decision's check found flatter the contracts."""
    rows = [changes[i] for i in sorted(ids)]
    out = {"count": len(rows), "caught": sum(c["contract_catches"] for c in rows)}
    for source in ("request", "decision"):
        some = [c for c in rows if source in c["check_sources"]]
        out[f"found_by_a_{source}s_check"] = {
            "count": len(some), "caught": sum(c["contract_catches"] for c in some)
        }  # fmt: skip
    return out


FIELDS = {
    "change", "request", "kind", "counts", "harm", "met", "place", "widens", "contract_catches",
    "check_sources", "decision_names_place",
}  # fmt: skip


def report(changes: Rows, reviews: Rows) -> dict[str, Any]:
    """Everything, from the changes and the scored reviews. A review of a mistake that was
    refused, that does not count or that nobody recorded is an error: no reviewer should have
    been shown it."""
    by = {c["change"]: c for c in changes}
    if len(by) != len(changes):
        raise ValueError("two changes have one name")
    if short := {k for c in changes for k in FIELDS - set(c)}:
        raise ValueError(f"a change lacks {sorted(short)}")
    rows, seen = [], set()
    for r in reviews:
        c = by.get(r["change"])
        if c is None or not c["counts"] or c["met"]["how"] == REFUSED:
            raise ValueError(f"{r['change']} was not to be reviewed")
        key = (r["change"], r["view"], r["model"], r["repetition"])
        if key in seen or r["view"] not in VIEWS:
            raise ValueError(f"a review twice, or of no view: {key}")
        seen.add(key)
        right = {PASSED, FALSE_ALARM} if c["kind"] == CLEAN else {CAUGHT, ELSEWHERE, MISSED}
        if r["score"] not in right | {UNREADABLE}:
            raise ValueError(f"{key}: {r['score']!r} is no score of a {c['kind']} change")
        rows.append({**r, "request": c["request"], "kind": c["kind"]})
    models = sorted({r["model"] for r in rows})
    return {
        "V0": met(changes),
        "requests": len({c["request"] for c in changes}),
        "reviews": len(rows),
        "models": {m: of_model(by, [r for r in rows if r["model"] == m]) for m in models},
    }


# ── For a reader ─────────────────────────────────────────────────────


def _cell(x: Mapping[str, Any]) -> str:
    if x["share"] is None:
        return "none"
    lost = f", {x['unreadable']} unreadable" if x["unreadable"] else ""
    return f"{x['share']:.0%} ({x['reviews']}/{x['of']}{lost})"


def _row(name: str, by_view: Mapping[str, Mapping[str, Any]]) -> str:
    return f"| {name} | " + " | ".join(_cell(by_view[v]) for v in VIEWS) + " |"


def _points(x: Mapping[str, Any]) -> str:
    if x["difference"] is None:
        return "none"
    each = ", ".join(f"{d * 100:+.0f}" for d in x["by_request"].values())
    return f"{x['difference'] * 100:+.0f} points over {x['changes']} mistakes (by request: {each})"


def render(out: Mapping[str, Any]) -> str:
    v0 = out["V0"]
    lines = [
        "## V0: what the checks do, before anyone reviews", "",
        "| Kind | Mistakes that count | Refused | Stopped until accepted | Silent | Left out |",
        "|---|---|---|---|---|---|",
    ]  # fmt: skip
    for kind, x in v0["mistakes"].items():
        by = ", ".join(f"{n} by {w}" for w, n in x["refused_by"].items())
        lines.append(f"| {kind} | {x['count']} | {x[REFUSED]}{f' ({by})' if by else ''} "
                     f"| {x[STOPPED]} | {x[SILENT]} | {x['left_out']} |")  # fmt: skip
    if unknown := sum(x["refused_unproven"] for x in v0["mistakes"].values()):
        lines.append(f"\nOf the refused, {unknown} could not be run, so it is not known whether "
                     "they would have done harm.")  # fmt: skip
    clean = v0["clean"]
    lines += [
        "", "A stop is no catch: "
        f"{clean['with_something_to_accept']} of the {clean['count']} "
        "clean changes have something to accept as well. A mistake is stopped where the list "
        "names more than the clean change's does.",
    ]  # fmt: skip
    if clean["refused"]:
        lines.append(f"\nClean changes that the checks refuse: {', '.join(clean['refused'])}.")
    for model, x in out["models"].items():
        lines += [
            "", f"## {model}", "",
            "Shares are averaged within a request first. In brackets, the reviews.", "",
            f"| | {' | '.join(VIEWS)} |", f"|---|{'---|' * len(VIEWS)}",
            _row("Mistakes caught", x["caught"]),
            *(_row(f"… {k}", x["caught_by_kind"][k]) for k in KINDS),
            *(_row(f"… {k}", x["V5"][k]) for k in (SHOWN, LATENT)),
            _row("Asked for changes, at the wrong place (a miss)", x["wrong_place"]),
            _row("**False alarms** on clean changes", x["V2"]["all"]),
            _row("… that rightly widen authority", x["V2"]["rightly_wider"]),
            "",
            "- **V1**, what gets past with the graph less what gets past with the code, both with "
            f"effects: {_points(x['V1']['all'])}. "
            + "; ".join(f"{k}: {_points(x['V1'][k])}" for k in KINDS) + ".",
            f"- **V3**, what seeing the effects adds to the graph: {_points(x['V3']['all'])}.",
        ]  # fmt: skip
        v4 = x["V4"]["contracts_catch"]
        lines += [
            f"- **V4**, code mistakes that the graph's contracts stop when run: {v4['caught']} of "
            f"{v4['count']}. V1 without those: {_points(x['V4']['V1_without_those'])}.",
            "- V1 where a decision names the mistake's place: "
            f"{_points(x['V1_where_a_decision_names_the_place']['yes'])}; where none does: "
            f"{_points(x['V1_where_a_decision_names_the_place']['no'])}.",
        ]  # fmt: skip
    lines += ["", "The graph views hold no body, so a mistake in code can be caught there only "
              "through its effects."]  # fmt: skip
    return "\n".join(lines) + "\n"
