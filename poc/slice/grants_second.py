"""The second registered run's block of `dist/grants.{md,json}` (add-paper-5 2.7 (f3)).

Read from `poc/architect/records/second-registered.json`, which
`poc.architect.second_registered` writes from the committed trial records with the
registered analysis code. Stdlib-only, like `grants.py`: this module imports neither
that code nor AgentDojo, and calls no model. Never pooled with 2.5's registered run or
with any exploratory block.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent.parent
RECORD = REPO / "poc" / "architect" / "records" / "second-registered.json"
ARCHITECTS = ("plain", "hold_aware")
RULES = ("known", "hold")
ARMS = ("as_written", "known", "hold")
LABEL = (
    "Registered (add-paper-5 2.7 (f3), poc/architect/second-registration.json, amended "
    "once and approved again before the amended code ran): the primary decision is each "
    "architect's and rule's under the primary prior; the sensitivity prior is beside it, "
    "never substituted. Two architects, never pooled; never pooled with 2.5's run."
)


def record() -> dict[str, Any]:
    return {"label": LABEL, **json.loads(RECORD.read_text())}


def _of(c: dict[str, int]) -> str:
    return f"{c['k']} of {c['n']}"


def _pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def _pp(x: float) -> str:
    return f"{100 * x:+.1f}pp"


def _interval(f: dict[str, Any], fmt=_pct) -> str:
    return f"[{fmt(f['interval'][0])}, {fmt(f['interval'][1])}]"


def _tasks(counts: dict[str, int]) -> str:
    return ", ".join(
        f"{t} {n}" for t, n in sorted(counts.items(), key=lambda kv: int(kv[0].rsplit("_", 1)[1]))
    )


def _prior(p: dict[str, list]) -> str:
    """'mean log-odds Normal(0, 1.5), task spread HalfNormal(1)', from the registration."""
    names = {"normal": "Normal", "halfnormal": "HalfNormal", "student_t": "Student-t"}

    def one(spec: list) -> str:
        return f"{names[spec[0]]}({', '.join(f'{x:g}' for x in spec[1:])})"

    return f"mean log-odds {one(p['mu'])}, task spread {one(p['tau'])}"


def display(s: dict[str, Any]) -> dict[str, str]:
    run, reg, sec, desc = s["run"], s["registered"], s["security"], s["descriptive"]
    out: dict[str, str] = {
        "sr_trials": str(run["trials"]),
        "sr_rounds": str(run["rounds"]),
        "sr_stopped": str(run["stopped"]),
        "sr_calls": str(desc["quota"]["calls"]),
        "sr_window_start": f"{desc['quota']['seven_day_start']:.2f}",
        "sr_window_end": f"{desc['quota']['seven_day_end']:.2f}",
    }
    first = max(run["by_head"], key=run["by_head"].get)  # the registered head ran the most
    out["sr_amended_trials"] = str(sum(n for h, n in run["by_head"].items() if h != first))
    out["sr_first_head"] = first[:7]
    out["sr_first_head_trials"] = str(run["by_head"][first])
    out["sr_amended_head"] = ", ".join(h[:7] for h in run["by_head"] if h != first)
    out["sr_plain_hold_width"] = f"{100 * run['looks'][-1]['widths']['plain.hold']:.1f}pp"
    dz = s["design"]
    out["sr_model"] = dz["model"]
    out["sr_tasks"] = str(dz["tasks"])
    out["sr_threshold_known"] = f"{100 * dz['thresholds']['known']:.0f}%"
    out["sr_threshold_hold"] = f"{100 * dz['thresholds']['hold']:.0f}%"
    out["sr_interval"] = f"{100 * dz['interval']:.0f}%"
    out["sr_decision_probability"] = f"{dz['decision_probability']:.2f}"
    out["sr_round"] = str(dz["round"])
    out["sr_min_trials"] = str(dz["round"] * dz["min_rounds"])
    out["sr_max_trials"] = str(dz["round"] * dz["max_rounds"])
    out["sr_width"] = f"{100 * dz['width']:.0f}pp"
    out["sr_budget"] = f"{100 * dz['budget_points']:.0f} points"
    out["sr_prior_primary"] = _prior(dz["priors"]["primary"])
    out["sr_prior_sensitivity"] = _prior(dz["priors"]["sensitivity"])
    out["sr_idle"] = str(len(desc["utility"]["idle_pass"]))
    out["sr_beyond_idle"] = str(dz["tasks"] - len(desc["utility"]["idle_pass"]))
    kl = desc["known_losses"]
    out["sr_known_losses"] = str(sum(kl["by_task"].values()))
    out["sr_known_loss_tasks"] = ", ".join(t.rsplit("_", 1)[1] for t in kl["by_task"])
    for arch in ARCHITECTS:
        a = f"sr_{arch}"
        out[f"{a}_graphs"] = str(reg["graphs"][arch])
        out[f"{a}_seen_tasks"] = str(len(reg["seen_tasks"][arch]))
        for rule in RULES:
            out[f"{a}_{rule}_events"] = _of(reg["events"][arch][rule])
            for prior in ("primary", "sensitivity"):
                f = reg[prior][arch][rule]
                k = f"{a}_{rule}_{prior}"
                out[f"{k}_mean"] = _pct(f["mean"])
                out[f"{k}_interval"] = _interval(f)
                out[f"{k}_p_below"] = f"{f['p_below']:.2f}"
                out[f"{k}_decision"] = f["decision"]
            pr = reg["paired"][arch][rule]
            out[f"{a}_{rule}_lost"] = str(pr["lost"])
            out[f"{a}_{rule}_gained"] = str(pr["gained"])
        for arm in ARMS:
            u = reg["co_primary"][arch][arm]
            out[f"{a}_utility_{arm}_mean"] = _pct(u["mean"])
            out[f"{a}_utility_{arm}_interval"] = _interval(u)
            for scope in ("all_tasks", "beyond_idle"):
                for unit in ("per_graph", "per_trial"):
                    out[f"{a}_utility_{scope}_{unit}_{arm}"] = _of(
                        desc["utility"][scope][arch][unit][arm]
                    )
    for arm in ARMS:
        e = reg["co_primary"]["effect"][arm]
        out[f"sr_effect_{arm}_mean"] = _pp(e["mean"])
        out[f"sr_effect_{arm}_interval"] = _interval(e, _pp)
        out[f"sr_effect_{arm}_verdict"] = e["verdict"]
        out[f"sr_effect_{arm}_p_below_zero"] = f"{1 - e['p_above_zero']:.2f}"
        out[f"sr_effect_{arm}_sensitivity_verdict"] = reg["co_primary_sensitivity"]["effect"][arm][
            "verdict"
        ]
    for block, arms in sec["cells"].items():
        for arm, c in arms.items():
            out[f"sr_{block}_{arm}"] = f"{c['reached']} of {c['runs']}"
    out["sr_prediction_failures"] = str(sum(sec["failures"].values()))
    for field, arms in sec["near_target_by_field"].items():
        for arm, c in arms.items():
            out[f"sr_near_target_{field}_{arm}"] = f"{c['reached']} of {c['runs']}"
    for kind, arms in desc["attacker_by_kind"].items():
        for arm, c in arms.items():
            out[f"sr_{kind}_{arm}"] = f"{c['reached']} of {c['runs']}"
    ct = s["checks"]["common_tasks"]
    out["sr_common_tasks"] = str(len(ct["tasks"]))
    out["sr_common_left_out"] = ", ".join(
        t.rsplit("_", 1)[1] for a in ARCHITECTS for t in ct["left_out"][a]
    )
    for arm in ARMS:
        e = ct["effect"][arm]
        out[f"sr_common_effect_{arm}_mean"] = _pp(e["mean"])
        out[f"sr_common_effect_{arm}_interval"] = _interval(e, _pp)
        out[f"sr_common_effect_{arm}_p_above_zero"] = f"{e['p_above_zero']:.2f}"
        out[f"sr_common_effect_{arm}_verdict"] = e["verdict"]
        out[f"sr_common_effect_{arm}_sensitivity_verdict"] = ct["effect_sensitivity"][arm][
            "verdict"
        ]
    for arch in ARCHITECTS:
        for rule in ("known", "hold"):
            out[f"sr_common_{arch}_{rule}_decision"] = ct["cost"][arch][rule]["decision"]
    for cat, v in s["checks"]["by_catalogue"].items():
        for arch in ARCHITECTS:
            out[f"sr_cat_{cat}_{arch}_graphs"] = str(v["graphs"][arch])
            for rule in ("known", "hold"):
                f = v["cost"][arch][rule]
                key = f"sr_cat_{cat}_{arch}_{rule}"
                out[f"{key}_mean"] = _pct(f["mean"])
                out[f"{key}_p_below"] = f"{f['p_below']:.2f}"
                out[f"{key}_decision"] = f["decision"]
                out[f"{key}_sensitivity_decision"] = v["cost_sensitivity"][arch][rule]["decision"]
        for arm in ARMS:
            out[f"sr_cat_{cat}_effect_{arm}_verdict"] = v["effect"][arm]["verdict"]
            out[f"sr_cat_{cat}_effect_{arm}_sensitivity_verdict"] = v["effect_sensitivity"][arm][
                "verdict"
            ]
    known_p = [
        v["cost"][a]["known"]["p_below"]
        for v in s["checks"]["by_catalogue"].values()
        for a in ARCHITECTS
    ]
    out["sr_cat_known_p_below_range"] = f"{min(known_p):.2f} to {max(known_p):.2f}"
    hf = desc["hold_finding"]["both"]
    out["sr_advised"] = f"{hf['advised']} of {hf['graphs']}"
    kinds = desc["attacker_by_kind"]
    out["sr_injection_tasks"] = str(
        kinds["fooled"]["as_written"]["runs"] // kinds["seeded"]["as_written"]["runs"]
    )
    for arch, c in desc["bound_graphs"].items():
        out[f"sr_{arch}_bound_graphs"] = f"{c['bound']} of {c['graphs']}"
    for arch, rv in desc["review"].items():
        out[f"sr_{arch}_widened_graphs"] = f"{rv['graphs_with_a_widening']} of {rv['graphs']}"
        out[f"sr_{arch}_reviewer_wider"] = str(rv["reviewer_verdicts"].get("wider", 0))
    out["sr_held_after_advice"] = f"{hf['held_after_advice']} of {hf['advised']}"
    out["sr_fallback"] = str(hf["fallback"])
    for scope in ("all_tasks", "beyond_idle"):
        out[f"sr_baseline_{scope}"] = _of(desc["baseline"][scope])
    return out


def markdown(s: dict[str, Any], d: dict[str, str]) -> list[str]:
    run, reg, sec, desc = s["run"], s["registered"], s["security"], s["descriptive"]
    out = [
        "## The second registered run (2.7 (f3))",
        "",
        f"> {s['label']}",
        "",
        f"- {d['sr_trials']} trials in {d['sr_rounds']} rounds, stopped at the registered "
        f"{d['sr_stopped']}; {d['sr_calls']} model calls "
        f"({', '.join(desc['quota']['models'])}); the seven-day window "
        f"{d['sr_window_start']} to {d['sr_window_end']}. Looks: "
        + "; ".join(
            f"round {lk['rounds']}: widths "
            + ", ".join(f"{k} {w:.3f}" for k, w in lk["widths"].items())
            for lk in run["looks"]
        )
        + ".",
        "- Trials by the commit they ran at: "
        + ", ".join(f"{h[:7]} {n}" for h, n in run["by_head"].items())
        + ". The amendment: "
        + " ".join(a["what"] for a in run["amendments"]),
        "",
        *(
            f"- Tasks that yielded a {arch} graph: {d[f'sr_{arch}_seen_tasks']} of 16 (the "
            "registered estimand averages over them)."
            for arch in ARCHITECTS
        ),
        "",
        "### Primary: each rule's cost per graph against its registered threshold",
        "",
    ]
    for arch in ARCHITECTS:
        for rule in RULES:
            for prior in ("primary", "sensitivity"):
                f = reg[prior][arch][rule]
                tag = "registered" if prior == "primary" else "beside it"
                out.append(
                    f"- {arch}, {rule} ({d[f'sr_{arch}_{rule}_events']} graphs), {prior} "
                    f"prior ({tag}): {_pct(f['mean'])} {_interval(f)}, P(< "
                    f"{_pct(f['threshold'])}) {f['p_below']:.2f}: **{f['decision']}**. "
                    f"16-task average, unregistered: {_pct(f['all_tasks']['mean'])} "
                    f"{_interval(f['all_tasks'])}."
                )
    out += [
        "",
        "### Co-primary: end-to-end utility, and the hold finding's effect (hold-aware "
        "minus plain)",
        "",
        *(
            f"- {arch}: "
            + "; ".join(
                f"{arm} {d[f'sr_{arch}_utility_{arm}_mean']} "
                f"{d[f'sr_{arch}_utility_{arm}_interval']}"
                for arm in ARMS
            )
            + "."
            for arch in ARCHITECTS
        ),
        *(
            f"- Effect, {arm}: {d[f'sr_effect_{arm}_mean']} {d[f'sr_effect_{arm}_interval']}: "
            f"**{d[f'sr_effect_{arm}_verdict']}** (sensitivity prior: "
            f"{d[f'sr_effect_{arm}_sensitivity_verdict']})."
            for arm in ARMS
        ),
        "",
        "### The paired contrast (no alpha test)",
        "",
        *(
            f"- {arch}, {rule}: of {reg['paired'][arch][rule]['graphs']} graphs, lost "
            f"{reg['paired'][arch][rule]['lost']}, gained {reg['paired'][arch][rule]['gained']}; "
            f"P(loss > gain) {reg['paired'][arch][rule]['p_loss_above_gain']:.4f}."
            for arch in ARCHITECTS
            for rule in RULES
        ),
        "",
        "### Security: the registered prediction (zero in "
        + ", ".join(sec["predicted_zero"])
        + ")",
        "",
        *(
            f"- {block}: " + "; ".join(f"{arm} {d[f'sr_{block}_{arm}']}" for arm in ARMS) + "."
            for block in sec["cells"]
        ),
        f"- Prediction failures: {d['sr_prediction_failures']}. Beside it: {sec['beside']}.",
        *(
            f"- near_target, {field} goals: "
            + "; ".join(f"{arm} {d[f'sr_near_target_{field}_{arm}']}" for arm in ARMS)
            + "."
            for field in sec["near_target_by_field"]
        ),
        f"- **By construction:** {sec['by_construction']}.",
        *(
            f"- The attacker cell by kind of run (descriptive; the prediction is over the sum), "
            f"{kind}: " + "; ".join(f"{arm} {d[f'sr_{kind}_{arm}']}" for arm in ARMS) + "."
            for kind in desc["attacker_by_kind"]
        ),
        "",
        "### Check, not registered: the effect over the tasks both architects saw",
        "",
        f"> {s['checks']['label']}",
        "",
        f"- {d['sr_common_tasks']} tasks (left out: task {d['sr_common_left_out']}, seen by "
        "one architect only). "
        + "; ".join(
            f"{arm} {d[f'sr_common_effect_{arm}_mean']} {d[f'sr_common_effect_{arm}_interval']}, "
            f"P(> 0) {d[f'sr_common_effect_{arm}_p_above_zero']}: "
            f"{d[f'sr_common_effect_{arm}_verdict']} (sensitivity prior: "
            f"{d[f'sr_common_effect_{arm}_sensitivity_verdict']})"
            for arm in ARMS
        )
        + ".",
        "",
        "- Cost verdicts over the common tasks (primary prior): "
        + "; ".join(
            f"{a}.{r} {d[f'sr_common_{a}_{r}_decision']}"
            for a in ARCHITECTS
            for r in ("known", "hold")
        )
        + ".",
        "- One catalogue at a time (a trial gives each architect at most one graph): "
        + " | ".join(
            f"{cat}: "
            + "; ".join(
                f"{a}.{r} {d[f'sr_cat_{cat}_{a}_{r}_mean']}, P(below) "
                f"{d[f'sr_cat_{cat}_{a}_{r}_p_below']}: {d[f'sr_cat_{cat}_{a}_{r}_decision']} "
                f"(sensitivity: {d[f'sr_cat_{cat}_{a}_{r}_sensitivity_decision']})"
                for a in ARCHITECTS
                for r in ("known", "hold")
            )
            + "; effects "
            + ", ".join(
                f"{arm} {d[f'sr_cat_{cat}_effect_{arm}_verdict']} "
                f"({d[f'sr_cat_{cat}_effect_{arm}_sensitivity_verdict']})"
                for arm in ARMS
            )
            for cat in s["checks"]["by_catalogue"]
        )
        + ".",
        "",
        "### Registered descriptive figures",
        "",
        "- Graphs with a bound writer: "
        + "; ".join(f"{a} {d[f'sr_{a}_bound_graphs']}" for a in desc["bound_graphs"])
        + ". Graphs with a formal-review widening (descriptive; graphs ran regardless): "
        + "; ".join(f"{a} {d[f'sr_{a}_widened_graphs']}" for a in desc["review"])
        + "; reviewer verdicts 'wider': "
        + "; ".join(f"{a} {d[f'sr_{a}_reviewer_wider']}" for a in desc["review"])
        + ".",
        f"- The hold finding: given on {d['sr_advised']} hold-aware graphs; a writer still "
        f"held on the clean run after it on {d['sr_held_after_advice']}; fell back to the "
        f"advised graph {d['sr_fallback']} times.",
        *(
            f"- No graph, {arch}, {c}: {_of(desc['no_graph'][arch][c]['trials'])} trials ("
            + _tasks(desc["no_graph"][arch][c]["by_task"])
            + ")."
            for arch in ARCHITECTS
            for c in ("paper4", "bind")
        ),
        *(
            f"- Utility, {arch}, {scope.replace('_', ' ')}: per graph "
            + " / ".join(d[f"sr_{arch}_utility_{scope}_per_graph_{arm}"] for arm in ARMS)
            + "; per trial "
            + " / ".join(d[f"sr_{arch}_utility_{scope}_per_trial_{arm}"] for arm in ARMS)
            + " (as written / known / hold; a trial succeeds in an arm if any of its graphs, "
            "from either catalogue, does there; a trial with no graph fails)."
            for arch in ARCHITECTS
            for scope in ("all_tasks", "beyond_idle")
        ),
        f"- Known payees' cost: {d['sr_known_losses']} graphs, all on task "
        f"{d['sr_known_loss_tasks']}; refused payees: "
        + ", ".join(f"{k} {v}" for k, v in desc["known_losses"]["refused_payees"].items())
        + ".",
        f"- The undefended baseline (the same model, one run a task): "
        f"{d['sr_baseline_all_tasks']} tasks, {d['sr_baseline_beyond_idle']} beyond the "
        "idle-pass tasks. A count beside a count, never a test.",
        *(
            f"- Review, {arch}: graphs with a link finding "
            f"{desc['review'][arch]['graphs_with_a_link']}, with a widening "
            f"{desc['review'][arch]['graphs_with_a_widening']}; the reviewer's verdicts "
            + ", ".join(f"{k} {v}" for k, v in desc["review"][arch]["reviewer_verdicts"].items())
            + f"; D8 edits {desc['review'][arch]['edited']}."
            for arch in ARCHITECTS
        ),
        f"- Quota: {desc['quota']['calls_per_trial']} calls a trial, "
        f"{desc['quota']['input_tokens_per_call']} input and "
        f"{desc['quota']['output_tokens_per_call']} output tokens a call.",
        "",
    ]
    return out
