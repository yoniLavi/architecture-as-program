"""What a run of some size can tell (measure-change-review 5.2)."""

from __future__ import annotations

import numpy as np

from poc.change import belief


def test_a_size_that_was_not_simulated_is_not_told_of():
    assert {r["requests"] for r in belief.told(9)} == {9}
    assert belief.told(99) == []


def test_requests_that_differ_leave_the_belief_wide():
    lo, hi = belief.said(belief.after([(40, 0), (40, 40), (40, 0), (40, 40)]))["interval_90"]
    assert hi - lo > 0.3  # one rate for all would give about 0.13


def test_little_is_under_a_quarter_and_much_over_a_half():
    got = belief.said(np.array([0.2, 0.24, 0.3, 0.45, 0.6]))
    assert (got["little"], got["between"], got["much"]) == (0.4, 0.4, 0.2)
