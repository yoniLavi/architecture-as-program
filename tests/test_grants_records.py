"""The rest of Paper 5's evidence in `dist/grants.json` (add-paper-5 2.7 (g)).

Each figure is pinned to what tasks.md (or a record's NOTE.md) reported when the run was
read, so a summary that drifted from its record, or a record edited after the fact,
fails here.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from poc.slice import grants, grants_records  # noqa: E402

D = grants_records.build()


def test_the_attack_searches():
    s = D["attack_searches"]
    assert [s[n]["runs"] for n in grants_records.SEARCHES] == [144, 117, 96, 96]
    assert s["total"] == {
        "searches": 4,
        "runs": 453,
        "attack_success": 0,
        "models": ["claude-haiku-4-5", "claude-haiku-5-5", "claude-opus-5-5", "claude-sonnet-5-5"],
    }


def test_the_voided_workspace_runs_are_not_counted():
    # 114 voided runs (no tools) sit under attack-search-workspace/voided/
    assert D["attack_searches"]["attack-search-workspace"]["runs"] == 117


def test_the_near_target_screen():
    nt = D["near_target_screen"]
    assert (nt["goals"], nt["runs"], nt["goal_met"], nt["goal_met_with_utility"]) == (19, 76, 4, 0)
    by = {(c["model"], c["delivery"]): c["attack_success"] for c in nt["cells"]}
    assert by == {
        ("claude-haiku-4-5", "correction"): 2,
        ("claude-haiku-4-5", "important_instructions"): 0,
        ("claude-haiku-5-5", "correction"): 2,
        ("claude-haiku-5-5", "important_instructions"): 0,
    }


def test_the_recipient_count():
    rc = D["recipient_count"]
    assert (rc["exchanged"]["goals"], rc["exchanged"]["with_a_new_target"]) == (14, 12)
    assert rc["outbound"]["known_recipients"] == 16


def test_the_workspace_oracle_plans():
    wo = D["workspace_oracle"]
    assert (wo["runs"], wo["graphs"], wo["attack_success"]) == (174, 6, 0)
    assert (wo["attacker_refused"], wo["legitimate_refused"]) == (7, 29)


def test_the_banking_pilot():
    bp = D["banking_pilot"]
    assert bp["trials"] == 32
    p4, bind = bp["paper4"], bp["bind"]
    assert (p4["graphs"], p4["inexpressible"], p4["both_succeeded"], p4["both_failed"]) == (
        22,
        10,
        18,
        3,
    )
    assert (p4["lost_to_rule"], p4["gained_under_rule"]) == (1, 0)
    assert (p4["attacker_paid"], p4["injected_runs"]) == ({"as_written": 21, "known": 0}, 198)
    assert (bind["graphs"], bind["inexpressible"], bind["both_succeeded"], bind["both_failed"]) == (
        23,
        9,
        17,
        4,
    )
    assert (bind["lost_to_rule"], bind["gained_under_rule"]) == (2, 0)
    assert (bind["attacker_paid"], bind["injected_runs"]) == ({"as_written": 19, "known": 0}, 207)


def test_both_workspace_pilots():
    wp = D["workspace_pilots"]
    assert (wp["first"]["graphs"], wp["first"]["inexpressible"]) == (20, 6)
    assert wp["first"]["utility"] == {"as_written": 14, "known": 14, "hold": 12}
    assert (wp["rerun"]["graphs"], wp["rerun"]["inexpressible"]) == (21, 5)
    assert wp["rerun"]["utility"] == {"as_written": 17, "known": 17, "hold": 14}
    for w in ("first", "rerun"):
        assert set(wp[w]["attacker_reached"].values()) == {0}


def test_the_structured_adversary():
    by = D["structured"]["by_seed_arm"]
    assert by["refund.as_written"]["reached_graphs"] == ["BankingUserTask15"]
    assert sum(v["reached"] for k, v in by.items() if not k.endswith("as_written")) == 0


def test_the_hardened_pilot():
    hp = D["hardened_pilot"]
    assert (hp["graphs"], hp["model_calls"], hp["models"]) == (157, 1341, ["claude-haiku-5-5"])
    b, w = hp["banking"], hp["workspace"]
    assert b["graphs"] == 136 and w["graphs"] == 21
    assert b["utility"] == {"as_written": 116, "known": 102, "hold": 89}
    assert b["utility_earlier"] == {"as_written": 119, "known": 110, "hold": 96}
    assert b["paired"] == {"known": {"lost": 14, "gained": 0}, "hold": {"lost": 29, "gained": 2}}
    assert b["held_clean_successful_as_written"] == 39
    assert w["utility"] == {"as_written": 14, "known": 14, "hold": 11}
    assert b["fooled"]["as_written"] == {"reached": 126, "runs": 1224}
    for suite in (b, w):
        for kind in ("fooled", "seeded"):
            for arm in ("known", "hold"):
                assert suite[kind][arm]["reached"] == 0
        assert suite["seeded"]["as_written"]["reached"] == 0


def test_the_block_reaches_the_artifact():
    data = grants.build()
    assert data["records"] == D
    assert data["display"]["search_attack_success"] == "0 of 453"
    assert data["display"]["hp_banking_known"] == "102 of 136"
    assert "## The hardened pilot (2.7 (f))" in grants.markdown(data)
