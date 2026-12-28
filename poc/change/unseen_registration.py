"""The registered run on unseen cases: what is fixed, and the run (check-on-unseen-cases 4, 5).

    uv run --group poc python -m poc.change.unseen_registration rehearse  # the old cases again
    uv run --group poc python -m poc.change.unseen_registration draft     # not approved
    uv run --group poc python -m poc.change.unseen_registration alter     # no model
    uv run --group poc python -m poc.change.unseen_registration judge     # at most 720 readings
    uv run --group poc python -m poc.change.unseen_registration report    # no model

`alter` and `rehearse` take the names of changes, so that several may run side by side. The guards
are entry 05's: the registration is committed, unedited and approved, an open notebook entry names
it, and the tree is the one it was made on."""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from .. import authoring_registration as guards
from .. import experiment as e
from .. import observe as o
from ..architect import cost_model
from ..architect.architect import sha256
from ..llm import ClaudeCLIBackend
from ..polite import lower_priority
from . import belief, defects, judge, measured, mistakes, registered, second, trial, unseen
from . import registration as entry05
from .mistakes import _share
from .steady import steady

REGISTRATION = "poc/change/unseen-registration.json"
RUNS = "poc/change/unseen-runs"
EXCEPTED = (RUNS, REGISTRATION)
REACHED = unseen.HERE / "reached.json"
MOST = 720
FAULTY = "out-of-hours-notice-for-handovers"
PRIORS = {
    "wide": cost_model.PRIORS["primary"],
    "from entry 05": {"mu": ("normal", -1.3, 0.8), "tau": ("halfnormal", 1.0)},
}
OUTCOMES = {
    "T1": {
        "label": "of the mistakes that both judges call harmful on the new cases, those that "
        "nothing stopped before release: on the first cases no acceptance check was broken, no "
        "contract stopped a run, and no run stopped",
        "unit": "mistakes with one effect counted once, for each request, then the mean over "
        "requests that have any; every alteration counted is given beside it",
        "kind": "the primary outcome: an estimate and a belief, before and after",
    },
    "T2": {
        "label": "of those in T1, the ones that a contract stops in use, in at least one new case; "
        "apart from them, those where in every such case the wrong call had been made first",
        "unit": "a count over all requests, and as T1",
        "kind": "an estimate, with no belief: few are expected",
    },
    "T3": {
        "label": "of those in T1, the ones that did nothing different outside on the first cases",
        "unit": "as T2",
        "kind": "an estimate, with no belief",
    },
}
BESIDE = {
    "either": "T1 to T3 with harm as either judge sees it",
    "each judge alone": "T1 with harm as that judge sees it",
    "without 'out of hours notice'": "T1, since that change has a known fault",
    "without the tool's word": "T1, without the alterations that put the tool's own text in",
    "a first check speaks on a new case": "of T1, how many; it is not counted as a stop",
    "shown by which cases": "the alterations by whether each set of cases brings them out",
    "stops the run in some new case": "a count, in no share",
    "left out": "mistakes for which a judge objects to the clean change too or cannot be read, by "
    "whether they had been told of before release",
    "in every case where it shows": "of T2, how many",
    "entry 05": "the share that got past everything on its own cases, counted both ways",
    "judges": "how often the two agree, and how often each objects to one side of a control",
}
BY_CONSTRUCTION = (
    "a mistake that no new case brings out is not counted, so no share speaks of it",
    "T2 speaks only of contracts that stopped nothing on the first cases and stop the same mistake "
    "on a new one: what contracts stop in use in general is more, and is not asked here",
    "an alteration that only stopped the run on the first cases is not run again: it was told of",
    "every mistake that the first cases never showed is in T1 if it does harm here: a check speaks "
    "only of what is seen outside, and no contract stopped any of them there, which was tried",
)
LIMITS = (
    "the changes, alterations and checks are entry 05's, whose result is known: this is a second "
    "look at one sample. The prior from entry 05 therefore counts the same requests twice, and is "
    "given only to show what it adds",
    "each change has 12 to 16 new cases and had 20 to 24 first ones. Fewer cases bring out the "
    "mistakes that are easily seen, which the first ones more likely caught too: this lowers T1",
    "the alterations that only stopped the run on the first cases (137) are in no share, though "
    "they were told of before release: of all mistakes, fewer get past than T1 says",
    "the drawn alterations end where 40 were silent on the first cases, so those that only the new "
    "cases would show are fewer than in a draw made on both: this lowers T1",
    "the new cases are written by a model from the request, and are no sample of what users do. "
    "Some share an idea with a first case, such as a paper that comes in two versions",
    "for four of the eight changes the new cases were written twice, since in the first writing "
    "what the owner asked for hardly happened. The second time the writer was told by which words "
    "the stand-in goes, and for one change how the owner's list is kept",
    "the stand-in for the model goes by fixed words, and cases in which the model fails are set "
    "aside where a component written for a change asks a model",
    "the judges are models. Opus 5.6 wrote the changes, and Sonnet 5.6 the new cases",
    "in entry 05 both judges called 234 of 245 visible differences harmful, those left out for an "
    "objection to the clean change aside: harmful is close to visible",
    "where a first check speaks against the clean change on a new case, that case says nothing of "
    "an alteration by that check",
    "a contract that stops a mistake in one new case counts, though the mistake may show in others",
    "a request with no harmful mistake is in no mean, so fewer than eight may count",
    "two small systems",
)
RULE = (
    "no outcome passes or fails. T1 is given with each effect once and with every alteration, "
    "under both priors; where the medians end more than 0.1 apart, the answer is said to be the "
    "prior's. The requests' own shares are given beside the mean, and entry 05's share beside T1, "
    "without a claim that a difference between them is due to the cases alone"
)
PATHS = (
    "nothing outside differs", "only stops the run", "stops the run in some case",
    "breaks a check", "breaks no check", "a contract stops it", "the wrong call came first",
    "the wrong call did not come first", "told before release", "not told before release",
    "never shown on the first cases", "not told before release, and a contract stops it",
    "harmful to both", "harmful to one", "harmless to both",
    "a control passed", "a control objected to",
)  # fmt: skip


