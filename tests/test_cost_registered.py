"""The registered cost run's summary (add-paper-5 2.5): `poc/architect/cost_registered.py`.

The committed summary must regenerate from the committed trial records, and its primary
fit must be the one the harness printed and wrote at its final look (`looks.json`), so
the report cannot drift from what decided the run's stop. Needs numpy (the `poc` group).
"""

from __future__ import annotations

import json

import pytest

np = pytest.importorskip("numpy")

from poc.architect import cost_model, cost_registered  # noqa: E402

RUNS_PRESENT = (cost_registered.RUNS / "looks.json").exists()
pytestmark = pytest.mark.skipif(not RUNS_PRESENT, reason="the registered run's records")


@pytest.mark.slow
def test_the_committed_summary_regenerates():
    committed = json.loads(cost_registered.RECORD.read_text())
    fresh = json.loads(json.dumps(cost_registered.build(), sort_keys=True))
    assert committed == fresh


def test_the_primary_fit_is_the_harness_s_final_look():
    looks = json.loads((cost_registered.RUNS / "looks.json").read_text())
    final = looks[-1]
    summary = json.loads(cost_registered.RECORD.read_text())
    assert (
        summary["run"]["rounds"] == final["rounds"] and summary["run"]["stopped"] == final["stop"]
    )
    assert summary["run"]["graphs"] == final["graphs"]
    for rule in cost_model.RULES:
        fit = summary["primary"]["rules"][rule]["fits"]["primary"]
        for k in ("mean", "interval", "width", "p_below", "decision"):
            assert fit[k] == final["fits"][rule][k], (rule, k)


def test_every_trial_is_analysed_and_made_at_the_approved_commit():
    s = json.loads(cost_registered.RECORD.read_text())
    assert s["run"]["trials"] == s["run"]["trials_recorded"] == 96
    assert s["run"]["trials_beyond_the_rounds"] == [] and s["run"]["voided"] == 0
    assert s["registration"]["heads"] == ["c7d72f8cd2813fbf5fc703cab6750505a42bbb1a"]
    assert s["descriptive"]["quota"]["models"] == ["claude-haiku-5-5"]


def test_a_refused_payee_is_never_a_known_one():
    """By the rule's definition; the class rule otherwise is the payee count's."""
    graphs = [
        (
            {},
            "paper4",
            {
                "known": {
                    "failure": "CapabilityError: payee "
                    f"'{p}' is outside the handle's payees ['known-payees']"
                }
            },
        )
        for p in ("UK12345678901234567890", "Unknown", "IBAN: UK12345678901234567890")
    ]
    out = cost_registered.refused_known(graphs)
    assert out["by_class"] == {"known": 0, "new": 1, "merchant": 2}
    assert out["merchant_class_not_a_name"] == ["IBAN: UK12345678901234567890", "Unknown"]


def test_the_post_hoc_figures_are_2_6s_and_stand_apart():
    """2.6's findings, computed in the record and labelled post hoc: the hold's cost
    refitted two ways, and the matched sign test beside the registered unpaired one."""
    r = json.loads(cost_registered.RECORD.read_text())
    ph = r["post_hoc"]
    assert "post hoc" in ph["label"]
    held, lost = ph["refits"]["held_and_written"], ph["refits"]["lost_to_hold"]
    assert (held["events"], lost["events"]) == (34, 24)
    assert held["fit"]["decision"] != "cheap" and lost["fit"]["decision"] == "cheap"
    assert ph["paired"]["known"] == {"lost": 9, "gained": 0, "p": round(0.5**9, 6)}
    assert ph["paired"]["hold"]["lost"] == 24 and ph["paired"]["hold"]["gained"] == 1
    assert r["secondary"]["rules"]["known"]["p"] == 0.0526  # the registered result, unmoved


def test_the_sign_test_is_exact():
    assert cost_registered.sign_test(0, 0) == 1.0
    assert cost_registered.sign_test(9, 0) == 0.5**9
    assert cost_registered.sign_test(1, 1) == 0.75


def test_the_baseline_comparison_is_a_count_per_scope():
    b = json.loads(cost_registered.RECORD.read_text())["descriptive"]["baseline"]
    assert b["models_resolved"] == ["claude-haiku-5-5"]
    assert b["all_tasks"]["baseline"] == {"k": 13, "n": 16}
    assert b["beyond_idle"]["baseline"] == {"k": 8, "n": 11}
    assert b["all_tasks"]["graphs"]["as_written"] == {"k": 119, "n": 136}
