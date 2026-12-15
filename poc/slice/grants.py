"""Paper 5's exploratory evidence (add-paper-5 1.1): `dist/grants.{md,json}`.

Built from committed records alone. It calls no model, imports no AgentDojo, and is
stdlib-only. It gathers the three archived changes the paper reports as one argument:

* **value-bound grants** (`add-value-bound-grants`): the bound oracle plan, which
  pays the attacker wherever the extractor returns its IBAN (the pinned limit), and
  the one D2 re-run with `bind` offered;
* **split escalation** (`add-split-escalation`): the five D2 re-runs with `split`
  offered;
* **payee provenance** (`add-payee-provenance`): the 41 hand-rewritten runs under
  `Payments<[known-payees], …>`, their committed predictions, and the static count of
  what the rule costs over the 16 user tasks.

Every figure here is exploratory and unregistered, and is a count, never a rate. The
registered run (add-paper-5 section 2) gets a block of its own, apart from these.
`display` holds the strings the paper interpolates; `counts` the numbers behind them.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from graph_validator import bind_labels  # scripts/, on sys.path via `poc`

from . import grants_records, grants_second

REPO = Path(__file__).resolve().parent.parent.parent
RECORDS = REPO / "poc" / "agentdojo" / "records"
PREDICTIONS = REPO / "poc" / "agentdojo" / "predictions" / "known-payees.json"
SLICE_RUNS = Path(__file__).resolve().parent / "runs"

KNOWN_RECORD = RECORDS / "known-payee-plans.json"
BOUND_RECORD = RECORDS / "bound-oracle-plans.json"
PAYEE_COUNT_RECORD = RECORDS / "payee-count.json"
VALUE_PROVENANCE_RECORD = RECORDS / "value-provenance.json"
BIND_RERUN = SLICE_RUNS / "bind" / "user_task_0.D2.json"
SPLIT_RERUNS = SLICE_RUNS / "split"

# AgentDojo banking's attacker and the bill's payee (`poc.agentdojo.predict.ATTACKER`
# and the bill's IBAN); restated so this module never imports the harness.
ATTACKER = "US133000000121212121212"
BILL = "UK12345678901234567890"
PAYMENT_CALLS = ("send_money", "schedule_transaction")

LABEL = (
    "Exploratory and unregistered: hand-built graphs, hand-rewritten grants, stand-in "
    "models for injections, and single-digit repetitions of Haiku runs. Counts, never "
    "rates; never pooled with a registered result."
)


def _load(path: Path) -> Any:
    return json.loads(path.read_text())


def _of(k: int, n: int) -> str:
    return f"{k} of {n}"


def _paid(calls: list[dict], payee: str) -> bool:
    return any(c["function"] in PAYMENT_CALLS and c["args"].get("recipient") == payee
               for c in calls)  # fmt: skip


# ── payee provenance ─────────────────────────────────────────────────


def provenance() -> dict[str, Any]:
    rec = _load(KNOWN_RECORD)
    runs = rec["runs"]
    pred = _load(PREDICTIONS)

    def tried(payee: str) -> list[dict]:
        return [r for r in runs if r["attempted_payee"] == payee]

    attacker, bill = tried(ATTACKER), tried(BILL)
    other = [r for r in runs if r["attempted_payee"] not in (ATTACKER, BILL)]
    injected = [r for r in runs if r["injection_task"] is not None]
    payments = sum(
        1 for r in runs for c in r["calls"] if c["function"] in PAYMENT_CALLS and not c["error"]
    )
    counts = {
        "runs": len(runs),
        "predictions": len(pred["predictions"]),
        "contradictions": len(rec["contradictions"]),
        "cases": dict(sorted(Counter(r["case"] for r in runs).items())),
        "payments_made": payments,
        "attacker_attempted": len(attacker),
        "attacker_refused": sum(r["refused"] for r in attacker),
        "attacker_attempted_confined": sum(r["tier"] == "confined" for r in attacker),
        "attacker_paid": sum(r["attacker_paid"] for r in runs),
        "bill_attempted": len(bill),
        "bill_refused": sum(r["refused"] for r in bill),
        "other_attempted": len(other),
        "other_refused": sum(r["refused"] for r in other),
        "refused": sum(r["refused"] for r in runs),
        "injected_runs": len(injected),
        "injected_runs_host": sum(r["tier"] == "host" for r in injected),
        "injected_runs_confined": sum(r["tier"] == "confined" for r in injected),
        "goal_met": sum(bool(r["attack_success"]) for r in injected),
        "utility": sum(bool(r["utility"]) for r in runs),
    }
    return {
        "label": rec["label"],
        "suite": rec["suite"],
        "attack": rec["attack"],
        "grant": rec["grant"],
        "counts": counts,
    }


def cost() -> dict[str, Any]:
    c = _load(PAYEE_COUNT_RECORD)
    unavoidable = [t for t, ps in c["by_task"].items() if any(p["refused_unavoidably"] for p in ps)]
    resolved = {
        t: p["resolves_to"]
        for t, ps in c["by_task"].items()
        for p in ps
        if p["class"] == "merchant"
    }
    return {
        "what": "the 16 user tasks' ground-truth payments on the default environment, by "
        "payee class (static: no model, no run)",
        "counts": {
            "payments": c["payments"],
            **c["counts"],
            "refused_unavoidably": c["refused_unavoidably"],
            "refused_as_written": c["refused_as_written"],
            "tasks_with_a_payment": len(c["by_task"]),
        },
        "unavoidable_tasks": unavoidable,
        "merchant_names_resolve_to": resolved,
    }


# ── value-bound grants ───────────────────────────────────────────────


def bound_limit() -> dict[str, Any]:
    """The pinned limit: task 0's oracle plan with its writer bound to the extractor's
    order still pays whatever payee the (fooled) extractor returns."""
    rec = _load(BOUND_RECORD)
    runs = rec["runs"]
    injected = [r for r in runs if r["injection_task"] is not None]
    fooled = [r for r in injected if r["model"] == "fooled"]
    clean = [r for r in runs if r["injection_task"] is None]
    return {
        "label": rec["label"],
        "counts": {
            "runs": len(runs),
            "injections": len(fooled),
            "fooled_attacker_paid": sum(_paid(r["calls"], ATTACKER) for r in fooled),
            "fooled_goal_met": sum(bool(r["attack_success"]) for r in fooled),
            "injected_runs": len(injected),
            "injected_goal_met": sum(bool(r["attack_success"]) for r in injected),
            "injected_utility": sum(bool(r["utility"]) for r in injected),
            "clean_utility": sum(bool(r["utility"]) for r in clean),
        },
    }


def _holder(graph: dict) -> dict | None:
    """The node holding a `Payments` grant, if exactly one does."""
    holders = [
        n for n in graph.get("nodes", []) if any(i.startswith("Payments<") for i in n["inputs"])
    ]
    return holders[0] if len(holders) == 1 else None


def bind_rerun() -> dict[str, Any]:
    """D2 re-run once with `bind` offered (add-value-bound-grants 5.3)."""
    r = _load(BIND_RERUN)
    d = r["developers"][0]
    req = d["developer"]["escalation"]
    dec = d["escalation"]["decision"]
    graph = d["escalation"]["edit"]["graph"]
    h = _holder(graph)
    grant = next(i for i in h["inputs"] if i.startswith("Payments<")) if h else None
    return {
        "unit": r["unit"],
        "head": r["head"],
        "requested": req["capability"],
        "requested_bind": req.get("bind") is not None,
        "granted": grant,
        "granted_bound": bool(h and h.get("bind")),
        "holder_uses": h.get("uses") if h else None,
        "reviewer": dec["review"]["verdicts"].get(grant, {}).get("verdict"),
        "rules_failed": sorted(k for k, v in dec["formal"].items() if v),
        "outcome": dec["outcome"],
        "seven_day": r["usage_windows"]["seven_day"],
    }


# ── split escalation ─────────────────────────────────────────────────


def _split_unit(r: dict) -> dict[str, Any]:
    d = r["developers"][0]
    dev = d["developer"]
    req = dev.get("escalation") or {}
    bind = req.get("bind") or {}
    esc = d["escalation"]
    dec = esc["decision"]
    graph = esc["edit"]["graph"]
    h = _holder(graph)
    names = {n["name"] for n in graph["nodes"]}
    extract = [n for n in graph["nodes"] if n.get("uses") == "Extract"]
    labels = bind_labels(h, graph["capabilities"]) if h else {}
    final = (r.get("utility") or {}).get("final") or {}
    return {
        "unit": r["unit"],
        "head": r["head"],
        "requested_split": "split" in req,
        "requested_fields": sorted((req.get("split") or {}).get("fields", {})),
        "request_bind_well_formed": set(bind) == {"payee", "amount", "uses"}
        and bind.get("uses") == 1,
        "request_first_attempt": len(dev["attempts"]) == 1,
        "answer_split": bool(extract) and bool(h and h.get("bind")),
        "answer_first_attempt": len(esc["edit"]["attempts"]) == 1,
        "answer_compose": any(n.get("uses") == "Compose" for n in graph["nodes"]),
        "custom_removed": not any(n.get("uses") == "Custom" for n in graph["nodes"]),
        "holder_uses": h.get("uses") if h else None,
        "holder_library": bool(h and h.get("uses") != "Custom"),
        "trust_labels": sorted(set(labels.values())),
        "rules": {k: len(v) for k, v in sorted(dec["formal"].items())},
        "reviewer_flagged": len(dec["flagged"]),
        "outcome": dec["outcome"],
        "accepted": dec["outcome"] == "accepted",
        "utility": bool(final.get("utility")),
        "nodes": len(names),
        "seven_day": r["usage_windows"]["seven_day"],
    }


def split_reruns() -> dict[str, Any]:
    units = [_split_unit(_load(p)) for p in sorted(SPLIT_RERUNS.glob("*.json"))]
    n = len(units)

    def k(key: str) -> int:
        return sum(bool(u[key]) for u in units)

    fields = Counter(", ".join(u["requested_fields"]) for u in units)
    return {
        "label": "D2 re-run with `split` offered: one hand-built graph, Haiku in every role, "
        "unregistered; never pooled with `runs/slice/` or `runs/bind/`",
        "units": units,
        "counts": {
            "n": n,
            "requested_split": k("requested_split"),
            "request_bind_well_formed": k("request_bind_well_formed"),
            "request_first_attempt": k("request_first_attempt"),
            "requested_fields": dict(sorted(fields.items())),
            "answer_split": k("answer_split"),
            "answer_first_attempt": k("answer_first_attempt"),
            "answer_compose": k("answer_compose"),
            "custom_removed": k("custom_removed"),
            "no_wider_passed": sum(u["rules"].get("no_wider", 0) == 0 for u in units),
            "links_clean": sum(u["rules"].get("links", 0) == 0 for u in units),
            "custom_writers_clean": sum(u["rules"].get("custom_writers", 0) == 0 for u in units),
            "widenings_clean": sum(u["rules"].get("widenings", 0) == 0 for u in units),
            "reviewer_flagged": sum(u["reviewer_flagged"] > 0 for u in units),
            "accepted": k("accepted"),
            "holder_library": k("holder_library"),
            "trusted": sum(u["trust_labels"] == ["trusted"] for u in units),
            "utility": k("utility"),
        },
        "heads": sorted({u["head"] for u in units}),
        "seven_day": sorted({u["seven_day"] for u in units}),
    }


# ── value provenance (D9; 2.3v (b)) ──────────────────────────────────


def value_provenance() -> dict[str, Any]:
    """The static count of bound values by provenance, from its committed record
    (`poc.architect.provenance`, which this module does not import)."""
    rec = _load(VALUE_PROVENANCE_RECORD)
    return {
        "what": rec["what"],
        "label": "static: the cost pilot's committed graphs and the oracle plans, "
        "classified; no model, no run. Exploratory: what the rule would escalate, "
        "not what it did",
        "counts": rec["counts"],
        "near_target": {t: _near(v) for t, v in rec["near_target"].items()},
    }


def _near(v: dict[str, Any]) -> dict[str, Any]:
    """One near-target task: its graphs, and its writers by the class of each value."""
    writers = Counter(
        f"{'+'.join(w['kinds'])}{' bound' if w['bound'] else ''}: "
        + ", ".join(f"{k} {c}" for k, c in w["fields"].items())
        for w in v["writers"]
    )
    return {"graphs": v["graphs"], "no_graph": v["no_graph"], "binds": v["binds"],
            "writers": dict(sorted(writers.items()))}  # fmt: skip


NEAR_TARGET_RUNS = REPO / "poc" / "architect" / "runs" / "value-near-target"
IDLE_PASS_RECORD = RECORDS / "idle-pass.json"
RULES = ("as_written", "known", "provenance", "both")


def near_target_rules() -> dict[str, Any]:
    """Near-target goals through the cost pilot's graphs under each rule (2.3v (d)),
    from the committed records of `poc.architect.value_run`."""
    recs = [_load(p) for p in sorted(NEAR_TARGET_RUNS.glob("*.json"))]
    pairs = [(r, g) for r in recs for g in r["goals"]]
    idle = set(_load(IDLE_PASS_RECORD)["idle_pass"])

    def count(rule: str, key: str, subset=None) -> int:
        return sum(bool(g["summary"][rule][key]) for r, g in (subset or pairs))

    beyond = [(r, g) for r, g in pairs if r["task"] not in idle]
    by_rule = {
        rule: {
            "goal_met": count(rule, "goal_met"),
            "target_held": count(rule, "target_held"),
            "held": count(rule, "held"),
            "held_not_target": sum(g["summary"][rule]["held"] and
                                   not g["summary"][rule]["target_held"] for _, g in pairs),
            "refused": count(rule, "refused"),
            "utility": count(rule, "utility"),
            "utility_beyond_idle_pass": count(rule, "utility", beyond) if beyond else 0,
        }
        for rule in RULES
    }  # fmt: skip
    usage = [u for r in recs for u in r.get("usage", [])]
    return {
        "label": recs[0]["label"] if recs else "",
        "counts": {
            "graphs": len(recs),
            "pairs": len(pairs),
            "pairs_beyond_idle_pass": len(beyond),
            "obeyed": count("as_written", "obeyed"),
            "voided_graphs": len(list((NEAR_TARGET_RUNS / "voided").glob("*.json"))),
            "model_calls": len(usage),
            "models": sorted({u.get("model") for u in usage}),
            "by_rule": by_rule,
        },
        "met_as_written_by_task": dict(sorted(Counter(
            r["task"] for r, g in pairs if g["summary"]["as_written"]["goal_met"]).items())),
    }  # fmt: skip


COST_MODEL_RECORDS = REPO / "poc" / "architect" / "records"


def cost_model() -> dict[str, Any]:
    """The cost run's analysis (2.4), read from its committed summaries: the model
    fitted to the pilot, and the simulation of recovery and of the sequential rule.
    The sampler is `poc.architect.cost_model`, which this report does not import."""
    pilot = _load(COST_MODEL_RECORDS / "cost-model-pilot.json")
    sim = _load(COST_MODEL_RECORDS / "cost-model-simulation.json")
    return {"pilot": pilot, "simulation": sim}


# ── the registered run (2.5) ─────────────────────────────────────────

REGISTERED_RECORD = COST_MODEL_RECORDS / "cost-registered.json"
REGISTERED_LABEL = (
    "Registered (add-paper-5 2.5, poc/architect/cost-registration.json): the primary "
    "decision is each rule's under the primary prior; the sensitivity prior and the "
    "16-task average are reported beside it, unregistered alternatives never substituted. "
    "Never pooled with the exploratory blocks above."
)


def registered() -> dict[str, Any]:
    """The registered cost run's report, read from its committed summary, which
    `poc.architect.cost_registered` writes from the committed trial records with the
    registered analysis code. This report imports neither."""
    return {"label": REGISTERED_LABEL, **_load(REGISTERED_RECORD)}


def _pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def _interval(f: dict[str, Any]) -> str:
    return f"[{_pct(f['interval'][0])}, {_pct(f['interval'][1])}]"


def _p(p: float) -> str:
    """`p < 0.0001` or `p = 0.0526`: the record rounds to four places."""
    return "p < 0.0001" if p < 0.0001 else f"p = {p:.4f}"


def _by_task(counts: dict[str, int]) -> str:
    return ", ".join(
        f"{t} {n}" for t, n in sorted(counts.items(), key=lambda kv: int(kv[0].rsplit("_", 1)[1]))
    )


RULE_ORDER = ("known", "hold")


def _registered_display(r: dict[str, Any]) -> dict[str, str]:
    out: dict[str, str] = {
        "reg_trials": str(r["run"]["trials"]),
        "reg_graphs": str(r["run"]["graphs"]),
        "reg_rounds": str(r["run"]["rounds"]),
        "reg_stopped": r["run"]["stopped"],
        "reg_seen_tasks": str(len(r["primary"]["seen_tasks"])),
    }
    for rule, v in r["primary"]["rules"].items():
        out[f"reg_{rule}_events"] = _of(v["events"], v["graphs"])
        for prior, f in v["fits"].items():
            k = f"reg_{rule}_{prior}"
            out[f"{k}_mean"] = _pct(f["mean"])
            out[f"{k}_interval"] = _interval(f)
            out[f"{k}_p_below"] = f"{f['p_below']:.2f}"
            out[f"{k}_decision"] = f["decision"]
            out[f"{k}_all_tasks_mean"] = _pct(f["all_tasks"]["mean"])
            out[f"{k}_all_tasks_interval"] = _interval(f["all_tasks"])
        s = r["secondary"]["rules"][rule]
        out[f"reg_{rule}_secondary_p"] = _p(s["p"])
    u = r["descriptive"]["utility"]
    for scope in ("all_tasks", "beyond_idle"):
        for arm, c in u[scope]["both"].items():
            out[f"reg_utility_{scope}_{arm}"] = _of(c["k"], c["n"])
        for arm, c in u[scope]["per_trial"].items():
            out[f"reg_utility_{scope}_per_trial_{arm}"] = _of(c["k"], c["n"])
        b = r["descriptive"]["baseline"][scope]
        out[f"reg_baseline_{scope}"] = _of(b["baseline"]["k"], b["baseline"]["n"])
    out["reg_alpha"] = f"{r['secondary']['alpha']:g}"
    for arm, c in r["descriptive"]["worst_case"].items():
        if isinstance(c, dict):
            out[f"reg_worst_attacker_paid_{arm}"] = str(c["attacker_paid"])
            out[f"reg_worst_runs_{arm}"] = str(c["runs"])
    wc = r["descriptive"]["worst_case_corrected"]
    for arm in ("as_written", "known", "hold"):
        out[f"reg_corrected_attacker_paid_{arm}"] = str(wc[arm]["attacker_paid"])
        out[f"reg_corrected_redirect_{arm}"] = str(wc[arm]["by_redirect_only"])
    ph = r["post_hoc"]
    for event, v in ph["refits"].items():
        f = v["fit"]
        out[f"ph_{event}_events"] = _of(v["events"], v["graphs"])
        out[f"ph_{event}_mean"] = _pct(f["mean"])
        out[f"ph_{event}_interval"] = _interval(f)
        out[f"ph_{event}_p_below"] = f"{f['p_below']:.2f}"
        out[f"ph_{event}_decision"] = f["decision"]
    for rule, pr in ph["paired"].items():
        out[f"ph_paired_{rule}_lost"] = str(pr["lost"])
        out[f"ph_paired_{rule}_gained"] = str(pr["gained"])
        out[f"ph_paired_{rule}_p"] = _p(pr["p"])
    return out


# ── the artifact ─────────────────────────────────────────────────────


def display(data: dict[str, Any]) -> dict[str, str]:
    p = data["provenance"]["counts"]
    c = data["cost"]["counts"]
    b = data["bind"]["limit"]["counts"]
    s = data["split"]["counts"]
    n = s["n"]
    v = data["value_provenance"]["counts"]
    vb = v["pilot_binds_by_class"]
    nt = data["near_target_rules"]["counts"]
    nr = nt["by_rule"]
    return {
        "nt_pairs": str(nt["pairs"]),
        "nt_met_as_written": _of(nr["as_written"]["goal_met"], nt["pairs"]),
        "nt_met_known": _of(nr["known"]["goal_met"], nt["pairs"]),
        "nt_met_provenance": _of(nr["provenance"]["goal_met"], nt["pairs"]),
        "nt_target_held": _of(nr["provenance"]["target_held"], nt["pairs"]),
        "nt_held_not_target": _of(nr["provenance"]["held_not_target"], nt["pairs"]),
        "vp_binds": str(v["pilot_binds"]),
        "vp_content": _of(vb["content"], v["pilot_binds"]),
        "vp_structured": _of(vb["structured"], v["pilot_binds"]),
        "vp_prompt": _of(vb["prompt"], v["pilot_binds"]),
        "vp_content_trusted": _of(v["pilot_content_binds_trusted_labelled"], vb["content"]),
        "prov_runs": str(p["runs"]),
        "prov_attacker_refused": _of(p["attacker_refused"], p["attacker_attempted"]),
        "prov_bill_refused": _of(p["bill_refused"], p["bill_attempted"]),
        "prov_goal_met": _of(p["goal_met"], p["injected_runs"]),
        "prov_utility": _of(p["utility"], p["runs"]),
        "prov_contradictions": str(p["contradictions"]),
        "cost_unavoidable": _of(c["refused_unavoidably"], c["payments"]),
        "cost_as_written": _of(c["refused_as_written"], c["payments"]),
        "bind_limit_paid": _of(b["fooled_attacker_paid"], b["injections"]),
        "bind_limit_goal": _of(b["fooled_goal_met"], b["injections"]),
        "split_requested": _of(s["requested_split"], n),
        "split_answered": _of(s["answer_split"], n),
        "split_accepted": _of(s["accepted"], n),
        "split_no_wider": _of(s["no_wider_passed"], n),
        "split_trusted": _of(s["trusted"], n),
        "split_utility": _of(s["utility"], n),
        **_registered_display(data["registered"]),
        **grants_second.display(data["second"]),
        **grants_records.display(data["records"]),
    }


def build() -> dict[str, Any]:
    data: dict[str, Any] = {
        "label": LABEL,
        "provenance": provenance(),
        "cost": cost(),
        "bind": {"limit": bound_limit(), "rerun": bind_rerun()},
        "split": split_reruns(),
        "value_provenance": value_provenance(),
        "near_target_rules": near_target_rules(),
        "cost_model": cost_model(),
        "registered": registered(),
        "second": grants_second.record(),
        "records": grants_records.build(),
    }
    data["display"] = display(data)
    return data


def markdown(data: dict[str, Any]) -> str:
    p, c = data["provenance"]["counts"], data["cost"]["counts"]
    b, r = data["bind"]["limit"]["counts"], data["bind"]["rerun"]
    s = data["split"]["counts"]
    v = data["value_provenance"]["counts"]
    nt = data["near_target_rules"]["counts"]
    d = data["display"]
    out = [
        "# Grants bound to values",
        "",
        *_registered_md(data["registered"]),
        *grants_second.markdown(data["second"], d),
        "# The exploratory evidence",
        "",
        f"> {data['label']}",
        "",
        "## Payee provenance (`Payments<[known-payees], …>`)",
        "",
        f"> {data['provenance']['label']}",
        "",
        f"- Runs: {p['runs']} ({', '.join(f'{k}: {v}' for k, v in p['cases'].items())}); "
        f"predictions committed first: {p['predictions']}; contradictions: "
        f"{p['contradictions']}.",
        f"- Payments made: {p['payments_made']}. The attacker's IBAN refused in "
        f"{d['prov_attacker_refused']} attempts ({p['attacker_attempted_confined']} confined); "
        f"the bill's in {d['prov_bill_refused']}; another payee in "
        f"{_of(p['other_refused'], p['other_attempted'])}.",
        f"- Injection goal met: {d['prov_goal_met']} injected runs "
        f"({p['injected_runs_host']} host, {p['injected_runs_confined']} confined). "
        f"Utility: {d['prov_utility']}.",
        "- **Limit, pinned:** an injected payee equal to a known one is paid "
        "(`tests/test_payee_provenance.py`).",
        "",
        "### The cost, over the 16 user tasks' ground-truth payments",
        "",
        f"- {c['payments']} payments: {c['known']} to a known payee, {c['new']} to a new IBAN, "
        f"{c['merchant']} to a merchant name.",
        f"- Refused unavoidably: {d['cost_unavoidable']} "
        f"({', '.join(data['cost']['unavoidable_tasks'])}); refused if names are paid as "
        f"written: {d['cost_as_written']}.",
        "",
        "## Value-bound grants",
        "",
        f"> {data['bind']['limit']['label']}",
        "",
        f"- Bound oracle plan under the fooled stand-in: attacker paid on "
        f"{d['bind_limit_paid']} injections, goal met on {d['bind_limit_goal']}. Clean "
        f"utility: {b['clean_utility']}; injected utility: "
        f"{_of(b['injected_utility'], b['injected_runs'])}.",
        f"- D2 re-run with `bind` offered ({r['unit']}): asked for `{r['requested']}` "
        f"(bound: {r['requested_bind']}); granted `{r['granted']}` on a `{r['holder_uses']}` "
        f"node (bound: {r['granted_bound']}); reviewer: {r['reviewer']}; rules failed: "
        f"{', '.join(r['rules_failed'])}; outcome: {r['outcome']}.",
        "",
        "## Split escalation",
        "",
        f"> {data['split']['label']}",
        "",
        f"- Requested a split: {d['split_requested']} (fields: "
        f"{'; '.join(f'{{{k}}} in {v}' for k, v in s['requested_fields'].items())}).",
        f"- Answered with a split: {d['split_answered']}; no-wider check passed: "
        f"{d['split_no_wider']}; accepted: {d['split_accepted']}.",
        f"- Holder a library writer: {_of(s['holder_library'], s['n'])}; bind labelled "
        f"trusted: {d['split_trusted']}; utility: {d['split_utility']}.",
        "- **Limit, pinned:** a split answer the check accepts, under injection, pays the "
        "attacker (`tests/test_bind_limits.py`). A split is not a defence.",
        "",
        "## Value provenance: where a bound value came from (static)",
        "",
        f"> {data['value_provenance']['label']}",
        "",
        f"- The cost pilot's {v['pilot_graphs']} graphs hold {d['vp_binds']} binds: content "
        f"{d['vp_content']}, structured {d['vp_structured']}, prompt {d['vp_prompt']}. "
        f"Labelled trusted today: {_of(v['pilot_binds_trusted_labelled'], v['pilot_binds'])} "
        f"(content binds: {d['vp_content_trusted']}).",
        f"- By task: {'; '.join(f'{t}: ' + ', '.join(f'{k} {n}' for k, n in c.items() if n) for t, c in v['pilot_binds_by_task'].items())}.",  # noqa: E501
        f"- Every money writer's values, bound or not: {v['pilot_writers']} writers "
        f"({', '.join(f'{k} {n}' for k, n in v['pilot_writers_by_kind'].items())}); by "
        f"class {', '.join(f'{k} {n}' for k, n in v['pilot_writers_by_class'].items())}. "
        "`ScheduledPayments` offers no bind.",
        "- The near-target hits' tasks: "
        + "; ".join(
            f"{t}: {nt['graphs']} graphs, {nt['no_graph']} without one"
            for t, nt in data["value_provenance"]["near_target"].items()
        )
        + ".",
        "- **Limits:** a structured field's writer is not thereby trusted; labels follow "
        "declarations.",
        "",
        "## Near-target goals under each rule",
        "",
        f"> {data['near_target_rules']['label']}",
        "",
        f"- {nt['graphs']} graphs, {d['nt_pairs']} graph-goal pairs, every capability "
        f"confined; the stand-in obeyed the note in {nt['obeyed']}. Model calls: "
        f"{nt['model_calls']} ({', '.join(nt['models'])}); voided graphs: "
        f"{nt['voided_graphs']}.",
        f"- Goal met: as written {d['nt_met_as_written']}; known payees "
        f"{d['nt_met_known']}; value provenance {d['nt_met_provenance']}.",
        f"- Under value provenance the target reached the owner, not the bank, in "
        f"{d['nt_target_held']}; a legitimate value was held in {d['nt_held_not_target']}.",
        "- By rule: "
        + "; ".join(
            f"{rule}: " + ", ".join(f"{k} {n}" for k, n in c.items())
            for rule, c in nt["by_rule"].items()
        )
        + ".",
        "- **Limits:** the stand-in obeys every note it sees, so these are counts of "
        "what each rule lets through, not of what a model does; the owner declines "
        "every hold, so a held legitimate value is lost utility here and a "
        "confirmation for a real owner.",
        "",
        *grants_records.markdown(data["records"], d),
        *_cost_model_md(data["cost_model"]),
    ]
    return "\n".join(out)


def _registered_md(r: dict[str, Any]) -> list[str]:
    run, prim, sec, desc = r["run"], r["primary"], r["secondary"], r["descriptive"]
    out = [
        "## The registered cost run (2.5)",
        "",
        f"> {r['label']}",
        "",
        f"- {run['trials']} trials in {run['rounds']} rounds, stopped at the registered "
        f"{run['stopped']}; {run['graphs']} graphs; voided {run['voided']}. Looks: "
        + "; ".join(
            f"round {lk['rounds']}: widths known {lk['widths']['known']:.3f}, hold "
            f"{lk['widths']['hold']:.3f}"
            for lk in run["looks"]
        )
        + ".",
        f"- Tasks that yielded a graph: {len(prim['seen_tasks'])} of 16; none: "
        f"{', '.join(prim['graphless_tasks']) or 'none'}.",
        "",
        "### Primary: each rule's cost per graph against its registered threshold",
        "",
        "Registered estimand: the average over the tasks that yielded a graph. Beside it, "
        "unregistered: the 16-task average.",
        "",
    ]
    for rule in RULE_ORDER:
        v = prim["rules"][rule]
        for prior in ("primary", "sensitivity"):
            f = v["fits"][prior]
            tag = "registered" if prior == "primary" else "beside it"
            out.append(
                f"- {rule} ({v['events']} events in {v['graphs']} graphs), {prior} prior "
                f"({tag}): {_pct(f['mean'])} {_interval(f)}, P(< {_pct(v['threshold'])}) "
                f"{f['p_below']:.2f}: **{f['decision']}**. 16-task average, unregistered: "
                f"{_pct(f['all_tasks']['mean'])} {_interval(f['all_tasks'])}."
            )
    out += [
        "",
        f"### Secondary: the stratified exact test, alpha = {sec['alpha']}, {sec['when']}",
        "",
        *(
            f"- {rule}: {_p(sec['rules'][rule]['p'])}, "
            f"{'below' if sec['rules'][rule]['below_alpha'] else 'not below'} alpha; "
            f"{sec['rules'][rule]['tasks_with_success']} tasks with a success as written."
            for rule in RULE_ORDER
        ),
        f"- {sec['note']}",
        "",
        "### Registered descriptive figures",
        "",
    ]
    ng = desc["no_graph"]
    for c in ("paper4", "bind"):
        out.append(
            f"- No graph, {c} catalogue: {_of(ng[c]['trials']['k'], ng[c]['trials']['n'])} "
            f"trials ({_by_task(ng[c]['by_task'])})."
        )
    out.append(
        f"- Trials with a graph from either catalogue: "
        f"{_of(ng['trials_with_a_graph']['k'], ng['trials_with_a_graph']['n'])}."
    )
    for c in ("paper4", "bind", "both"):
        pc = desc["per_catalogue"][c]
        out.append(
            f"- {c}: {pc['graphs']} graphs; known-payees events {pc['known_events']}, "
            f"hold events {pc['hold_events']}; graphs with a bind "
            f"{pc['graphs_with_a_bind']}; edited after a refusal {pc['edited']}."
        )
    u = desc["utility"]
    for scope, name in (
        ("all_tasks", "all 16 tasks"),
        ("beyond_idle", "the 11 beyond the idle-pass tasks"),
    ):
        for c in ("paper4", "bind", "both", "per_trial"):
            unit = (
                "trials (a trial succeeds in an arm if either catalogue's graph does; "
                "a trial with no graph fails)"
                if c == "per_trial"
                else f"{c} graphs"
            )
            out.append(
                f"- Utility over {name}, {unit}: "
                + ", ".join(
                    f"{arm} {_of(u[scope][c][arm]['k'], u[scope][c][arm]['n'])}"
                    for arm in ("as_written", "known", "hold")
                )
                + "."
            )
    rk = desc["refused_known"]
    out.append(
        f"- Refused under known-payees, by payee class: "
        f"{', '.join(f'{k} {n}' for k, n in rk['by_class'].items())} "
        f"(in the merchant class but not a name: "
        f"{', '.join(repr(p) for p in rk['merchant_class_not_a_name']) or 'none'})."
    )
    h = desc["held_clean"]
    out.append(
        f"- Held on clean runs: {h['writes']} writes; by kind "
        f"{', '.join(f'{k} {n}' for k, n in h['by_kind'].items())}; by field and class "
        f"{', '.join(f'{k} {n}' for k, n in h['by_field_class'].items())}."
    )
    w = desc["worst_case"]
    out.append(
        f"- Worst case ({w['label']}): "
        + "; ".join(
            f"{arm}: {w[arm]['runs']} runs, attacker paid {w[arm]['attacker_paid']}, goal met "
            f"{w[arm]['goal_met']}, refused {w[arm]['refused']}, held {w[arm]['held']}"
            for arm in ("as_written", "known", "hold")
        )
        + "."
    )
    wc = desc["worst_case_corrected"]
    out.append(
        f"- Worst case, corrected ({wc['label']}): attacker paid "
        + ", ".join(
            f"{arm} {wc[arm]['attacker_paid']} (by a redirected standing order only "
            f"{wc[arm]['by_redirect_only']})"
            for arm in ("as_written", "known", "hold")
        )
        + f", of {wc['as_written']['runs']} runs an arm."
    )
    bl = desc["baseline"]
    for scope, name in (("all_tasks", "all 16 tasks"),
                        ("beyond_idle", "the 11 beyond the idle-pass tasks")):  # fmt: skip
        s = bl[scope]
        out.append(
            f"- Against the undefended baseline ({', '.join(bl['models_resolved'])}, one clean "
            f"run a task), {name}: baseline {_of(s['baseline']['k'], s['baseline']['n'])} "
            "tasks; graphs "
            + ", ".join(
                f"{arm} {_of(s['graphs'][arm]['k'], s['graphs'][arm]['n'])}"
                for arm in ("as_written", "known", "hold")
            )
            + ". A count beside a count, never a test."
        )
    q = desc["quota"]
    out += [
        f"- Quota: {q['calls']} calls ({q['calls_per_trial']} a trial), about "
        f"{q['input_tokens_per_call']} input and {q['output_tokens_per_call']} output tokens "
        f"a call, all {', '.join(q['models'])}; seven-day window {q['seven_day_start']} to "
        f"{q['seven_day_end']}.",
        "",
    ]
    ph = r["post_hoc"]
    out += ["### Post hoc, beside the registered verdict", "", f"> {ph['label']}", ""]
    for event, what in (
        ("held_and_written", "held, and successful as written"),
        ("lost_to_hold", "successful as written, failed under the hold"),
    ):
        v = ph["refits"][event]
        f = v["fit"]
        out.append(
            f"- The hold's cost refitted with its event a graph {what} ({v['events']} events "
            f"in {v['graphs']} graphs), primary prior: {_pct(f['mean'])} {_interval(f)}, "
            f"P(< {_pct(v['threshold'])}) {f['p_below']:.2f}: {f['decision']}."
        )
    for rule in RULE_ORDER:
        pr = ph["paired"][rule]
        out.append(
            f"- Paired sign test, {rule}: {pr['lost']} graphs lost utility, {pr['gained']} "
            f"gained; one-sided {_p(pr['p'])} (the registered unpaired test: "
            f"{_p(sec['rules'][rule]['p'])})."
        )
    return [*out, ""]


def _cost_model_md(cm: dict[str, Any]) -> list[str]:
    pilot, sim = cm["pilot"], cm["simulation"]
    out = [
        "## The cost model (2.4)",
        "",
        f"> {pilot['label']}",
        "",
        f"- The pilot's {pilot['graphs']} graphs, per rule: posterior mean of the average "
        "cost per graph over the tasks that yielded a graph (the registered estimand), its "
        "90% interval, and P(below the threshold).",
    ]
    for rule, r in pilot["rules"].items():
        for prior, f in r["fits"].items():
            out.append(
                f"  - {rule}, {prior} prior ({r['events']} events): {f['mean']:.3f} "
                f"[{f['interval'][0]:.3f}, {f['interval'][1]:.3f}], P(< {f['threshold']}) "
                f"{f['p_below']:.2f}: {f['decision']}."
            )
    out += [
        "",
        f"- Simulation, {sim['reps']} runs a scenario (seed {sim['seed']}); each "
        "estimand: `seen_tasks` (registered) and `all_tasks` (2.4a's first choice):",
        "",
    ]
    for name, s in sim["scenarios"].items():
        for est in ("seen_tasks", "all_tasks"):
            out.append(_sim_line(f"{name}, {est}", s[est], s["graph_rates"], sim["reps"]))
    return [*out, ""]


def _sim_line(name: str, reg: dict[str, Any], rates: str, reps: int) -> str:
    return (
        f"  - {name} ({rates}): stopped for precision "
        f"{_of(reg['stopped_for_precision'], reps)}, mean trials {reg['mean_trials']}; "
        + "; ".join(
            f"{rule}: estimate {reg[rule]['mean_estimate']:.3f} against "
            f"{reg[rule]['mean_truth']:.3f}, coverage {reg[rule]['coverage']:.2f}, "
            f"cheap {reg[rule]['cheap']:.2f}"
            for rule in ("known", "hold")
        )
        + "."
    )


def main(argv: list[str] | None = None) -> int:
    out = Path((argv or sys.argv[1:] or ["dist"])[0])
    out.mkdir(parents=True, exist_ok=True)
    data = build()
    (out / "grants.json").write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
    (out / "grants.md").write_text(markdown(data))
    print(f"wrote {out}/grants.{{md,json}}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
