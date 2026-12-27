"""What the registered run is believed to show, before and after, and what one of its size can
teach (measure-change-review 5.2; design C3, C4).

    uv run --group poc python -m poc.change.belief worth     # simulated; no model, about 15 minutes

**The unit is the request**, since mistakes come in clusters: none from one change, a hundred from
another. A share's belief is the hierarchy of `poc/architect/cost_model.py`, a rate for each request
partly pooled, over how many harmful mistakes the request had and how many of them nothing stopped.

**What is asked is the mean over requests like these**, and not over the ones that were drawn. Every
silent alteration up to the cap is judged, so of the drawn ones the share is all but known. It is a
mean of requests of this sort on these two systems, and of no others.

**The prior is `cost_model`'s weak one**, a mean anywhere (90% between 10% and 90%). The pilot is
not in it: its three requests helped to settle the prompts.

**Three claims, and no test.** `little`: under a quarter gets past everything, so three mistakes
in four are stopped. `much`: over a half does, so more get past than are stopped. `between` is the
rest. Each is given a probability before and after."""

from __future__ import annotations

import json
import sys
import time
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

from ..architect import cost_model as model
from ..polite import lower_priority
from .architect import ROOT

Counts = Sequence[tuple[int, int]]  # per request: harmful mistakes, and how many of them count
LITTLE, MUCH = 0.25, 0.5
PRIOR: Mapping[str, Any] = model.PRIORS["primary"]
OUT = ROOT / "poc" / "change" / "registered" / "worth.json"


def _over(mu: np.ndarray, tau: np.ndarray) -> np.ndarray:
    """The mean rate of requests like these, for each draw of the two that govern them."""
    x, w = np.polynomial.hermite_e.hermegauss(40)
    return (1 / (1 + np.exp(-(mu[:, None] + tau[:, None] * x)))) @ (w / w.sum())


def before(draws: int = 8000, seed: int = 0, prior: Mapping[str, Any] = PRIOR) -> np.ndarray:
    rng = np.random.default_rng([seed, 0])
    (kind, *of, m, s), (_, scale) = prior["mu"], prior["tau"]
    centre = rng.normal(m, s, draws) if kind == "normal" else m + s * rng.standard_t(of[0], draws)
    return _over(centre, np.abs(rng.normal(0, scale, draws)))


def after(
    counts: Counts, grid: model.Grid = model.FINE, seed: int = 0,
    prior: Mapping[str, Any] = PRIOR,
) -> np.ndarray:  # fmt: skip
    """The same once the counts are known. A request with no harmful mistake says nothing."""
    counts = [c for c in counts if c[0]]
    if not counts:
        return before(seed=seed, prior=prior)
    got = model.posterior(counts, dict(prior), grid=grid, seed=seed)
    return _over(got["mu"], got["tau"])  # type: ignore[arg-type]


def said(e: np.ndarray) -> dict[str, Any]:
    lo, hi = np.quantile(e, [0.05, 0.95])
    little, much = float((e < LITTLE).mean()), float((e > MUCH).mean())
    return {"median": round(float(np.median(e)), 3),
            "interval_90": [round(float(lo), 3), round(float(hi), 3)],
            "little": round(little, 3), "between": round(1 - little - much, 3),
            "much": round(much, 3)}  # fmt: skip


def worth(requests: int, mean: float, spread: float, reps: int = 100) -> dict[str, Any]:
    """Runs simulated for one truth: requests whose rates have that mean, and lie about it with that
    spread (on the logistic scale). How many harmful mistakes each has is drawn from the pilot's
    three (4, 16 and 13) and from 1 and 20, so that a request may say little or much."""
    rng = np.random.default_rng([requests, int(mean * 100), int(spread * 100)])
    z = np.random.default_rng(0).normal(size=20000)
    # The centre at which the rates have the mean that was asked for.
    lo, hi = -12.0, 12.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if (1 / (1 + np.exp(-(mid + spread * z)))).mean() < mean else (lo, mid)
    ends, widths, held = [], [], 0
    for r in range(reps):
        p = 1 / (1 + np.exp(-(lo + spread * rng.normal(size=requests))))
        n = rng.choice([1, 4, 13, 16, 20], size=requests)
        got = said(after(list(zip(map(int, n), map(int, rng.binomial(n, p)), strict=True)),
                         model.COARSE, r))  # fmt: skip
        ends.append(got)
        widths.append(got["interval_90"][1] - got["interval_90"][0])
        held += got["interval_90"][0] <= mean <= got["interval_90"][1]
    out = {"requests": requests, "mean": mean, "spread": spread,
           "interval's width": round(float(np.mean(widths)), 2),
           "interval holds the truth": round(held / reps, 2)}  # fmt: skip
    for claim in ("little", "much"):
        out[f"{claim}, at 0.8 or more"] = round(float(np.mean([e[claim] >= 0.8 for e in ends])), 2)
        out[f"{claim}, at 0.2 or less"] = round(float(np.mean([e[claim] <= 0.2 for e in ends])), 2)
    return out


def main(argv: list[str]) -> int:
    if argv != ["worth"]:
        print(__doc__)
        return 2
    lower_priority(background=False)
    todo = [(n, m, s) for n in (6, 9, 12) for s in (0.7, 1.5) for m in (0.1, 0.25, 0.4, 0.6, 0.8)]
    t0, made = time.monotonic(), []
    for i, one in enumerate(todo, 1):
        made.append(worth(*one))
        print(f"[{time.monotonic() - t0:5.0f}s] {i}/{len(todo)} {json.dumps(made[-1])}",
              file=sys.stderr, flush=True)  # fmt: skip
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"before": said(before()), "runs": made}, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