class Session(entry05.Session):
    RUNS = RUNS
    EXCEPTED = EXCEPTED

    def whole(self) -> None:
        for path in sorted((self.root / RUNS).rglob("*.jsonl")):
            entry05.check_lines(path, self.registration_commit)


def first_lines(name: str) -> list[dict]:
    """Entry 05's lines of a change, each held to its digest and to that registration."""
    path = o.REPO / entry05.RUNS / name / "alterations.jsonl"
    rows = measured._lines(path)
    entry05.check_lines(path, rows[0]["registration_commit"])
    return rows


def built(name: str) -> Path:
    """Where entry 05 left the components of a change."""
    commit = first_lines(name)[0]["registration_commit"]
    return o.REPO / "var" / "experiment" / commit[:12] / name


def changes(names: Sequence[str], new: bool = True) -> list[measured.Change]:
    """The eight changes, on their new cases or on their first."""
    todo = registered.taken(registered.checked(None))
    out = []
    for c in entry05.changes(names):
        held = c.held
        if new:
            held = unseen.of(c, todo[c.name][0], None, lambda _: None, only_read=True)
        out.append(measured.Change(c.name, c.request, held))
    return out


def fixed(root: Path = o.REPO) -> dict[str, Any]:
    return {
        "tree_sha256": e.tree_digest(root, EXCEPTED),
        "judge_prompt_sha256": sha256(judge.PROMPT.read_text()),
        "toolchain": e.toolchain(root),
    }


def design() -> dict[str, Any]:
    names = unseen.names()
    cases = {}
    for n in names:
        at = unseen.HERE / n
        last = at / unseen.AGAIN if (at / unseen.AGAIN).exists() else at
        cases[n] = {**{k: v for k, v in json.loads((last / "reach.json").read_text()).items()
                       if k in ("written", "set aside", "shows in", "does what was asked in",
                                "checks broken")},
                    "written again": last != at,
                    "alterations": len(second.of_the_first(first_lines(n)))}  # fmt: skip
    return json.loads(json.dumps({
        "approved": False,
        "changes": cases,
        "alterations": sum(c["alterations"] for c in cases.values()),
        "models": measured.JUDGES,
        "controls": judge.CONTROLS,
        "most_readings": MOST,
        "if more are needed": "none is made and the author is asked. The most there could be is "
        "864, and entry 05 had 175 pairs of 285 alterations",
        "primary": "T1",
        "outcomes": OUTCOMES,
        "claims": {"little": f"the mean over requests is under {belief.LITTLE}",
                   "much": f"the mean over requests is over {belief.MUCH}"},
        "priors": {
            "wide": {**PRIORS["wide"], "because": "entry 05's own: a mean anywhere"},
            "from entry 05": {**PRIORS["from entry 05"], "because": "entry 05 with each effect "
                              "once ended at 23% (14% to 36%); this is that belief, widened, since "
                              "the cases are others"},
        },
        "before": {k: belief.said(belief.before(prior=p)) for k, p in PRIORS.items()},
        "what a run of this size can tell": belief.told(len(names)),
        "of that simulation": "entry 05's: the wide prior alone, eight requests that all have a "
        "harmful mistake, and 1 to 20 of them each",
        "beside": BESIDE,
        "limits": LIMITS,
        "by_construction": BY_CONSTRUCTION,
        "rule": RULE,
        "counts_on": [{"path": p} for p in PATHS],
        "fixed": fixed(),
    }))  # fmt: skip


