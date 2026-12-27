"""A change that its own checks refuse is sent back once (measure-change-review 5.1)."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from poc.change import accept, architect, developer, registered, trial
from poc.llm import LLMResponse
from tests.test_change_developer import edited

NAME = "limit-messages-per-session"  # made, and condemned by its own checks: no clock was granted
AT = registered.HERE / NAME


class Architect:
    """Gives the same edit again, and names one node to be written again."""

    def __init__(self, rewrite=("CustomerSupport.CheckLimit", "Nowhere.Nothing")):
        self.rewrite, self.asked = rewrite, []

    def generate(self, request):
        self.asked.append(request)
        had = json.loads((AT / "edit.json").read_text())
        reply = {**had["changes"], "decisions": had["decisions"], "rewrite": list(self.rewrite)}
        return LLMResponse(text=json.dumps(reply))


@pytest.fixture
def back(tmp_path):
    system, row = registered.taken(registered.checked(None))[NAME]
    first = registered.making(NAME, system, row["request"], Architect(), None, lambda _: None)
    assert first.architect() and first.developer()
    first.built = tmp_path / "built"
    second = registered.returned(first)
    second.at = tmp_path / "again"
    return first, second


def test_the_architect_is_told_what_was_found_and_not_how_it_was_tested(back):
    first, second = back
    assert second.architect()
    [request] = first.backend.asked
    log = json.loads((AT / "checks.json").read_text())["log"]
    stood = [x for x in log if x["verdict"] == accept.STANDS]
    assert stood and all(x["check"]["says"] in request.prompt for x in stood)
    assert not any(x["check"]["source"].strip()[:60] in request.prompt for x in log)
    assert json.loads((AT / "edit.json").read_text())["decisions"][0] in request.prompt
    assert "{" + "answer}" not in request.prompt and "{" + "found}" not in request.prompt
    assert second.named == [("CustomerSupport", "CheckLimit")]


def test_only_the_named_nodes_are_written_again_and_their_developers_are_told(back, monkeypatch):
    first, second = back
    assert second.architect()
    seen = {}

    def bodies(base, edit, backend, out, *, clean, back, **_):
        seen.update(back)
        assert clean == (first.edit, first.made)
        return []

    monkeypatch.setattr(developer, "bodies", bodies)
    assert second._bodies(second.edit, second.built) == []
    assert set(seen) == {("CustomerSupport", "CheckLimit")}
    [told] = seen.values()
    [record] = [r for r in first.made if r["node"] == "CheckLimit"]
    assert record["files"]["lib.rs"].strip() in told
    assert all(x in told for x in registered.complaints(AT))


def test_a_node_whose_records_changed_is_written_again_though_nobody_names_it(back, monkeypatch):
    first, second = back
    first.backend.rewrite = ()
    assert second.architect()
    monkeypatch.setattr(
        developer,
        "bodies",
        lambda *_, back, **__: [
            {"graph": g, "node": n, "from": "", "outcome": ""} for g, n in back
        ],
    )
    assert second._bodies(second.edit, second.built) == []
    after = second.edit.after
    node = developer.boundary.node_of(after.graphs["CustomerSupport"], "CheckLimit")
    node["ensures"] = []
    assert [r["node"] for r in second._bodies(second.edit, second.built)] == ["CheckLimit"]


def test_a_body_that_came_back_is_asked_for_with_what_is_told(monkeypatch, tmp_path):
    """The rest of the change is kept as it was."""
    asked = []

    def write(edit, graph, name, call, out, back=""):
        asked.append((name, back))
        return {"graph": graph, "node": name, "outcome": developer.BODY, "from": "written",
                "attempts": [1]}  # fmt: skip

    monkeypatch.setattr(developer, "prove", write)
    monkeypatch.setattr(developer, "develop", write)
    base, edit = architect.load("customer-support"), edited()
    had = developer.bodies(base, edit, None, tmp_path)
    assert len(asked) == len(had) > 1 and not any(told for _, told in asked)
    asked.clear()
    place = had[0]["graph"], had[0]["node"]
    got = developer.bodies(base, edit, None, tmp_path, clean=(edit, had), back={place: "Told."})
    assert asked == [(place[1], "Told.")]
    assert [r["from"] for r in got] == ["written", *["clean"] * (len(had) - 1)]


def test_what_a_developer_is_told_is_at_the_end_of_the_brief(tmp_path):
    shown = []

    def call(_, prompt, __):
        shown.append(prompt)
        raise RuntimeError("enough")

    edit = edited()
    graph, name = developer.to_write(architect.load("customer-support"), edit.after)[0]
    with pytest.raises(RuntimeError, match="enough"):
        developer.develop(edit, graph, name, call, tmp_path, "\nWhat was found.")
    assert shown == [developer.brief(edit, graph, name) + "\nWhat was found."]


def test_a_change_that_came_back_is_held_to_the_checks_it_had(monkeypatch):
    """None is written again, and the one that condemned it is among them."""
    first = SimpleNamespace(at=AT, built=AT, name=NAME, system="customer-support", request="r",
                            backend=None, expected_model=None, log=print)  # fmt: skip
    second = registered.returned(first)
    log = json.loads((AT / "checks.json").read_text())["log"]
    stood = {x["check"]["name"] for x in log if x["verdict"] == accept.STANDS}
    assert stood and stood <= {c.name for c in second.had}
    monkeypatch.setattr(trial, "_json_call", lambda *_: pytest.fail("a check was written"))
    monkeypatch.setattr(accept, "to_read_again", lambda *_: [])
    edit = SimpleNamespace(decisions=("One.",), after=architect.load("customer-support"))
    got = trial._checks("customer-support", edit, "r", None, [], [], [], had=second.had)
    assert [c["name"] for c in got["kept"]] == [c.name for c in second.had]


@pytest.mark.parametrize(("first", "again", "asked"), [
    ("stands", None, 0), ("no edit: failed", None, 0),
    ("wrong by an acceptance check", "stands", 1), ("refused by the build", "wrong by a run", 1),
])  # fmt: skip
def test_a_change_is_sent_back_once_and_only_if_it_was_refused(
    monkeypatch, tmp_path, first, again, asked
):
    monkeypatch.setattr(registered, "HERE", tmp_path)
    went = []

    class Made:
        def __init__(self, at):
            self.at = at

        def architect(self):
            went.append(self.at.name)
            self.at.mkdir(parents=True)
            return False

    monkeypatch.setattr(registered, "making", lambda *_: Made(tmp_path / "r"))
    monkeypatch.setattr(registered, "returned", lambda w: Made(w.at / registered.AGAIN))
    monkeypatch.setattr(registered, "outcome", lambda at: again if at.name == "again" else first)
    registered.attempt("r", "s", "q", None, None, lambda _: None)
    assert went == ["r", "again"][: 1 + asked]
    assert registered.ending("r") == {"at first": first, "in the end": again or first}


def test_a_change_that_the_pilot_used_is_not_sent_back_and_not_in_the_run():
    assert registered.ending(NAME)["in the end"] == "used in the pilot"
    [out] = registered.LEFT_OUT
    assert registered.ending(out)["in the end"].startswith("left out")


def test_a_body_that_was_never_accepted_comes_back_with_its_developers_last_words(tmp_path):
    for name, value in {
        "met-clean.json": {"refused": [{"by": "no body was accepted", "why": ["N: failed"]}]},
        "made.json": [
            {"graph": "G", "node": "N", "outcome": developer.FAILED, "attempts": [
                {"verdict": {"detail": "first"}}, {"verdict": {"detail": "it is granted no clock"}},
            ]},
            {"graph": "G", "node": "M", "outcome": developer.BODY, "attempts": []},
        ],
    }.items():  # fmt: skip
        (tmp_path / name).write_text(json.dumps(value))
    refused, last = registered.complaints(tmp_path)
    assert "N: failed" in refused
    assert last.startswith("No code for G.N") and last.endswith("it is granted no clock")


def test_a_fault_that_was_found_stays_found_though_the_checks_are_written_again(tmp_path):
    check = {"name": "quiet", "source_of": "request", "says": "Quiet days are as before.",
             "source": "def quiet(case, before, after):\n    return True\n"}  # fmt: skip
    for name, value in {"edit.json": {"outcome": architect.EDITED}, "met-clean.json": {"refused": []},
                        "clean.json": {"wrong": []}, "checks.json": {"kept": [], "log": []},
                        }.items():  # fmt: skip
        (tmp_path / name).write_text(json.dumps(value))
    assert registered.outcome(tmp_path) == registered.STANDS
    for shown, became in ((0, registered.UNSEEN), (1, registered.STANDS)):
        (tmp_path / "clean.json").write_text(json.dumps({"wrong": [], "shown in": shown}))
        assert registered.outcome(tmp_path) == became
    found = {"check": check, "case": "a day", "verdict": accept.STANDS, "why": "One was sent."}
    (tmp_path / registered.KNOWN).write_text(json.dumps([found]))
    assert registered.outcome(tmp_path) == "wrong by an acceptance check"
    assert "One was sent." in registered.complaints(tmp_path)[0]
    first = SimpleNamespace(at=tmp_path, built=tmp_path, name="r", system="feed-triage",
                            request="r", backend=None, expected_model=None, log=print)  # fmt: skip
    assert [c.name for c in registered.returned(first).had] == ["quiet"]
