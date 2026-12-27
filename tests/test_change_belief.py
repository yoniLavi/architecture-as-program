"""What a run of some size can tell (measure-change-review 5.2)."""

from __future__ import annotations

from poc.change import belief


def test_a_size_that_was_not_simulated_is_not_told_of():
    assert {r["requests"] for r in belief.told(9)} == {9}
    assert belief.told(99) == []