def ready(root: Path = o.REPO, **over: Any) -> Session:
    got = guards.ready(root, current=over.get("current", fixed), at=REGISTRATION,
                       pilot=over.get("pilot", lambda: json.loads(REACHED.read_text())),
                       wanted=over.get("wanted", design), kind=Session)  # fmt: skip
    assert isinstance(got, Session)
    got.whole()
    return got


# ── The rehearsal ────────────────────────────────────────────────────


def unlike(first: Mapping[str, Any], now: Mapping[str, Any]) -> list[str]:
    """In what a line made again on the first cases differs from the one that was kept, but for
    the number that an audit step made up at each start."""
    keys = ("why", "cases", "stops", "checks", "contracts", "acts")
    return [k for k in keys
            if second.numberless(first.get(k)) != second.numberless(now.get(k))]  # fmt: skip


def cut(row: Mapping[str, Any], cases: set[str]) -> dict[str, Any]:
    """A line as it would be had only these cases been run."""
    out = dict(row)
    for k in ("cases", "stops", "contracts", "wrong call first"):
        if k in row:
            out[k] = [c for c in row[k] if c in cases]
    out["checks"] = {n: left for n, on in row["checks"].items()
                     if (left := [c for c in on if c in cases])}  # fmt: skip
    if "acts" in row:
        out["acts"] = {c: x for c, x in row["acts"].items() if c in cases}
    if not out["cases"]:
        out["why"] = defects.LATENT
    elif set(out["cases"]) <= set(out["stops"]):
        out["why"] = defects.LOUD
    else:
        out["why"] = defects.HARM if out["checks"] else defects.UNASKED
    return out


def halves(rows: Sequence[Mapping[str, Any]], turn: int = 0) -> tuple[list[dict], list[dict]]:
    """The old cases dealt out in two: one half plays the first cases, the other the new ones."""
    every = sorted({c for r in rows for c in r["cases"]})
    a, b = set(every[turn::2]), set(every[1 - turn :: 2])
    pairs = [(cut(r, a), cut(r, b)) for r in rows]
    pairs = [(f, n) for f, n in pairs if f["why"] in second.RUN_AGAIN]
    return [f for f, _ in pairs], [n for _, n in pairs]


def paths(first: Sequence[Mapping], new: Sequence[Mapping]) -> Counter:
    """Which paths the lines of the two halves take."""
    out: Counter[str] = Counter()
    for f, r in second.paired(first, new):
        out["nothing outside differs"] += r["why"] == defects.LATENT
        out["only stops the run"] += r["why"] == defects.LOUD
        if r["why"] not in mistakes.SILENT:
            continue
        if not mistakes.counted(r):
            out["stops the run in some case"] += 1
            continue
        out["breaks a check" if r["checks"] else "breaks no check"] += 1
        out["told before release" if second.told(f) else "not told before release"] += 1
        out["never shown on the first cases"] += f["why"] == defects.LATENT
        if r["contracts"]:
            out["a contract stops it"] += 1
            late = set(r["contracts"]) <= set(r["wrong call first"])
            out[f"the wrong call {'came' if late else 'did not come'} first"] += 1
            out["not told before release, and a contract stops it"] += not second.told(f)
    return out


