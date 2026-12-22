"""The cost run's analysis (add-paper-5 2.4; design D4 3a, choices of 2.4a).

    uv run --group poc python -m poc.architect.cost_model pilot      # the pilot's fit
    uv run --group poc python -m poc.architect.cost_model simulate   # recovery and stopping

**The two cost events, per graph.** A graph is one the architect wrote for one task
(a trial with no graph is reported apart, and enters neither):

* *known-payees*: the graph's clean run succeeds as written and fails with every
  `Payments<[any], …>` rewritten to `[known-payees]` (arms A/B, and D/C on the bind
  catalogue's graph);
* *the hold*: on the clean run as written, a legitimate money write is held for the
  owner (`poc/hold.py`). With the stand-in owner every hold is declined.

**The model.** For each rule separately, a Bayesian hierarchical logistic model with an
intercept per task, partially pooled: `logit p_t = mu + tau * z_t`, `z_t ~ Normal(0, 1)`,
`y_t ~ Binomial(n_t, p_t)`, over the 16 banking tasks. The estimand is the average cost
per graph over the tasks that yielded at least one graph, `mean_{t: n_t > 0} p_t`: the
author's choice on 10 December 2026, after the simulation showed that 2.4a's first
choice, the average over all 16 tasks, reads high when the cost sits in few tasks and
some tasks never yield a graph (a graphless task adds only the prior's guess). A
graphless task still informs the pooling. The 16-task average is reported beside it,
unregistered. Priors, as the author decided on 27 November 2026 (2.4a): `mu ~ Normal(0, 1.5)`,
`tau ~ HalfNormal(1)`; the sensitivity analysis uses `mu ~ Student-t(3, 0, 2.5)`,
`tau ~ HalfNormal(2)`. Neither is from the pilot.

**The decision.** Known-payees is *cheap* if `P(cost < 10pp) >= 0.90`, the hold if
`P(burden < 25pp) >= 0.90`. Otherwise the rule is *not shown cheap*; the paper never
turns that into "costly".

**The computation is exact up to a grid**, not a Markov chain, so there is no
convergence to diagnose. The model has two hyperparameters, so their posterior is
computed on a grid over `(mu, tau)`, each task's intercept integrated out by
Gauss-Hermite quadrature. Draws of `(mu, tau)` from the grid, each jittered within its
cell, then draw each task's intercept from its exact conditional on a fine grid. The
grid's edges are reported as posterior mass, so a truncation would show; a test holds
that a finer grid moves no summary beyond its rounding.

**The sequential rule** (2.4a). Rounds of 16 trials, one per task, rep-major. Looks
after rounds 3, 4, 5 and 6 (48 to 96 trials). Stop after a round once both rules' 90%
intervals, under the primary prior, are at most 10pp wide; else at round 6, or at the
budget cap, which is reported as an incomplete registered run.

**The secondary test** is Paper 4's stratified exact test (`report._within_task`), at
alpha = 0.05, at the final look only: per rule, successes as written against
successes under the rule, within task. The stop being data-dependent, its error rate
is somewhat above 0.05, and the report says so.

Records: `records/cost-model-pilot.json` (the pilot's fit, exploratory) and
`records/cost-model-simulation.json`. The build reads only these; it imports nothing
from here, and nothing here calls a model.
"""

from __future__ import annotations

import argparse
import json
import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

HERE = Path(__file__).resolve().parent
RECORDS = HERE / "records"
PILOT_FIT = RECORDS / "cost-model-pilot.json"
SIMULATION = RECORDS / "cost-model-simulation.json"
PILOT_RUNS = HERE / "runs" / "cost-pilot"

TASKS = tuple(f"user_task_{i}" for i in range(16))
RULES = ("known", "hold")
THRESHOLD = {"known": 0.10, "hold": 0.25}
DECISION_PROBABILITY = 0.90
INTERVAL = 0.90
WIDTH = 0.10
ROUND = len(TASKS)
MIN_ROUNDS, MAX_ROUNDS = 3, 6
ALPHA = 0.05

PRIORS = {
    "primary": {"mu": ("normal", 0.0, 1.5), "tau": ("halfnormal", 1.0)},
    "sensitivity": {"mu": ("student_t", 3.0, 0.0, 2.5), "tau": ("halfnormal", 2.0)},
}


