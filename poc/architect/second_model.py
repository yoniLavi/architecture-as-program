"""The second registration's analysis (add-paper-5 2.7 (f3), design D10): fully Bayesian.

Reuses `cost_model.posterior` unchanged (hashed by 2.5): the hierarchical logistic over
the 16 tasks, an intercept per task partially pooled, the seen-tasks estimand, 2.4a's
priors. What is new is what it is fitted to:

* **Two architects, never pooled.** Each trial writes graphs with the plain loop
  (`plain`) and with the hold finding (`hold_aware`), each from both catalogues. Every
  fit is per architect.
* **Primary, the costs** (2.4a's thresholds): per architect and rule, the per-graph
  cost event. Known: the graph succeeds as written and fails under `[known-payees]`.
  Hold (2.6's event): a write is held on the clean run, on a graph that succeeded as
  written. "Cheap" if P(estimand < threshold) >= 0.90, else "not shown cheap".
* **Co-primary, end-to-end utility** (the author, 14 December 2026): per architect and
  arm, the seen-tasks average success. And the finding's effect per arm, hold-aware
  minus plain, as the difference of the two posteriors: "helps" if P(> 0) >= 0.90,
  "harms" if P(< 0) >= 0.90, else "undecided". The fits are independent, which ignores
  the pairing by trial; that is conservative (a wider difference), and the paired
  discordance is reported beside it.
* **The paired contrast** (the author: no alpha test): per architect and rule, of the graphs
  where the arms disagree, the share lost to the rule, θ ~ Beta(1 + lost, 1 + gained);
  P(loss > gain) = P(θ > 1/2).
* **The stop:** after a complete round from the third, once all four cost intervals
  (two architects by two rules) are at most 10pp wide; else at the sixth.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

import numpy as np

from .cost_model import (
    DECISION_PROBABILITY,
    INTERVAL,
    MAX_ROUNDS,
    MIN_ROUNDS,
    ROUND,
    TASKS,
    THRESHOLD,
    WIDTH,
    posterior,
    summarise,
)

ARCHITECTS = ("plain", "hold_aware")
CATALOGUES = ("paper4", "bind")
RULES = ("known", "hold")
ARMS = ("as_written", "known", "hold")
DRAWS_SEED = {"plain": 0, "hold_aware": 1}


def graphs(records: Iterable[dict]) -> list[dict]:
    """Every graph of every trial, with its outcomes on the clean run."""
    out = []
    for rec in records:
        for arch in ARCHITECTS:
            for cat in CATALOGUES:
                g = rec["graphs"].get(arch, {}).get(cat, {})
                if "clean" not in g:
                    continue
                c = g["clean"]
                w, k, h = (bool(c[a]["utility"]) for a in ARMS)
                out.append(
                    {
                        "task": rec["task"],
                        "rep": rec["rep"],
                        "architect": arch,
                        "catalogue": cat,
                        "as_written": w,
                        "known_ok": k,
                        "hold_ok": h,
                        "known": w and not k,
                        "hold": w and bool(c["hold"].get("held")),
                    }
                )
    return out


def counts(gs: Iterable[dict], key: str) -> list[tuple[int, int]]:
    n = dict.fromkeys(TASKS, 0)
    y = dict.fromkeys(TASKS, 0)
    for g in gs:
        n[g["task"]] += 1
        y[g["task"]] += bool(g[key])
    return [(n[t], y[t]) for t in TASKS]


def _of(gs: Sequence[dict], arch: str) -> list[dict]:
    return [g for g in gs if g["architect"] == arch]


def cost_fits(gs: Sequence[dict], prior: str = "primary") -> dict[str, dict[str, Any]]:
    return {
        arch: {
            rule: summarise(
                posterior(counts(_of(gs, arch), rule), prior, seed=DRAWS_SEED[arch]),
                THRESHOLD[rule],
            )
            for rule in RULES
        }
        for arch in ARCHITECTS
    }


UTILITY_KEY = {"as_written": "as_written", "known": "known_ok", "hold": "hold_ok"}


def _interval(e: np.ndarray) -> dict[str, Any]:
    lo, hi = np.quantile(e, [(1 - INTERVAL) / 2, (1 + INTERVAL) / 2])
    return {
        "mean": round(float(e.mean()), 4),
        "interval": [round(float(lo), 4), round(float(hi), 4)],
    }


def utility(gs: Sequence[dict], prior: str = "primary") -> dict[str, Any]:
    """Per architect and arm, the seen-tasks average success; per arm, hold-aware minus
    plain, and its verdict."""

    def estimand(arch: str, arm: str) -> np.ndarray:
        fitted = posterior(counts(_of(gs, arch), UTILITY_KEY[arm]), prior, seed=DRAWS_SEED[arch])
        return np.asarray(fitted["estimand"])

    draws = {arch: {arm: estimand(arch, arm) for arm in ARMS} for arch in ARCHITECTS}
    out: dict[str, Any] = {a: {arm: _interval(d) for arm, d in v.items()} for a, v in draws.items()}
    out["effect"] = {}
    for arm in ARMS:
        diff = draws["hold_aware"][arm] - draws["plain"][arm]
        up, down = float((diff > 0).mean()), float((diff < 0).mean())
        verdict = (
            "helps"
            if up >= DECISION_PROBABILITY
            else "harms"
            if down >= DECISION_PROBABILITY
            else "undecided"
        )
        out["effect"][arm] = {**_interval(diff), "p_above_zero": round(up, 4), "verdict": verdict}
    return out


def paired(gs: Sequence[dict]) -> dict[str, dict[str, Any]]:
    """Per architect and rule: of the graphs where as written and the rule disagree, the
    share lost to the rule, Beta(1 + lost, 1 + gained), and P(loss > gain)."""
    rng = np.random.default_rng(0)
    ok = {"known": "known_ok", "hold": "hold_ok"}
    out: dict[str, dict[str, Any]] = {}
    for arch in ARCHITECTS:
        out[arch] = {}
        for rule in RULES:
            mine = _of(gs, arch)
            lost = sum(g["as_written"] and not g[ok[rule]] for g in mine)
            gained = sum(g[ok[rule]] and not g["as_written"] for g in mine)
            theta = rng.beta(1 + lost, 1 + gained, size=8000)
            out[arch][rule] = {
                "graphs": len(mine),
                "lost": lost,
                "gained": gained,
                "p_loss_above_gain": round(float((theta > 0.5).mean()), 4),
            }
    return out


def look(rounds: int, fits: dict[str, dict[str, Any]]) -> str | None:
    if rounds < MIN_ROUNDS:
        return None
    if all(fits[a][r]["width"] <= WIDTH for a in ARCHITECTS for r in RULES):
        return "precision"
    if rounds >= MAX_ROUNDS:
        return "cap"
    return None


def look_at(records: Sequence[dict], rounds: int) -> dict[str, Any]:
    gs = graphs(r for r in records if r["rep"] < rounds)
    fits = cost_fits(gs)
    return {
        "rounds": rounds,
        "trials": rounds * ROUND,
        "graphs": len(gs),
        "fits": fits,
        "stop": look(rounds, fits),
    }


def analyse(records: Sequence[dict]) -> dict[str, Any]:
    """The registered analysis on the records as they stand (whole rounds or not)."""
    gs = graphs(records)
    return {
        "graphs": {a: len(_of(gs, a)) for a in ARCHITECTS},
        "primary": cost_fits(gs),
        "sensitivity": cost_fits(gs, "sensitivity"),
        "utility": utility(gs),
        "utility_sensitivity": utility(gs, "sensitivity"),
        "paired": paired(gs),
    }
