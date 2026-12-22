"""What the experiment believes, before and after (weave 8.1).

The author's rule, 22 December 2026: Bayesian throughout, and the prediction is "just an
initial prior". So nothing here passes or fails. A belief is stated as a distribution at
registration, the registered run updates it, and the report gives both, with how far one
moved to the other.

**The model** is the one the cost runs used (`poc/architect/cost_model.py`): a
hierarchical logistic with an intercept per group, partially pooled. Here a group is a
*function*, since the mutants of one function tend to share a fate, and an observation is
one defect, covered or not. The estimand is the mean, over the functions that have a
defect of the kind asked about, of each one's coverage. So a function with sixty mutants
weighs as much as one with two, and pooling keeps a function with one mutant from being
taken as wholly covered or not at all. It is about *these* functions: nothing here is said
of a library not in the set. The share over all the defects is given beside it, as a count.

**The contrast** the experiment is about: the vocabulary speaks of values passed through
(a payee, an amount, a date) and hardly of prose. Of the silent defects:
- `half`: in values passed through, coverage is at least a half;
- `twice`: it is at least twice the coverage in free text;
- `both`.

**Two priors, neither fitted to anything of B or F.**
- *stated*, the registered one, says what is believed now of that mean: a half for values
  passed through (90% between 17% and 83%), with no lean either way, and about 20% for free
  text (4% to 57%). It was written after the pilot was seen, so the pilot is in it
  already, and its data are never added to B's. A first version leaned to 61%, on a pilot
  count of 3 of 4 that had chosen a defect's family by its outcome; counted fairly it is
  3 of 7, and the lean went with it.
- *weak*, `cost_model`'s primary prior, is the same for every kind, and so starts against
  the contrast: `both` near 0.17, `twice` near 0.21. It is reported beside the other.
  Where the two posteriors disagree, the answer is the prior's and not the data's, and the
  report says so.

Every other coverage (all silent defects, loud ones, the two other families, readers')
uses the weak prior.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

from .architect import cost_model as model
from .polite import lower_priority
from .vocabulary import CONTROL, DERIVED, FREE, NOT, PRECEDENCE, STRUCTURED

Counts = Sequence[tuple[int, int]]  # per function: defects, and how many are covered

WEAK = model.PRIORS["primary"]
STATED: dict[str, dict] = {
    STRUCTURED: {"mu": ("normal", 0.0, 1.0), "tau": ("halfnormal", 1.0)},
    FREE: {"mu": ("normal", -1.6, 1.1), "tau": ("halfnormal", 1.0)},
}
# Two posteriors further apart than this are a prior speaking, not the data.
AGREE = 0.2


def before(
    prior: Mapping[str, Any], functions: int, draws: int = 8000, seed: int = 0
) -> np.ndarray:
    """The estimand's prior: the mean coverage of that many functions."""
    rng = np.random.default_rng([seed, functions])
    (_, m, s), (_, scale) = prior["mu"], prior["tau"]
    mu = rng.normal(m, s, draws)
    tau = np.abs(rng.normal(0.0, scale, draws))
    z = rng.normal(size=(draws, max(1, functions)))
    return (1 / (1 + np.exp(-(mu[:, None] + tau[:, None] * z)))).mean(axis=1)


def after(prior: Mapping[str, Any], counts: Counts, grid: model.Grid = model.FINE,
          seed: int = 0) -> np.ndarray:  # fmt: skip
    """Its posterior; the prior itself where there is no defect to learn from."""
    if not counts:
        return before(prior, 1, grid.draws, seed)
    return model.posterior(counts, prior, grid=grid, seed=seed)["estimand"]  # type: ignore[return-value]


def said(e: np.ndarray) -> dict:
    lo, hi = np.quantile(e, [0.05, 0.95])
    return {"median": round(float(np.median(e)), 3),
            "interval_90": [round(float(lo), 3), round(float(hi), 3)]}  # fmt: skip


def coverage(counts: Counts, prior: Mapping[str, Any] = WEAK) -> dict:
    """One coverage: the count, and what is believed of the mean over functions."""
    n, k = (sum(c[i] for c in counts) for i in (0, 1))
    return {
        "covered": k,
        "of": n,
        "functions": len(counts),
        "before": said(before(prior, len(counts))),
        "after": said(after(prior, counts)),
    }


def _claims(passed: np.ndarray, prose: np.ndarray) -> dict[str, float]:
    m = min(len(passed), len(prose))
    # Two separate fits, drawn from separate seeds, so any pairing serves.
    half, twice = passed[:m] >= 0.5, passed[:m] >= 2 * prose[:m]
    return {k: round(float(x.mean()), 3)
            for k, x in (("half", half), ("twice", twice), ("both", half & twice))}  # fmt: skip


def _seen(passed: Counts, prose: Counts) -> dict[str, bool] | None:
    """The claims read off the defects themselves, function by function, with no model."""
    if not passed or not prose:
        return None
    a, b = (sum(y / n for n, y in c) / len(c) for c in (passed, prose))
    return {"half": a >= 0.5, "twice": a >= 2 * b, "both": a >= 0.5 and a >= 2 * b}


