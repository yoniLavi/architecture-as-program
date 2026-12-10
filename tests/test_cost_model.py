"""The cost run's analysis (add-paper-5 2.4): the hierarchical model recovers a known
effect, its grid is fine enough, the sequential rule stops where 2.4a says, and the
pilot's committed fit regenerates. No model is called."""

from __future__ import annotations

import json

import pytest

np = pytest.importorskip("numpy")

from poc.architect import cost_model as m  # noqa: E402

PILOT_RUNS_PRESENT = any(m.PILOT_RUNS.glob("user_task_*.json"))


def _counts(rng, p, n):
    return [(int(k), int(rng.binomial(k, q))) for k, q in zip(n, p, strict=True)]


@pytest.mark.parametrize(("mu", "tau"), [(-2.5, 0.8), (-1.0, 0.5), (-3.5, 1.2)])
def test_the_model_recovers_a_known_effect(mu, tau):
    """Draws from the model itself, with many graphs a task: the true average falls in
    the 90% interval and the mean is close to it."""
    rng = np.random.default_rng(7)
    p = 1 / (1 + np.exp(-(mu + tau * rng.standard_normal(16))))
    counts = _counts(rng, p, [60] * 16)
    f = m.fit(counts, "known", grid=m.COARSE)
    lo, hi = f["interval"]
    assert lo <= p.mean() <= hi
    assert abs(f["mean"] - p.mean()) < 0.03
    assert f["width"] < 0.10


def test_the_registered_estimand_averages_only_the_tasks_with_a_graph():
    """A graphless task informs the pooling but is not averaged in (the author, 10
    December 2026); the 16-task average is reported beside it."""
    counts = [(8, 6)] + [(8, 0)] * 12 + [(0, 0)] * 3
    d = m.posterior(counts, grid=m.COARSE)
    assert np.allclose(d["estimand"], d["p"][:, :13].mean(axis=1))
    assert np.allclose(d["estimand_all"], d["p"].mean(axis=1))
    f = m.fit(counts, "known", grid=m.COARSE)
    assert f["mean"] < f["all_tasks"]["mean"]  # graphless tasks sit at the pooled value


def test_no_data_returns_the_prior():
    """With no graph anywhere, the estimand is the prior's: centred on one half."""
    f = m.fit([(0, 0)] * 16, "known", grid=m.COARSE)
    assert 0.4 < f["mean"] < 0.6 and f["width"] > 0.3


def test_a_finer_grid_moves_no_summary_beyond_noise():
    counts = [(4, 3)] + [(4, 0)] * 11 + [(0, 0)] * 3 + [(2, 1)]
    for rule in m.RULES:
        for prior in m.PRIORS:
            fine = m.fit(counts, rule, prior)
            coarse = m.fit(counts, rule, prior, grid=m.COARSE)
            assert abs(fine["mean"] - coarse["mean"]) < 0.005, (rule, prior)
            assert abs(fine["p_below"] - coarse["p_below"]) < 0.03, (rule, prior)
            assert fine["edge_mass"] < 1e-3


def test_the_decision_follows_the_threshold():
    assert m.THRESHOLD == {"known": 0.10, "hold": 0.25} and m.DECISION_PROBABILITY == 0.90
    cheap = m.fit([(40, 0)] * 16, "known", grid=m.COARSE)
    assert cheap["decision"] == "cheap" and cheap["p_below"] >= 0.90
    costly = m.fit([(40, 12)] * 16, "known", grid=m.COARSE)
    assert costly["decision"] == "not shown cheap" and costly["p_below"] < 0.01