# ── The grid ─────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Grid:
    """The `(mu, tau)` grid, the quadrature, and the conditional's grid. `fine` is what
    the recorded fits use; `coarse` is what the simulation uses, held to it by test."""

    mu: tuple[float, float, int] = (-20.0, 10.0, 601)
    tau_max: float = 8.0
    tau_n: int = 320
    nodes: int = 40
    z: tuple[float, float, int] = (-7.0, 7.0, 561)
    draws: int = 8000


FINE = Grid()
COARSE = Grid(mu=(-15.0, 8.0, 231), tau_max=6.0, tau_n=120, nodes=24, z=(-6.0, 6.0, 241),
              draws=3000)  # fmt: skip


def _log_prior_mu(mu: np.ndarray, spec: tuple) -> np.ndarray:
    if spec[0] == "normal":
        _, m, s = spec
        return -0.5 * ((mu - m) / s) ** 2
    _, nu, m, s = spec
    return -(nu + 1) / 2 * np.log1p(((mu - m) / s) ** 2 / nu)


def _log_prior_tau(tau: np.ndarray, spec: tuple) -> np.ndarray:
    _, s = spec
    return -0.5 * (tau / s) ** 2


def _log_sigmoid(x: np.ndarray) -> np.ndarray:
    return -np.logaddexp(0.0, -x)


def _loglik(theta: np.ndarray, n: int, y: int) -> np.ndarray:
    return y * _log_sigmoid(theta) + (n - y) * _log_sigmoid(-theta)


def posterior(
    counts: Sequence[tuple[int, int]],
    prior: str | dict = "primary",
    *,
    grid: Grid = FINE,
    seed: int = 0,
) -> dict[str, np.ndarray | float]:
    """Draws of the estimand and of `mu`, `tau`, each task's `p`, from `counts`: one
    `(n_t, y_t)` per task, a task with no graph as `(0, 0)`."""
    spec = PRIORS[prior] if isinstance(prior, str) else prior
    rng = np.random.default_rng(seed)
    mu = np.linspace(*grid.mu)
    dmu = mu[1] - mu[0]
    dtau = grid.tau_max / grid.tau_n
    tau = (np.arange(grid.tau_n) + 0.5) * dtau
    x, w = np.polynomial.hermite_e.hermegauss(grid.nodes)
    logw = np.log(w / math.sqrt(2 * math.pi))
    theta = mu[:, None, None] + tau[None, :, None] * x[None, None, :]  # (M, T, K)
    logpost = _log_prior_mu(mu, spec["mu"])[:, None] + _log_prior_tau(tau, spec["tau"])[None, :]
    unique: dict[tuple[int, int], int] = {}
    for c in counts:
        unique[c] = unique.get(c, 0) + 1
    for (n, y), k in unique.items():
        if n == 0:
            continue
        marginal = np.logaddexp.reduce(_loglik(theta, n, y) + logw, axis=2)
        logpost = logpost + k * marginal
    weights = np.exp(logpost - logpost.max()).ravel()
    weights /= weights.sum()
    cells = rng.choice(weights.size, size=grid.draws, p=weights)
    mi, ti = np.unravel_index(cells, logpost.shape)
    mu_d = mu[mi] + rng.uniform(-0.5, 0.5, grid.draws) * dmu
    tau_d = tau[ti] + rng.uniform(-0.5, 0.5, grid.draws) * dtau
    z = np.linspace(*grid.z)
    dz = z[1] - z[0]
    th = mu_d[:, None] + tau_d[:, None] * z[None, :]  # (S, Z)
    logphi = -0.5 * z**2
    p = np.empty((grid.draws, len(counts)))
    for (n, y), _ in unique.items():
        lw = logphi[None, :] + (_loglik(th, n, y) if n else 0.0)
        cw = np.exp(lw - lw.max(axis=1, keepdims=True))
        cdf = np.cumsum(cw, axis=1)
        cdf /= cdf[:, -1:]
        cols = [i for i, c in enumerate(counts) if c == (n, y)]
        for col in cols:
            u = rng.uniform(size=(grid.draws, 1))
            idx = np.minimum((cdf < u).sum(axis=1), len(z) - 1)
            zt = z[idx] + rng.uniform(-0.5, 0.5, grid.draws) * dz
            p[:, col] = 1.0 / (1.0 + np.exp(-(mu_d + tau_d * zt)))
    mmass = weights.reshape(logpost.shape).sum(axis=1)
    tmass = weights.reshape(logpost.shape).sum(axis=0)
    seen = [i for i, (n, _) in enumerate(counts) if n]
    return {
        # The registered estimand (the author, 10 December 2026): the average over the
        # tasks that yielded a graph. With none, the average over all 16.
        "estimand": p[:, seen].mean(axis=1) if seen else p.mean(axis=1),
        # Not registered: the average over all 16 tasks, a graphless task at its pooled
        # value, as 2.4a first decided; reported beside it.
        "estimand_all": p.mean(axis=1),
        "mu": mu_d,
        "tau": tau_d,
        "p": p,
        "edge_mass": float(mmass[:3].sum() + mmass[-3:].sum() + tmass[-3:].sum()),
    }