def rehearse(names: Sequence[str], log: trial.Log) -> int:
    """Every kept alteration on its first cases again: each line is to be as entry 05 has it.
    No new case is touched."""
    bad = 0
    for c in changes(names, new=False):
        first = first_lines(c.name)
        out = o.REPO / "var" / "change" / "rehearsal" / f"{c.name}.jsonl"
        rows = second.again(c, first, out, built(c.name), lambda s, n=c.name: log(f"{n}: {s}"))
        for f, n in second.paired(first, rows):
            if apart := unlike(f, n):
                bad += 1
                log(f"{c.name} {f['index']}: not as it was in {', '.join(apart)}")
        known, at = defects.ordered(c.held.made, c.name), built(c.name)
        silent = [known[f["index"]] for f in first if f["why"] == defects.LATENT]
        bodies = [second.altered(c.held, d, at / f"{d.node}-{d.id}") for d in silent]
        hit = sum(bool(defects.stopped_by_contract(c.held, b)) for b in bodies)
        trial._write(out.with_suffix(".never.json"), json.dumps(
            {"alterations": len(silent), "a contract stops": hit}) + "\n")  # fmt: skip
        log(f"{c.name}: of {len(silent)} that nothing showed, a contract stops {hit}")
    return bad


def reached(names: Sequence[str]) -> dict[str, Any]:
    out: Counter[str] = Counter()
    for n in names:
        rows = measured._lines(o.REPO / "var" / "change" / "rehearsal" / f"{n}.jsonl")
        if [r["index"] for r in rows] != [f["index"] for f in second.of_the_first(first_lines(n))]:
            raise ValueError(f"{n} is not rehearsed to its end")
        out += paths(*halves(rows)) + paths(*halves(rows, 1))
        # No half of a silent alteration only stops; entry 05's went through the same code.
        out["only stops the run"] += sum(r["why"] == defects.LOUD for r in first_lines(n))
    pairs: dict[tuple, list[str]] = {}
    for r in measured._lines(o.REPO / entry05.RUNS / "readings.jsonl"):
        if r["control"]:
            hit = r["fate"] == judge.CONTROL_OBJECTED
            out["a control objected to" if hit else "a control passed"] += 1
        else:
            pairs.setdefault((r["request"], r["key"]), []).append(r["fate"])
    names_ = {mistakes.HARMFUL: "harmful to both", mistakes.HARMLESS: "harmless to both",
              "disputed": "harmful to one"}  # fmt: skip
    for said in pairs.values():
        found = mistakes.together(said)
        out[names_.get(found, found)] += 1
    never = [json.loads((o.REPO / "var" / "change" / "rehearsal" / f"{n}.never.json").read_text())
             for n in names]  # fmt: skip
    return {"rows": dict(sorted((k, v) for k, v in out.items() if v)),
            "what the first cases never showed": {
                "alterations": sum(x["alterations"] for x in never),
                "a contract stops": sum(x["a contract stops"] for x in never)}}  # fmt: skip


# ── The report ───────────────────────────────────────────────────────


def over(found: Mapping[str, Mapping[str, Any]], harm: str, way: str) -> dict[str, Any]:
    """The requests averaged, each once, and all their mistakes together."""
    out: dict[str, Any] = {}
    for k in ("T1", "T2", "T3"):
        has = {n: f[harm][way] for n, f in found.items() if f[harm][way][k] is not None}
        whole, part = (sum(x["counts"][k][i] for x in has.values()) for i in (0, 1))
        out[k] = {"mean": _share(sum(x[k] for x in has.values()), len(has)), "requests": len(has),
                  "in all": [whole, part]}  # fmt: skip
    of = [f[harm][way] for f in found.values()]
    for k in ("of T2, the wrong call was made first", "of T2, stopped in every case where it shows",
              "of T1, a first check speaks on a new case"):  # fmt: skip
        out[k] = sum(x[k] for x in of)
    return out


def of_entry_05() -> dict[str, float]:
    """Its share that got past everything, each request once, counted in the same two ways."""
    once = json.loads((unseen.HERE.parent / "posthoc.json").read_text())["each effect once"]
    kept = json.loads((o.REPO / entry05.RUNS / "report.json").read_text())
    shares = [b / a for a, b in once["counts"] if a]
    return {"each effect once": sum(shares) / len(shares),
            "every alteration": kept["over requests"]["both"]["S1"]["mean"]}  # fmt: skip