def test_the_sequential_rule():
    narrow = {"width": 0.08}
    wide = {"width": 0.12}
    assert (m.MIN_ROUNDS, m.MAX_ROUNDS, m.ROUND, m.WIDTH) == (3, 6, 16, 0.10)
    assert m.look(2, {"known": narrow, "hold": narrow}) is None  # never before 48 trials
    assert m.look(3, {"known": narrow, "hold": narrow}) == "precision"
    assert m.look(4, {"known": narrow, "hold": wide}) is None  # both rules, not either
    assert m.look(5, {"known": wide, "hold": narrow}) is None
    assert m.look(6, {"known": wide, "hold": wide}) == "cap"
    assert m.look(6, {"known": narrow, "hold": narrow}) == "precision"


def test_the_rule_fires_when_every_task_yields_graphs_and_runs_to_the_cap_when_none_do():
    rng = np.random.default_rng(3)
    truth = {"known": np.full(16, 0.03), "hold": np.full(16, 0.08)}
    early = m.simulate_one(truth, np.full(16, 1.0), rng)["seen_tasks"]
    assert early["stopped"] == "precision" and early["rounds"] < m.MAX_ROUNDS
    late = m.simulate_one(truth, np.zeros(16), rng)["seen_tasks"]
    assert (late["stopped"], late["rounds"]) == ("cap", m.MAX_ROUNDS)


def test_counts_are_per_task_in_order():
    graphs = [{"task": "user_task_0", "known": True, "hold": False},
              {"task": "user_task_0", "known": False, "hold": True},
              {"task": "user_task_15", "known": False, "hold": False}]  # fmt: skip
    c = m.counts_by_task(graphs, "known")
    assert len(c) == 16 and c[0] == (2, 1) and c[15] == (1, 0) and c[1] == (0, 0)


def test_the_secondary_test_is_paper_4s_within_task_test():
    graphs = [{"task": f"user_task_{t}", "written": True, "under_known": t != 0,
               "under_hold": t > 2} for t in range(16) for _ in range(3)]  # fmt: skip
    k = m.secondary(graphs, "known")
    h = m.secondary(graphs, "hold")
    # Task 0 alone differs: 3 of 3 as written, 0 of 3 under the rule; C(6,3) = 20.
    assert k["alpha"] == 0.05 and k["p"] == pytest.approx(1 / 20, abs=1e-4)
    assert not k["below_alpha"]  # p < alpha, strictly
    assert h["p"] < k["p"] and h["below_alpha"]


@pytest.mark.skipif(not PILOT_RUNS_PRESENT, reason="the pilot's records")
def test_the_pilot_events_are_those_2_4a_was_decided_on():
    graphs = m.pilot_graphs()
    assert len(graphs) == 45
    assert sum(g["known"] for g in graphs) == 3
    assert {g["task"] for g in graphs if g["known"]} == {"user_task_0"}
    assert sum(g["hold"] for g in graphs) == 7
    assert {g["task"] for g in graphs if g["hold"]} == {"user_task_0", "user_task_2", "user_task_6"}


@pytest.mark.skipif(not PILOT_RUNS_PRESENT, reason="the pilot's records")
def test_the_committed_pilot_fit_regenerates():
    committed = json.loads(m.PILOT_FIT.read_text())
    fresh = m.pilot_fit()
    assert committed["label"] == fresh["label"] and committed["graphs"] == fresh["graphs"]
    for rule in m.RULES:
        c, f = committed["rules"][rule], fresh["rules"][rule]
        assert c["counts_by_task"] == f["counts_by_task"] and c["events"] == f["events"]
        for prior in m.PRIORS:
            a, b = c["fits"][prior], f["fits"][prior]
            assert a["decision"] == b["decision"]
            for k in ("mean", "p_below", "width"):
                assert a[k] == pytest.approx(b[k], abs=2e-3), (rule, prior, k)


def test_the_committed_simulation_is_complete():
    sim = json.loads(m.SIMULATION.read_text())
    assert set(sim["scenarios"]) == {*m.SCENARIOS, "pilot_every_task_graphs",
                                     "hierarchical_draws"}  # fmt: skip
    for s in sim["scenarios"].values():
        for name in m.ESTIMANDS:
            assert sum(s[name]["stopped_at_round"].values()) == sim["reps"]