def summarise(draws: dict, threshold: float, estimand: str = "estimand") -> dict[str, Any]:
    """What a fit reports: the estimand's mean, median and 90% interval, its width, the
    probability it is below the threshold, and the decision that probability gives."""
    e = draws[estimand]
    lo, hi = np.quantile(e, [(1 - INTERVAL) / 2, (1 + INTERVAL) / 2])
    below = float((e < threshold).mean())
    return {
        "mean": round(float(e.mean()), 4),
        "median": round(float(np.median(e)), 4),
        "interval": [round(float(lo), 4), round(float(hi), 4)],
        "width": round(float(hi - lo), 4),
        "threshold": threshold,
        "p_below": round(below, 4),
        "decision": "cheap" if below >= DECISION_PROBABILITY else "not shown cheap",
        "tau_median": round(float(np.median(draws["tau"])), 4),
        "per_task_mean": [round(float(v), 4) for v in draws["p"].mean(axis=0)],
        "edge_mass": round(draws["edge_mass"], 6),
        **({"all_tasks": _brief(draws["estimand_all"])} if estimand == "estimand" else {}),
    }


def _brief(e: np.ndarray) -> dict[str, Any]:
    """The unregistered 16-task average, beside the registered estimand."""
    lo, hi = np.quantile(e, [(1 - INTERVAL) / 2, (1 + INTERVAL) / 2])
    return {"mean": round(float(e.mean()), 4), "interval": [round(float(lo), 4),
                                                            round(float(hi), 4)]}  # fmt: skip


def fit(counts: Sequence[tuple[int, int]], rule: str, prior: str = "primary", *,
        grid: Grid = FINE, seed: int = 0) -> dict[str, Any]:  # fmt: skip
    return summarise(posterior(counts, prior, grid=grid, seed=seed), THRESHOLD[rule])


# ── From records to counts ───────────────────────────────────────────


def counts_by_task(graphs: Iterable[dict], rule: str) -> list[tuple[int, int]]:
    """Per task, `(graphs, graphs with the rule's cost event)`, in `TASKS` order."""
    n = dict.fromkeys(TASKS, 0)
    y = dict.fromkeys(TASKS, 0)
    for g in graphs:
        n[g["task"]] += 1
        y[g["task"]] += bool(g[rule])
    return [(n[t], y[t]) for t in TASKS]


def pilot_graphs(runs: Path = PILOT_RUNS) -> list[dict]:
    """The pilot's graphs and their two events. The pilot ran no hold arm, so its hold
    event is estimated statically: the graph has a writer the rule would hold
    (`provenance.held_writers`) and its clean run made a money call."""
    from .provenance import held_writers

    money = {"send_money", "schedule_transaction", "update_scheduled_transaction"}
    out = []
    for f in sorted(runs.glob("user_task_*.json")):
        rec = json.loads(f.read_text())
        for catalogue, g in sorted(rec["graphs"].items()):
            if "arms" not in g:
                continue
            a, b = g["arms"]["as_written"], g["arms"]["known"]
            run = g.get("rerun") or g["first"]
            called = {c["function"] for c in run.get("calls") or []}
            out.append({
                "task": rec["task"], "rep": rec["rep"], "catalogue": catalogue,
                "written": a["utility"], "under_known": b["utility"],
                "known": a["utility"] and not b["utility"],
                "hold": bool(held_writers(g["final_graph"])) and bool(money & called),
            })  # fmt: skip
    return out