def believed(found: Mapping[str, Mapping[str, Any]], harm: str, way: str) -> dict[str, Any]:
    counts = [tuple(f[harm][way]["counts"]["T1"]) for f in found.values()]
    out = {k: {"before": belief.said(belief.before(prior=p)),
               "after": belief.said(belief.after(counts, prior=p))}
           for k, p in PRIORS.items()}  # fmt: skip
    gap = abs(out["wide"]["after"]["median"] - out["from entry 05"]["after"]["median"])
    return {**out, "counts": counts, "gap": round(gap, 3), "the priors agree": gap <= 0.1}


def results(at: Path, names: Sequence[str]) -> dict[str, Any]:
    readings = measured._lines(at / "readings.jsonl")
    lines = {n: (first_lines(n), measured._lines(at / n / "alterations.jsonl")) for n in names}

    def said(name: str, judges: Sequence[str] = measured.JUDGES) -> dict[int, list[str]]:
        out: dict[int, list[str]] = {}
        for r in readings:
            if r["request"] == name and not r["control"] and r["model"] in judges:
                for i in r["stands_for"]:
                    out.setdefault(i, []).append(r["fate"])
        if short := [i for i, x in out.items() if len(x) != len(judges)]:
            raise ValueError(f"{name}: not every judge has answered for alterations {short}")
        return out

    def without_word(name: str) -> dict[str, Any]:
        first, new = lines[name]
        keep = {f["index"] for f in second.of_the_first(first) if "xyzzy" not in f["says"]}
        return second.shares([f for f in first if f["index"] in keep],
                             [n for n in new if n["index"] in keep], said(name))  # fmt: skip

    found = {n: second.shares(*lines[n], said(n)) for n in names}
    shown = Counter(
        (f["why"] != defects.LATENT, n["why"] != defects.LATENT)
        for x in lines.values() for f, n in second.paired(*x)
    )  # fmt: skip
    ways = ("each effect once", "every alteration")
    few = {n: f for n, f in found.items() if n != FAULTY}
    plain = {n: without_word(n) for n in names}
    alone = {m: {n: second.shares(*lines[n], said(n, [m])) for n in names}
             for m in measured.JUDGES}  # fmt: skip
    return {
        "by request": found,
        "over requests": {h: {w: over(found, h, w) for w in ways} for h in ("both", "either")},
        "beliefs": {f"T1, harmful to {h}, {w}": believed(found, h, w)
                    for h in ("both", "either") for w in ways},
        "beside": {
            f"without {FAULTY}": over(few, "both", ways[0]),
            "without the tool's word": over(plain, "both", ways[0]),
            "each judge alone": {m: over(f, "both", ways[0]) for m, f in alone.items()},
            "shown by which cases": {"both": shown[True, True],
                                     "the first alone": shown[True, False],
                                     "the new alone": shown[False, True],
                                     "neither": shown[False, False]},
        },
        "entry 05": of_entry_05(),
        "judges": measured.agreement(readings),
    }  # fmt: skip


