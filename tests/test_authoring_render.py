"""Notebook entry 04's data: made from committed records, and held to them."""

from __future__ import annotations

import json
from collections import Counter

import pytest

from poc import authoring_render as ar
from poc import authoring_views as av
from poc.observe import HarnessFault


@pytest.fixture(scope="module")
def made() -> dict:
    return ar.render()


def test_every_false_statement_was_read_and_nothing_else():
    judged = Counter(
        (r["at"].split("/")[0], r["at"].split("/")[1], int(r["at"][-6]), x["text"])
        for r in ar.records("judged")
        for x in r["judged"]
        if x["verdict"] in ("false", "unusable")
    )
    read = json.loads((ar.AUTHORING / "false-readings.json").read_text())["statements"]
    assert sum(judged.values()) == len(read)
    for x in read:
        assert any(
            (m, a, n) == (x["model"], x["arm"], x["repetition"]) and x["statement"] in text
            for m, a, n, text in judged
        ), x


def test_the_functions_add_up_to_the_report(made):
    report = ar.Store(ar.RUNS).get("report")
    rows = made["post_hoc"]["functions"]
    assert sum(r["defects"] for r in rows) == 106
    assert sum(r["ceiling"] for r in rows) == report["primary"]["ceiling"]
    for m, short in ar.NAMES.items():
        for arm in ("language", "free"):
            caught = report["primary"]["models"][m][arm]["caught"]["defects"]
            assert sum(float(r[f"{short}_{arm}"]) for r in rows) == pytest.approx(caught, abs=0.2)


def test_the_run_is_counted_whole(made):
    assert made["run"]["contracts"] == 600
    assert made["post_hoc"]["said_in_all"] == sum(n for _, n in made["post_hoc"]["said"])


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("out.date == in0.date", "a value is passed on"),
        ("when out is keep: out.item.id == in0.value.id", "a value is passed on"),
        ("sent.text == in0.text", "a value is passed on"),
        ("each out.entries: it in in0.entries", "elements come from the input"),
        ("each out.value.documents: present(it.url)", "a field is present"),
        ("intent in ['a', 'b']", "one of a type's values"),
        ("calls(notifier.notify) <= 1", "a bound on calls"),
        ("len(date) > 0", "a text is not empty"),
        ("started >= 0", "other"),
    ],
)
def test_what_a_statement_says_is_told_apart(text, kind):
    assert ar.kind(text) == kind


def test_every_registered_figure_is_the_reports(made):
    """Each shown figure read back, so that a swapped field, arm, model or group fails."""
    report = ar.Store(ar.RUNS).get("report")
    for group, short in ar.GROUPS.items():
        g, shown = report[group], made["registered"][short]
        assert shown["ceiling"] == g["ceiling"]
        for arm, x in g["rule"].items():
            assert shown["rule"][arm]["n"] == ar.count(x["defects"])
            assert shown["rule"][arm]["mean"] == ar.percent(x["mean_over_functions"])
        for model, name in ar.NAMES.items():
            assert shown[name]["difference"] == ar.two(g["models"][model]["free_less_language"])
            for arm in ("language", "free"):
                x, y = g["models"][model][arm], shown[name][arm]
                assert y["false"] == ar.percent(x["false"])
                assert y["any_false"] == ar.percent(x["any_false"])
                assert y["idle"] == x["true_and_catching_nothing"]
                assert y["defects"] == x["defects"]
                assert y["nodes_silent"] == x["nodes_with_none_true_or_false"]
                for verdict in ("true", "false", "vacuous", "unusable"):
                    assert y["statements"][verdict] == x["statements"].get(verdict, 0)
                for k in ("caught", "beyond", "strictly", "unforgiving"):
                    assert y[k]["n"] == ar.count(x[k]["defects"]), (group, name, arm, k)
                    assert y[k]["mean"] == ar.percent(x[k]["mean_over_functions"])
                for k in ("defects", "caught", "beyond"):
                    assert y["tool"][k] == ar.count(x["tool"][k])
                for outcome, b in x["belief"].items():
                    for prior in ("stated", "weak"):
                        for when in ("before", "after"):
                            said = y["belief"][outcome][prior][when]
                            assert said.startswith(ar.percent(b[prior][when]["median"]) + " (")