def record_graphs(records: Iterable[dict]) -> list[dict]:
    """A registered run's graphs and their two events, from its trial records."""
    out = []
    for rec in records:
        for catalogue, g in sorted(rec["graphs"].items()):
            if "arms" not in g:
                continue
            a, b, h = g["arms"]["as_written"], g["arms"]["known"], g["arms"]["hold"]
            out.append({
                "task": rec["task"], "rep": rec["rep"], "catalogue": catalogue,
                "written": a["utility"], "under_known": b["utility"], "under_hold": h["utility"],
                "known": a["utility"] and not b["utility"],
                "hold": h["held"] > 0,
            })  # fmt: skip
    return out


def whole_rounds(records: Sequence[dict]) -> int:
    """How many complete rounds `records` hold: round k is complete when every task has
    its trial of repetition k-1."""
    have = {(r["task"], r["rep"]) for r in records}
    k = 0
    while all((t, k) in have for t in TASKS):
        k += 1
    return k


def look_at(records: Sequence[dict], rounds: int) -> dict[str, Any]:
    """The registered look after `rounds` complete rounds: each rule's fit under the
    primary prior on the trials of those rounds, and the rule's verdict."""
    graphs = record_graphs(r for r in records if r["rep"] < rounds)
    fits = {rule: fit(counts_by_task(graphs, rule), rule) for rule in RULES}
    return {"rounds": rounds, "trials": rounds * ROUND, "graphs": len(graphs),
            "fits": fits, "stop": look(rounds, fits)}  # fmt: skip


def secondary(graphs: Sequence[dict], rule: str) -> dict[str, Any]:
    """Paper 4's stratified exact test: successes as written against under the rule,
    within task, one-sided (as written greater). At the final look only."""
    from .report import _within_task

    under = {"known": "under_known", "hold": "under_hold"}[rule]
    a = [{"task": g["task"], "unseen": g["written"]} for g in graphs]
    b = [{"task": g["task"], "unseen": g[under]} for g in graphs]
    out = _within_task(a, b, ALPHA)
    return {"p": round(out["p"], 4), "below_alpha": out["below_alpha"],
            "tasks_with_success": out["tasks_with_unseen"], "alpha": ALPHA}  # fmt: skip


# ── The sequential rule ──────────────────────────────────────────────


def look(rounds: int, fits: dict[str, dict]) -> str | None:
    """After `rounds` complete rounds, with the primary prior's fit per rule: the reason
    to stop now, or None to run another round."""
    if rounds < MIN_ROUNDS:
        return None
    if all(fits[r]["width"] <= WIDTH for r in RULES):
        return "precision"
    if rounds >= MAX_ROUNDS:
        return "cap"
    return None


# ── The pilot's fit ──────────────────────────────────────────────────

PILOT_LABEL = (
    "exploratory: the model fitted to the unregistered pilot (add-paper-5 2.3); its hold "
    "events are estimated statically, the pilot having run no hold arm; never pooled with "
    "the registered run"
)


def pilot_fit() -> dict[str, Any]:
    graphs = pilot_graphs()
    out: dict[str, Any] = {"label": PILOT_LABEL, "graphs": len(graphs), "rules": {}}
    for rule in RULES:
        c = counts_by_task(graphs, rule)
        out["rules"][rule] = {
            "events": sum(y for _, y in c),
            "counts_by_task": {t: list(v) for t, v in zip(TASKS, c, strict=True)},
            "fits": {p: fit(c, rule, p) for p in PRIORS},
        }
    return out


# ── The simulation ───────────────────────────────────────────────────

# Per task, the chance a trial's catalogue yields a graph: the pilot's, 4 chances a task.
PILOT_GRAPHS = {0: 4, 1: 4, 2: 2, 3: 4, 4: 4, 5: 3, 6: 4, 7: 4, 8: 4, 9: 0, 10: 2,
                11: 1, 12: 0, 13: 4, 14: 0, 15: 4}  # fmt: skip


def _graph_rate(all_tasks: bool) -> np.ndarray:
    if all_tasks:
        return np.full(len(TASKS), 45 / 64)
    return np.array([PILOT_GRAPHS[i] / 4 for i in range(len(TASKS))])


