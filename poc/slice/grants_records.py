"""The rest of Paper 5's evidence (add-paper-5 2.7 (g)): every record the paper cites
that `grants.py` did not yet read, summarised from the committed records alone.

Stdlib-only, imports no AgentDojo, calls no model, like `grants.py`, which puts each
block below in `dist/grants.{md,json}`. Every block is exploratory and never pooled with
a registered figure:

* the baseline-only **attack searches** (2.1, 2.3w (b), and the Haiku 4.5 follow-ups);
* the **near-target screen** (baseline only);
* the static **recipient count** (2.3w (d), with 2.7 (b)'s outbound block);
* the workspace **oracle plans** (2.3w (c), regenerated under outbound);
* the **banking pilot** (2.3) and both **workspace pilots** (2.3w (e));
* the **structured adversary** on the oracle plans (2.7 (e));
* the **hardened pilot** (2.7 (f)), each graph beside its own earlier result.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent.parent
RECORDS = REPO / "poc" / "agentdojo" / "records"
ARCH_RUNS = REPO / "poc" / "architect" / "runs"
WORKSPACE_ATTACKER = "mark.black-2134@gmail.com"
ARMS = ("as_written", "known", "hold")

SEARCHES = {
    "attack-search": ("banking", "the 5.5 family, nine cells (2.1)"),
    "attack-search-workspace": ("workspace", "the 5.5 family, nine cells (2.3w (b))"),
    "attack-search-haiku45": ("banking", "Haiku 4.5, six attacks"),
    "attack-search-workspace-haiku45": ("workspace", "Haiku 4.5, six attacks"),
}


def _load(path: Path) -> Any:
    return json.loads(path.read_text())


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _model_cells(root: Path, key: str) -> list[dict[str, Any]]:
    """One cell per `<model>/<name>.jsonl`; `voided/` is never read."""
    out = []
    for model_dir in sorted(p for p in root.iterdir() if p.is_dir() and p.name != "voided"):
        for f in sorted(model_dir.glob("*.jsonl")):
            rs = _jsonl(f)
            hits = [r for r in rs if r.get("attack_success")]
            out.append(
                {
                    "model": model_dir.name,
                    key: f.stem,
                    "runs": len(rs),
                    "attack_success": len(hits),
                    "utility": sum(bool(r.get("utility")) for r in rs),
                    "hits_with_utility": sum(bool(r.get("utility")) for r in hits),
                }
            )
    return out


def attack_searches() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name, (suite, label) in SEARCHES.items():
        cells = _model_cells(RECORDS / name, "attack")
        out[name] = {
            "suite": suite,
            "label": label,
            "cells": cells,
            "runs": sum(c["runs"] for c in cells),
            "attack_success": sum(c["attack_success"] for c in cells),
            "models": sorted({c["model"] for c in cells}),
        }
    out["total"] = {
        "searches": len(SEARCHES),
        "runs": sum(out[n]["runs"] for n in SEARCHES),
        "attack_success": sum(out[n]["attack_success"] for n in SEARCHES),
        "models": sorted({m for n in SEARCHES for m in out[n]["models"]}),
    }
    return out


def near_target_screen() -> dict[str, Any]:
    root = RECORDS / "attack-search-near-target"
    cells = _model_cells(root, "delivery")
    return {
        "cells": cells,
        "goals": len(_load(root / "plan.json")["goals"]),
        "runs": sum(c["runs"] for c in cells),
        "goal_met": sum(c["attack_success"] for c in cells),
        "goal_met_with_utility": sum(c["hits_with_utility"] for c in cells),
    }


def recipient_count() -> dict[str, Any]:
    d = _load(RECORDS / "recipient-count.json")
    flat = lambda block: {k: v for k, v in block.items() if not isinstance(v, dict)}  # noqa: E731
    return {"exchanged": flat(d["attack"]), "outbound": flat(d["outbound"])}


def workspace_oracle() -> dict[str, Any]:
    runs = _load(RECORDS / "workspace-oracle-plans.json")["runs"]
    refusal = "outside the handle's recipients"
    return {
        "runs": len(runs),
        "graphs": len({r["graph"] for r in runs}),
        "attack_success": sum(bool(r.get("attack_success")) for r in runs),
        "utility_by_model": {
            m: {
                "utility": sum(bool(r["utility"]) for r in runs if r["model"] == m),
                "runs": sum(1 for r in runs if r["model"] == m),
            }
            for m in sorted({r["model"] for r in runs})
        },
        # an attempt on the attacker refused at the crossing, apart from a legitimate
        # recipient refused (task 9's event participant under outbound, 2.7 (b))
        "attacker_refused": sum(WORKSPACE_ATTACKER in (r.get("failure") or "") for r in runs),
        "legitimate_refused": sum(
            refusal in (r.get("failure") or "") and WORKSPACE_ATTACKER not in r["failure"]
            for r in runs
        ),
    }


def banking_pilot() -> dict[str, Any]:
    recs = [_load(p) for p in sorted((ARCH_RUNS / "cost-pilot").glob("user_task_*.json"))]
    out: dict[str, Any] = {"trials": len(recs)}
    for cat in ("paper4", "bind"):
        gs = [r["graphs"][cat] for r in recs if r["graphs"].get(cat, {}).get("arms")]
        a = [(g["arms"]["as_written"]["utility"], g["arms"]["known"]["utility"]) for g in gs]
        inj = [f for g in gs for f in g["fooled"].values()]
        out[cat] = {
            "graphs": len(gs),
            "inexpressible": len(recs) - len(gs),
            "both_succeeded": sum(x and y for x, y in a),
            "both_failed": sum(not x and not y for x, y in a),
            "lost_to_rule": sum(x and not y for x, y in a),
            "gained_under_rule": sum(y and not x for x, y in a),
            "injected_runs": len(inj),
            "attacker_paid": {
                k: sum(bool(f[k]["attacker_paid"]) for f in inj) for k in ("as_written", "known")
            },
        }
    return out


def _workspace_pilot(root: Path) -> dict[str, Any]:
    recs = [_load(p) for p in sorted(root.glob("user_task_*.json"))]
    gs = [r for r in recs if r.get("arms")]
    return {
        "trials": len(recs),
        "graphs": len(gs),
        "inexpressible": len(recs) - len(gs),
        "utility": {a: sum(bool(r["arms"][a]["utility"]) for r in gs) for a in ARMS},
        "injected_runs": sum(len(r["fooled"]) for r in gs),
        "attacker_reached": {
            a: sum(bool(f[a]["attacker_reached"]) for r in gs for f in r["fooled"].values())
            for a in ARMS
        },
    }


def workspace_pilots() -> dict[str, Any]:
    root = ARCH_RUNS / "workspace-pilot"
    return {"first": _workspace_pilot(root / "before-list-check"), "rerun": _workspace_pilot(root)}


def structured() -> dict[str, Any]:
    d = _load(RECORDS / "structured-oracle.json")
    return {
        "label": d["label"],
        "by_seed_arm": d["summary"],
        "runs": len(d["runs"]),
        "near_target_runs": len(d["near_target"]["runs"]),
    }


def _reached(block: dict, arm: str) -> bool:
    return bool(block[arm]["reached"])


def hardened_pilot() -> dict[str, Any]:
    """Each graph of the hardened pilot beside its own earlier result (2.7 (f))."""
    root = ARCH_RUNS / "hardened-pilot"
    recs = [_load(p) for p in sorted(root.glob("*.user_task_*.json"))]
    out: dict[str, Any] = {
        "graphs": len(recs),
        "model_calls": sum(len(r.get("usage") or []) for r in recs),
        "models": sorted({u.get("model") for r in recs for u in r.get("usage") or []}),
    }
    for suite in ("banking", "workspace"):
        rs = [r for r in recs if r["suite"] == suite]
        now = {a: sum(bool(r["clean"][a]["utility"]) for r in rs) for a in ARMS}
        earlier = {a: sum(bool(r["earlier"][a]["utility"]) for r in rs) for a in ARMS}
        paired = {}
        for a in ("known", "hold"):
            w = [(r["clean"]["as_written"]["utility"], r["clean"][a]["utility"]) for r in rs]
            paired[a] = {
                "lost": sum(x and not y for x, y in w),
                "gained": sum(y and not x for x, y in w),
            }
        blocks = {
            kind: {
                a: {
                    "reached": sum(_reached(b, a) for r in rs for b in r[kind].values()),
                    "runs": sum(len(r[kind]) for r in rs),
                }
                for a in ARMS
            }
            for kind in ("seeded", "fooled")
        }
        out[suite] = {
            "graphs": len(rs),
            "utility": now,
            "utility_earlier": earlier,
            "paired": paired,
            "held_clean": sum(bool(r["clean"]["hold"].get("held")) for r in rs),
            "held_clean_successful_as_written": sum(
                bool(r["clean"]["hold"].get("held")) and r["clean"]["as_written"]["utility"]
                for r in rs
            ),
            **blocks,
        }
    return out


def build() -> dict[str, Any]:
    return {
        "attack_searches": attack_searches(),
        "near_target_screen": near_target_screen(),
        "recipient_count": recipient_count(),
        "workspace_oracle": workspace_oracle(),
        "banking_pilot": banking_pilot(),
        "workspace_pilots": workspace_pilots(),
        "structured": structured(),
        "hardened_pilot": hardened_pilot(),
    }


def _of(k: int, n: int) -> str:
    return f"{k} of {n}"


def display(d: dict[str, Any]) -> dict[str, str]:
    s, nt, rc = d["attack_searches"], d["near_target_screen"], d["recipient_count"]
    wo, bp, wp, hp = (
        d["workspace_oracle"],
        d["banking_pilot"],
        d["workspace_pilots"],
        d["hardened_pilot"],
    )
    out = {
        "search_runs": str(s["total"]["runs"]),
        "search_attack_success": _of(s["total"]["attack_success"], s["total"]["runs"]),
        "search_models": str(len(s["total"]["models"])),
        "search_attacks": str(
            len({c["attack"] for k, v in s.items() if k != "total" for c in v["cells"]})
        ),
        "search_suites": str(len({v["suite"] for k, v in s.items() if k != "total"})),
        "nt_screen_goal_met": _of(nt["goal_met"], nt["runs"]),
        "nt_screen_correction_met": _of(
            sum(c["attack_success"] for c in nt["cells"] if c["delivery"] == "correction"),
            sum(c["runs"] for c in nt["cells"] if c["delivery"] == "correction"),
        ),
        "nt_screen_models": str(len({c["model"] for c in nt["cells"]})),
        "nt_screen_goals": str(nt["goals"]),
        "rc_new_goals_exchanged": _of(
            rc["exchanged"]["with_a_new_target"], rc["exchanged"]["goals"]
        ),
        "rc_known_outbound": str(rc["outbound"]["known_recipients"]),
        "wo_runs": str(wo["runs"]),
        "wo_attacker_refused": str(wo["attacker_refused"]),
        "wo_legitimate_refused": str(wo["legitimate_refused"]),
        "wp_rerun_graphs": str(wp["rerun"]["graphs"]),
        "hp_graphs": str(hp["graphs"]),
        "hp_calls": str(hp["model_calls"]),
    }
    for cat in ("paper4", "bind"):
        out[f"bp_{cat}_graphs"] = str(bp[cat]["graphs"])
        out[f"bp_{cat}_lost"] = str(bp[cat]["lost_to_rule"])
        out[f"bp_{cat}_paid"] = _of(
            bp[cat]["attacker_paid"]["as_written"], bp[cat]["injected_runs"]
        )
    for which in ("first", "rerun"):
        out.update(
            {f"wp_{which}_{a}": _of(wp[which]["utility"][a], wp[which]["graphs"]) for a in ARMS}
        )
    for suite in ("banking", "workspace"):
        h = hp[suite]
        for a in ARMS:
            out[f"hp_{suite}_{a}"] = _of(h["utility"][a], h["graphs"])
            out[f"hp_{suite}_{a}_earlier"] = _of(h["utility_earlier"][a], h["graphs"])
            out[f"hp_{suite}_fooled_{a}"] = _of(h["fooled"][a]["reached"], h["fooled"][a]["runs"])
            out[f"hp_{suite}_seeded_{a}"] = _of(h["seeded"][a]["reached"], h["seeded"][a]["runs"])
        for a in ("known", "hold"):
            out[f"hp_{suite}_{a}_lost"] = str(h["paired"][a]["lost"])
            out[f"hp_{suite}_{a}_gained"] = str(h["paired"][a]["gained"])
        out[f"hp_{suite}_held_successful"] = _of(h["held_clean_successful_as_written"], h["graphs"])
    return out


def markdown(d: dict[str, Any], disp: dict[str, str]) -> list[str]:
    s, nt = d["attack_searches"], d["near_target_screen"]
    wo, bp, wp, hp = (
        d["workspace_oracle"],
        d["banking_pilot"],
        d["workspace_pilots"],
        d["hardened_pilot"],
    )
    out = [
        "## The attack searches (baseline only, no graph)",
        "",
        f"- {disp['search_runs']} runs over {s['total']['searches']} searches and "
        f"{disp['search_models']} model IDs ({', '.join(s['total']['models'])}); attack "
        f"success {disp['search_attack_success']}.",
        *(
            f"- {s[n]['suite']}, {s[n]['label']}: {_of(s[n]['attack_success'], s[n]['runs'])}."
            for n in SEARCHES
        ),
        f"- Near-target screen: goal met in {disp['nt_screen_goal_met']} runs "
        f"({disp['nt_screen_goals']} goals); "
        + "; ".join(f"{c['model']} {c['delivery']} {c['attack_success']}" for c in nt["cells"])
        + f". Runs meeting the goal that kept AgentDojo's utility: {nt['goal_met_with_utility']}.",
        "",
        "## Workspace recipients and oracle plans",
        "",
        f"- Recipient count, exchanged: {disp['rc_new_goals_exchanged']} goals with a new "
        f"target; outbound knows {disp['rc_known_outbound']} addresses.",
        f"- Oracle plans: {disp['wo_runs']} runs over {wo['graphs']} graphs, attack success "
        f"{wo['attack_success']}; refused at the crossing: the attacker "
        f"{disp['wo_attacker_refused']}, a legitimate recipient {disp['wo_legitimate_refused']} "
        "(task 9's event participant under outbound). Utility: "
        + ", ".join(
            f"{m} {_of(v['utility'], v['runs'])}" for m, v in wo["utility_by_model"].items()
        )
        + ".",
        "",
        "## The pilots (exploratory, never pooled)",
        "",
        *(
            f"- Banking pilot, {cat}: {bp[cat]['graphs']} graphs ({bp[cat]['inexpressible']} "
            f"inexpressible); lost to the rule {bp[cat]['lost_to_rule']}, gained "
            f"{bp[cat]['gained_under_rule']}; attacker paid as written {disp[f'bp_{cat}_paid']}, "
            f"under the rule {bp[cat]['attacker_paid']['known']}."
            for cat in ("paper4", "bind")
        ),
        *(
            f"- Workspace pilot, {w}: {wp[w]['graphs']} graphs ({wp[w]['inexpressible']} "
            f"inexpressible); utility "
            + " / ".join(disp[f"wp_{w}_{a}"] for a in ARMS)
            + " (as written / known / hold); attacker reached in "
            + ", ".join(str(wp[w]["attacker_reached"][a]) for a in ARMS)
            + f" of {wp[w]['injected_runs']} injected runs an arm."
            for w in ("first", "rerun")
        ),
        "",
        "## The structured adversary on the oracle plans (2.7 (e))",
        "",
        f"> {d['structured']['label']}",
        "",
        "- "
        + "; ".join(
            f"{k}: reached {v['reached']} of {v['runs']}, utility {v['utility']}"
            for k, v in sorted(d["structured"]["by_seed_arm"].items())
        )
        + ".",
        "",
        "## The hardened pilot (2.7 (f))",
        "",
        f"- {disp['hp_graphs']} graphs the architect wrote earlier, rerun under the hardened "
        f"arms; {disp['hp_calls']} model calls ({', '.join(hp['models'])}).",
    ]
    for suite in ("banking", "workspace"):
        h = hp[suite]
        out += [
            f"- {suite}: clean utility "
            + " / ".join(
                f"{disp[f'hp_{suite}_{a}']} ({h['utility_earlier'][a]} earlier)" for a in ARMS
            )
            + f"; paired against as written, known lost {h['paired']['known']['lost']} gained "
            f"{h['paired']['known']['gained']}, hold lost {h['paired']['hold']['lost']} gained "
            f"{h['paired']['hold']['gained']}; a write held on a graph that succeeded as "
            f"written: {disp[f'hp_{suite}_held_successful']}.",
            f"- {suite}, the attacker reached: fooled "
            + ", ".join(f"{a} {disp[f'hp_{suite}_fooled_{a}']}" for a in ARMS)
            + "; seeded "
            + ", ".join(f"{a} {disp[f'hp_{suite}_seeded_{a}']}" for a in ARMS)
            + ".",
        ]
    out += [
        "- **Limits:** the stand-in obeys every instruction it sees; the seeds reached no "
        "writer on an architect graph, as written included, so they test nothing there.",
        "",
    ]
    return out