def as_text(got: Mapping[str, Any]) -> str:
    def pct(x: float | None) -> str:
        return "none" if x is None else f"{100 * x:.0f}%"

    out = ["# Harm on unseen cases: the registered run\n",
           "Each effect once, harmful to both judges:\n",
           "| Request | Run again | Harmful | T1: nothing stopped it before release | "
           "T2: a contract stops it in use | T3: never shown before |",
           "|---|---|---|---|---|---|"]  # fmt: skip
    for n, f in got["by request"].items():
        x = f["both"]["each effect once"]
        cells = [f"{x['counts'][k][1]} of {x['counts'][k][0]}" for k in ("T1", "T2", "T3")]
        out.append(f"| {n} | {f['run again']} | {x['harmful']} | {' | '.join(cells)} |")

    def three(x: Mapping[str, Any]) -> str:
        return "; ".join(f"{k} {pct(x[k]['mean'])} over {x[k]['requests']} requests "
                         f"({x[k]['in all'][1]} of {x[k]['in all'][0]} in all)"
                         for k in ("T1", "T2", "T3"))  # fmt: skip

    for h, ways in got["over requests"].items():
        for w, x in ways.items():
            out.append(
                f"\nHarmful to {h}, {w}: {three(x)}. "
                + " ".join(f"{k[0].upper()}{k[1:]}: {x[k]}." for k in x if k[:2] == "of")
            )
    was = got["entry 05"]
    out.append(
        "\nEntry 05, on its own cases, had this get past everything: "
        + ", ".join(f"{pct(v)} with {k}" for k, v in was.items())
        + ". The cases are not all that differs."
    )
    out += ["\n| T1 | Prior | Before | After | Under a quarter | Over a half |",
            "|---|---|---|---|---|---|"]  # fmt: skip
    for k, x in got["beliefs"].items():
        for p in PRIORS:
            a, b = x[p]["before"], x[p]["after"]
            of = [f"{pct(y['median'])} ({pct(y['interval_90'][0])} to {pct(y['interval_90'][1])})"
                  for y in (a, b)]  # fmt: skip
            out.append(f"| {k[4:]} | {p} | {of[0]} | {of[1]} | {b['little']:.2f} | "
                       f"{b['much']:.2f} |")  # fmt: skip
        if not x["the priors agree"]:
            out.append(f"| {k[4:]} | the medians are {x['gap']} apart: the answer is the prior's "
                       "| | | | |")  # fmt: skip
    out.append("\nBeside them, harmful to both and each effect once:\n")
    for k, x in got["beside"].items():
        if k == "each judge alone":
            out += [f"- {m} alone: {three(y)}." for m, y in x.items()]
        elif k == "shown by which cases":
            out.append("- Alterations shown by " + ", by ".join(f"{a}: {n}" for a, n in x.items())
                       + ".")  # fmt: skip
        else:
            out.append(f"- {k[0].upper()}{k[1:]}: {three(x)}.")
    for k in ("stops the run in some new case", "left out"):
        said = {n: f[k] for n, f in got["by request"].items() if f[k]}
        out.append(f"- {k[0].upper()}{k[1:]}: {json.dumps(said) if said else 'none'}.")
    j = got["judges"]
    out.append(f"\nThe judges agree on {j['agree']} of {j['pairs']} pairs. " + " ".join(
        f"{m} objected to one version of {j[m]['objected to one']} of {j[m]['controls']} controls."
        for m in measured.JUDGES))  # fmt: skip
    out += ["\nWherever a figure above is given, so is this:\n", *(f"- {x}" for x in LIMITS)]
    return "\n".join(out) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    steady("poc.change.unseen_registration")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "step", choices=("rehearse", "reached", "draft", "alter", "judge", "report")
    )
    parser.add_argument("names", nargs="*", help="of changes; all of them if none is given")
    args = parser.parse_args(argv)
    lower_priority(background=False)
    t0 = time.monotonic()

    def log(text: str) -> None:
        print(f"[{time.monotonic() - t0:6.0f}s] {text}", file=sys.stderr, flush=True)

    every = unseen.names()
    names = args.names or every
    if unknown := set(names) - set(every):
        parser.error(f"no such change: {', '.join(sorted(unknown))}")
    if args.step == "rehearse":
        return int(rehearse(names, log) > 0)
    if args.step == "reached":
        trial._write(REACHED, json.dumps(reached(every), indent=1) + "\n")
        return 0
    if args.step == "draft":
        (o.REPO / REGISTRATION).write_text(json.dumps(design(), indent=1) + "\n")
        return 0
    try:
        session = ready()
    except e.Refused as why:
        print(f"refused: {why}", file=sys.stderr)
        return e.EXIT_REFUSED
    at = o.REPO / RUNS
    if args.step == "alter":
        for c in changes(names):
            second.again(c, first_lines(c.name), at / c.name / "alterations.jsonl", built(c.name),
                         lambda s, n=c.name: log(f"{n}: {s}"), session.stamp)  # fmt: skip
        return 0
    if args.step == "judge":
        todo = []
        for c in changes(every):
            rows = measured._lines(at / c.name / "alterations.jsonl")
            second.paired(first_lines(c.name), rows)  # all of them are run
            todo += measured.pairs(c, at, 0, rows)
        log(f"{len(todo)} pairs, {sum(p.control for p, _ in todo)} of them controls, "
            f"{len(todo) * len(measured.JUDGES)} readings")  # fmt: skip
        windows: dict = {}
        return bool(measured.ask(
            todo, at / "readings.jsonl", session.registered["most_readings"],
            lambda m: ClaudeCLIBackend(model=m, windows=windows, timeout=600),
            log=log, stamp=session.stamp))  # fmt: skip
    got = {"registration_commit": session.registration_commit, **results(at, every)}
    trial._write(at / "report.json", json.dumps(got, indent=1) + "\n")
    trial._write(at / "report.md", as_text(got))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