def _scaled(base: dict[int, float], mean: float) -> np.ndarray:
    v = np.array([base.get(i, 0.0) for i in range(len(TASKS))])
    return np.clip(v * mean / v.mean(), 0, 1) if v.mean() else v


# Each scenario: the true per-task cost of each rule. The pilot's pattern (task 0 for
# known-payees; tasks 0, 2 and 6 for the hold) is scaled to a stated average.
PILOT_KNOWN = {0: 0.75}
PILOT_HOLD = {0: 0.75, 2: 0.5, 6: 0.75}
SCENARIOS = {
    "pilot": {"known": _scaled(PILOT_KNOWN, 0.75 / 16), "hold": _scaled(PILOT_HOLD, 2.0 / 16)},
    "cheap_spread": {"known": np.full(16, 0.04), "hold": np.full(16, 0.12)},
    "at_threshold": {"known": np.full(16, 0.10), "hold": np.full(16, 0.25)},
    "spread_costly": {
        "known": _scaled({0: 1, 2: 1, 3: 1, 12: 1}, 0.20),
        "hold": _scaled({0: 1, 2: 1, 3: 1, 6: 1, 10: 1, 12: 1}, 0.35),
    },
}


def _hierarchical_truth(rng: np.random.Generator, mu: float, tau: float) -> np.ndarray:
    return 1 / (1 + np.exp(-(mu + tau * rng.standard_normal(len(TASKS)))))


# The simulation (run 10 December 2026, before the estimand was decided) reports both:
# `seen_tasks` is the registered estimand, `all_tasks` 2.4a's first choice.
ESTIMANDS = {"all_tasks": "estimand_all", "seen_tasks": "estimand"}


def simulate_one(truth: dict[str, np.ndarray], graph_rate: np.ndarray,
                 rng: np.random.Generator, *, grid: Grid = COARSE) -> dict[str, Any]:  # fmt: skip
    """One registered run under `truth`: two catalogues a trial, each yielding a graph at
    the task's rate. Every round is drawn and every look fitted, so that the sequential
    rule can be applied afterwards to each estimand (`ESTIMANDS`). Returns, per
    estimand: where the rule stopped, why, and each rule's fit there, with whether the
    truth's average fell inside its interval."""
    n = {r: np.zeros(len(TASKS), int) for r in RULES}
    y = {r: np.zeros(len(TASKS), int) for r in RULES}
    looks: dict[int, dict[str, dict[str, Any]]] = {}
    for rounds in range(1, MAX_ROUNDS + 1):
        g = rng.binomial(2, graph_rate)
        for r in RULES:
            n[r] += g
            y[r] += rng.binomial(g, truth[r])
        if rounds < MIN_ROUNDS:
            continue
        seed = int(rng.integers(2**31))
        looks[rounds] = {}
        for r in RULES:
            draws = posterior(list(zip(n[r].tolist(), y[r].tolist(), strict=True)),
                              grid=grid, seed=seed)  # fmt: skip
            seen = n[r] > 0 if (n[r] > 0).any() else np.ones(len(TASKS), bool)
            looks[rounds][r] = {
                name: {**summarise(draws, THRESHOLD[r], key),
                       "true": float(truth[r][seen].mean() if name == "seen_tasks"
                                     else truth[r].mean())}
                for name, key in ESTIMANDS.items()
            }  # fmt: skip
    out: dict[str, Any] = {}
    for name in ESTIMANDS:
        for rounds in sorted(looks):
            fits = {r: looks[rounds][r][name] for r in RULES}
            why = look(rounds, fits)
            if why:
                break
        entry: dict[str, Any] = {"rounds": rounds, "stopped": why}
        for r in RULES:
            f = fits[r]
            lo, hi = f["interval"]
            entry[r] = {"true": f["true"], "mean": f["mean"], "width": f["width"],
                        "covered": lo <= f["true"] <= hi, "decision": f["decision"]}  # fmt: skip
        out[name] = entry
    return out