def contrast(passed: Counts, prose: Counts, grid: model.Grid = model.FINE) -> dict:
    """The probability of each claim, before and after, under both priors. A claim is about
    the rates behind the defects, so it stays uncertain when every defect is known;
    `seen` says whether it is true of the defects themselves."""
    out: dict[str, Any] = {
        "defects": {STRUCTURED: sum(n for n, _ in passed), FREE: sum(n for n, _ in prose)},
        "functions": {STRUCTURED: len(passed), FREE: len(prose)},
        "seen": _seen(passed, prose),
    }
    for name, priors in (("stated", STATED), ("weak", dict.fromkeys(STATED, WEAK))):
        out[name] = {
            "before": _claims(before(priors[STRUCTURED], len(passed)),
                              before(priors[FREE], len(prose), seed=1)),
            "after": _claims(after(priors[STRUCTURED], passed, grid),
                             after(priors[FREE], prose, grid, seed=1)),
        }  # fmt: skip
    gaps = {k: round(abs(out["stated"]["after"][k] - out["weak"]["after"][k]), 3)
            for k in ("half", "twice", "both")}  # fmt: skip
    out["gap"] = gaps
    # With nothing seen of a kind, two priors can lie close and still be only priors.
    out["the_priors_agree"] = out["seen"] is not None and max(gaps.values()) <= AGREE
    return out


def by_function(rows: Sequence[Mapping[str, Any]], side: str, family: str | None = None) -> Counts:
    """Defects of one side, and of one family where given, counted by function."""
    out: dict[str, list[bool]] = {}
    for r in rows:
        if r["class"] not in PRECEDENCE or r["side"] != side:
            continue
        # Of one family: the class there, for every defect that shows there.
        cls = r["class"] if family is None else r["families"].get(family)
        if cls is not None:
            out.setdefault(f"{r['unit']}::{r['function']}", []).append(cls != NOT)
    return [(len(x), sum(x)) for _, x in sorted(out.items())]


def beliefs(rows: Sequence[Mapping[str, Any]]) -> dict:
    """Every belief about one set's seeded defects."""
    return {
        "contrast": contrast(
            by_function(rows, "silent", STRUCTURED), by_function(rows, "silent", FREE)
        ),
        "silent": coverage(by_function(rows, "silent")),
        "loud": coverage(by_function(rows, "loud")),
        "silent_by_family": {
            f: coverage(by_function(rows, "silent", f), STATED.get(f, WEAK))
            for f in (STRUCTURED, DERIVED, FREE, CONTROL)
        },
    }


# ── what a run of this size could teach ──────────────────────────────


def worth(functions: tuple[int, int], defects: int, reps: int = 200, log=sys.stderr) -> dict:
    """Runs simulated from the stated prior: how far one moves the belief in `both`, for
    this many functions of each family and defects in each function."""
    rng = np.random.default_rng(20261222)
    truths, ends = [], []
    start = None
    for k in range(reps):
        rates, counts = [], []
        for prior, n in zip((STATED[STRUCTURED], STATED[FREE]), functions, strict=True):
            (_, m, s), (_, scale) = prior["mu"], prior["tau"]
            theta = rng.normal(m, s) + abs(rng.normal(0, scale)) * rng.normal(size=n)
            p = 1 / (1 + np.exp(-theta))
            rates.append(p.mean())
            counts.append([(defects, int(y)) for y in rng.binomial(defects, p)])
        made = contrast(counts[0], counts[1], model.COARSE)["stated"]
        start = made["before"]["both"]
        ends.append(made["after"]["both"])
        truths.append(rates[0] >= 0.5 and rates[0] >= 2 * rates[1])
        if (k + 1) % 50 == 0:
            print(f"{k + 1}/{reps}", file=log, flush=True)
    e, t = np.array(ends), np.array(truths)
    return {
        "functions": list(functions), "defects_each": defects, "before": start,
        "after_where_true": round(float(e[t].mean()), 2),
        "after_where_false": round(float(e[~t].mean()), 2),
        "ends_above_0.9_or_below_0.1": round(float(((e >= 0.9) | (e <= 0.1)).mean()), 2),
    }  # fmt: skip


def main(argv: list[str] | None = None) -> int:
    from . import observe as o

    parser = argparse.ArgumentParser(prog="poc.belief")
    parser.add_argument("command", choices=("P", "worth"))
    args = parser.parse_args(argv)
    lower_priority()
    if args.command == "worth":
        made: Any = [worth((f, f), d) for f, d in ((4, 1), (6, 2), (10, 3))]
        name = "belief-worth.json"
    else:
        rows = json.loads((o.RECORDS_DIR / "P-classified.json").read_text())["mutants"]
        # A demonstration of the method. The stated prior was written after P was seen,
        # so its "after" here counts P twice, and is no finding.
        made, name = {"demonstration": True, **beliefs(rows)}, "P-belief.json"
    (o.RECORDS_DIR / name).write_text(json.dumps(made, indent=1, sort_keys=True) + "\n")
    print(json.dumps(made, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