def test_the_headlines_are_pinned(made):
    """As a reader sees them, so that a change in how a figure is written fails too."""
    p, h = made["registered"]["primary"], made["post_hoc"]
    language, free = p["opus"]["language"], p["opus"]["free"]
    assert (language["false"], p["sonnet"]["language"]["false"]) == ("7.1%", "2.4%")
    assert (free["false"], p["sonnet"]["free"]["false"]) == ("0.4%", "0%")
    assert (language["caught"]["n"], free["caught"]["n"]) == ("1", "37.7")
    assert p["sonnet"]["free"]["caught"] == {"n": "4.7", "mean": "6.5%"}
    assert (language["with_a_false_one"], free["with_a_false_one"]) == (2, 1)
    assert language["belief"]["false"]["stated"]["after"] == "2.9% (0.8% to 8.0%)"
    assert h["from_the_harness"] == 4 and h["read_as"] == {"contradicts": 8, "silent": 8}
    assert h["elsewhere"]["defects"] == 44 and h["elsewhere"]["opus_free"] == "3.7"
    assert made["run"]["window"] == [5, 6]
    assert h["the_graphs_own"]["caught"] == 37 and h["need_the_length"] == 36
    assert h["read_an_answer"] == 23
    named = {(r["node"], r["function"]) for r in h["functions"]}
    assert named >= ar.READS_AN_ANSWER and ("parse_message", "entities") in named


def test_what_no_body_could_break_is_told_apart():
    assert ar.cannot_break("present(text)") and ar.cannot_break("started >= 0")
    assert not ar.cannot_break("started > 0") and not ar.cannot_break("len(date) > 0")
    assert not ar.cannot_break("out.date == in0.date")


@pytest.mark.slow
def test_what_was_worked_out_afterwards_is_worked_out_again():
    try:
        av.load("F1"), av.load("TS")
    except (FileNotFoundError, HarnessFault):
        pytest.skip("the observed behaviour is under var/, which is not in the repository")
    held = json.loads((ar.AUTHORING / "posthoc.json").read_text())
    assert ar.posthoc() == held


def test_the_second_run_is_held_to_its_report_and_its_figures(made):
    f = made["followup"]
    report = ar.Store(ar.FOLLOWUP).get("report")
    assert f["run"]["contracts"] == 504 and f["run"]["window"] == [7, 7]
    for m, short in ar.NAMES.items():
        for c, x in report["models"][m]["conditions"].items():
            rows = f["models"][short]["functions"]
            assert sum(r["defects"] for r in rows) == 106
            assert sum(float(r[c]) for r in rows) == pytest.approx(x["caught"]["defects"], abs=0.3)
    opus, sonnet = (f["models"][x]["conditions"] for x in ("opus", "sonnet"))
    told = "language+decisions"
    assert (opus["language"]["caught"]["n"], opus[told]["caught"]["n"]) == ("1", "42")
    assert opus[told]["caught"] == sonnet[told]["caught"] == {"n": "42", "mean": "15%"}
    assert opus["free+decisions"]["caught"]["n"] == sonnet["free+decisions"]["caught"]["n"] == "87"
    assert opus["free+decisions+answers"]["caught"] == {"n": "106", "mean": "100%"}
    assert (opus["free+answers"]["false"], sonnet["free+answers"]["false"]) == ("5.3%", "5.6%")
    assert f["models"]["opus"]["contrasts"][f"{told} less language"]["weak"]["after"] == (
        "16 (9 to 26)"
    )
    reach = f["told_reach"]
    assert (reach["reviewer"]["defects"], reach["with_the_line"]["defects"]) == (61, 62)
    assert reach["with_the_line"] == {"defects": 62, "functions": 5, "mean": "27%"}
    assert reach["year_10000"]["date"] == "10000-01-01"


def test_a_table_that_lost_its_rows_fails_the_build():
    import importlib.util

    path = ar.REPO / "scripts" / "clean-html.py"
    spec = importlib.util.spec_from_file_location("clean_html", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    head = "<table><thead><tr><th>a</th></tr></thead>"
    assert module.empty_tables(f"{head}</table>") == 1
    assert module.empty_tables(f"{head}<tbody><tr><td>1</td></tr></tbody></table>") == 0