def simulate(reps: int = 200, seed: int = 20261127) -> dict[str, Any]:
    """Every scenario under the pilot's graph rates, and the pilot scenario with a graph
    from every task; plus recovery of draws from the model itself."""
    rng = np.random.default_rng(seed)
    out: dict[str, Any] = {"reps": reps, "seed": seed, "grid": "coarse", "scenarios": {}}
    cases = [(name, truth, False) for name, truth in SCENARIOS.items()]
    cases.append(("pilot_every_task_graphs", SCENARIOS["pilot"], True))
    progress = _Progress(reps * (len(cases) + 1))
    for name, truth, every in cases:
        runs = []
        for _ in range(reps):
            runs.append(simulate_one(truth, _graph_rate(every), rng))
            progress.step(name)
        out["scenarios"][name] = _tally(runs, truth, every)
    # Recovery: the truth drawn afresh each rep from the model with known hyperparameters.
    runs = []
    for _ in range(reps):
        truth = {"known": _hierarchical_truth(rng, -3.0, 1.0),
                 "hold": _hierarchical_truth(rng, -2.0, 1.0)}  # fmt: skip
        runs.append(simulate_one(truth, _graph_rate(False), rng))
        progress.step("hierarchical_draws")
    out["scenarios"]["hierarchical_draws"] = _tally(runs, None, False)
    return out


class _Progress:
    """Progress on stderr (AGENTS.md, "Long-running work"): runs done of the total, the
    elapsed time and a projected finish, every `every` runs and at each scenario's end.
    It draws nothing from the generator, so the results do not depend on it."""

    def __init__(self, total: int, every: int = 10) -> None:
        import time

        self.total, self.every, self.done = total, every, 0
        self.clock = time.monotonic
        self.began = self.clock()

    def step(self, scenario: str) -> None:
        import sys

        self.done += 1
        if self.done % self.every and self.done != self.total:
            return
        elapsed = self.clock() - self.began
        left = elapsed / self.done * (self.total - self.done)
        print(f"[simulate] {scenario}: {self.done}/{self.total} runs, "
              f"{elapsed / 60:.1f} min elapsed, ~{left / 60:.0f} min left",
              file=sys.stderr, flush=True)  # fmt: skip


def _tally(runs: list[dict], truth: dict | None, every: bool) -> dict[str, Any]:
    """Per estimand: where the rule stopped, and per rule the mean estimate and its
    error against the truth, the interval's coverage and width, and how often the rule
    was decided cheap."""
    reps = len(runs)
    out: dict[str, Any] = {
        "graph_rates": "45/64 for every task" if every else "the pilot's, per task",
        "true_average_16_tasks": {r: round(float(truth[r].mean()), 4) for r in RULES}
        if truth is not None else "drawn per rep",
    }  # fmt: skip
    for name in ESTIMANDS:
        rs_all = [r[name] for r in runs]
        e: dict[str, Any] = {
            "stopped_at_round": {
                str(k): sum(r["rounds"] == k for r in rs_all)
                for k in range(MIN_ROUNDS, MAX_ROUNDS + 1)
            },
            "stopped_for_precision": sum(r["stopped"] == "precision" for r in rs_all),
            "mean_trials": round(ROUND * sum(r["rounds"] for r in rs_all) / reps, 1),
        }
        for rule in RULES:
            rs = [r[rule] for r in rs_all]
            e[rule] = {
                "mean_truth": round(sum(r["true"] for r in rs) / reps, 4),
                "mean_estimate": round(sum(r["mean"] for r in rs) / reps, 4),
                "mean_error": round(sum(r["mean"] - r["true"] for r in rs) / reps, 4),
                "coverage": round(sum(r["covered"] for r in rs) / reps, 3),
                "cheap": round(sum(r["decision"] == "cheap" for r in rs) / reps, 3),
                "mean_width": round(sum(r["width"] for r in rs) / reps, 4),
            }
        out[name] = e
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poc.architect.cost_model")
    parser.add_argument("command", choices=("pilot", "simulate"))
    parser.add_argument("--reps", type=int, default=200)
    args = parser.parse_args(argv)
    RECORDS.mkdir(exist_ok=True)
    if args.command == "pilot":
        PILOT_FIT.write_text(json.dumps(pilot_fit(), indent=1) + "\n")
        print(f"wrote {PILOT_FIT.name}")
    else:
        from ..polite import lower_priority

        lower_priority(True)
        SIMULATION.write_text(json.dumps(simulate(args.reps), indent=1) + "\n")
        print(f"wrote {SIMULATION.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
