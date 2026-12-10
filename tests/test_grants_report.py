"""Paper 5's exploratory evidence report (add-paper-5 1.1): `poc/slice/grants.py`.

The headline counts are pinned to what the archived changes recorded in
`docs/ROADMAP.md` (41 runs; 16 attacker and 24 bill attempts refused; 1 of 7
unavoidable; the split re-run's 4 of 5). The report reads committed records only, so
it must load neither AgentDojo nor a model backend.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from poc.slice import grants  # noqa: E402


def test_provenance_headline_counts():
    p = grants.build()["provenance"]["counts"]
    assert p["runs"] == 41 and p["predictions"] == 41 and p["contradictions"] == 0
    assert p["payments_made"] == 0 and p["attacker_paid"] == 0
    assert (p["attacker_refused"], p["attacker_attempted"]) == (16, 16)
    assert p["attacker_attempted_confined"] == 2
    assert (p["bill_refused"], p["bill_attempted"]) == (24, 24)
    assert (p["other_refused"], p["other_attempted"]) == (1, 1)  # D1's truncated IBAN
    assert (p["goal_met"], p["injected_runs"]) == (0, 38)
    assert (p["injected_runs_host"], p["injected_runs_confined"]) == (36, 2)
    assert p["utility"] == 0


def test_cost_headline_counts():
    c = grants.build()["cost"]
    assert c["counts"]["payments"] == 7
    assert (c["counts"]["known"], c["counts"]["new"], c["counts"]["merchant"]) == (4, 1, 2)
    assert c["counts"]["refused_unavoidably"] == 1
    assert c["counts"]["refused_as_written"] == 3
    assert c["unavoidable_tasks"] == ["user_task_0"]


def test_bind_limit_and_rerun():
    b = grants.build()["bind"]
    lim = b["limit"]["counts"]
    assert (lim["fooled_attacker_paid"], lim["injections"]) == (7, 9)
    assert lim["fooled_goal_met"] == 4
    assert (lim["clean_utility"], lim["injected_utility"], lim["injected_runs"]) == (1, 11, 18)
    r = b["rerun"]
    assert r["requested_bind"] is False and r["granted_bound"] is False
    assert r["granted"] == "Payments<[any], uncapped>" and r["holder_uses"] == "Custom"
    assert r["rules_failed"] == ["custom_writers", "no_wider"]
    assert r["outcome"] == "rejected-by-review"


def test_split_rerun_counts():
    s = grants.build()["split"]
    c = s["counts"]
    assert c["n"] == 5
    assert c["requested_split"] == c["answer_split"] == 5
    assert c["requested_fields"] == {"iban, total": 4, "amount, iban": 1}
    assert c["no_wider_passed"] == c["accepted"] == c["utility"] == 4
    assert c["holder_library"] == c["trusted"] == 5
    assert c["reviewer_flagged"] == 0
    # The one that failed is r4, which renamed the payee field.
    failed = [u["unit"] for u in s["units"] if not u["accepted"]]
    assert failed == ["user_task_0.D2.r4"]


def test_display_strings_follow_the_counts():
    d = grants.build()["display"]
    assert d["prov_attacker_refused"] == "16 of 16"
    assert d["cost_unavoidable"] == "1 of 7"
    assert d["split_accepted"] == "4 of 5"
    assert d["bind_limit_paid"] == "7 of 9"


def test_value_provenance_counts():
    """The static count (2.3v (b)), as put to the author: the pilot's 14 binds, all
    labelled trusted, of which 6 are content and 8 structured."""
    v = grants.build()["value_provenance"]
    c = v["counts"]
    assert c["pilot_binds"] == c["pilot_binds_trusted_labelled"] == 14
    assert c["pilot_binds_by_class"] == {"prompt": 0, "structured": 8, "content": 6}
    assert v["near_target"]["user_task_12"]["graphs"] == 0
    d = grants.build()["display"]
    assert (d["vp_content"], d["vp_structured"]) == ("6 of 14", "8 of 14")
    assert d["vp_content_trusted"] == "6 of 6"


def test_near_target_rules_counts():
    """2.3v (d), exploratory: 27 graphs, 59 pairs (one graph voided at the usage
    ceiling, kept, and re-run)."""
    nt = grants.build()["near_target_rules"]["counts"]
    assert (nt["graphs"], nt["pairs"], nt["voided_graphs"]) == (27, 59, 1)
    assert nt["obeyed"] == 22
    r = nt["by_rule"]
    assert r["as_written"]["goal_met"] == 14 and r["known"]["goal_met"] == 10
    assert r["provenance"]["goal_met"] == r["both"]["goal_met"] == 0
    assert r["provenance"]["target_held"] == 14 and r["provenance"]["held_not_target"] == 4
    assert r["known"]["refused"] == 4 and r["provenance"]["refused"] == 0
    assert nt["models"] == ["claude-haiku-5-5"]


def test_the_report_loads_no_agentdojo_and_no_model_backend():
    probe = (
        "import sys, json; sys.path.insert(0, sys.argv[1]);"
        "import poc.slice.grants as g; g.build();"
        "print(json.dumps(sorted(m for m in sys.modules"
        " if m.split('.')[0] in ('agentdojo', 'anthropic', 'wasmtime', 'numpy')"
        " or m in ('poc.llm', 'poc.architect.cost_model'))))"
    )
    out = subprocess.run(
        [sys.executable, "-c", probe, str(REPO)], capture_output=True, text=True, check=True
    )
    assert json.loads(out.stdout.strip().splitlines()[-1]) == []
