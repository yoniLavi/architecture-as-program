"""The sample, its figures and the registration (try-lists-on-others-systems 3.1, 3.2). No request
is made: the library is a stand-in."""

from __future__ import annotations

import http.client
import itertools
import json
import random
import re
import time
import urllib.error
from collections import Counter
from types import SimpleNamespace

import pytest

from poc.others import measure, registration, report, sample
from tests import gitrepo
from tests.others_random import workflow
from tests.others_table import our_table  # noqa: F401


class Library:
    def __init__(self, n: int) -> None:
        self.n, self.asked = n, []

    def __call__(self, url: str):
        self.asked.append(url)
        if "/search?" in url:
            page = int(url.rsplit("page=", 1)[1])
            rows = [{"id": i, "price": 5 if i % 10 == 0 else None}
                    for i in range(1, self.n + 1)][(page - 1) * 100 : page * 100]  # fmt: skip
            return {"totalWorkflows": self.n, "workflows": rows}
        n = int(url.rsplit("/", 1)[1])
        if n % 17 == 0:
            raise urllib.error.HTTPError(url, 404, "", None, None)
        return {"workflow": {"workflow": {**workflow(n), "name": "A NAME", "user": "SOMEBODY"}}}


def test_every_free_workflow_is_in_the_index_once():
    got = sample.index(Library(250), pause=0)
    assert got == {
        "said": 250,
        "seen": 250,
        "in one reading": 0,
        "free": [i for i in range(1, 251) if i % 10],
    }


def test_an_index_that_is_not_whole_is_refused():
    whole = Library(1000)

    def fewer(url):  # a library that gives fewer for a page than it was asked for
        got = whole(url)
        return {**got, "workflows": got["workflows"][:50]}

    with pytest.raises(sample.Stopped, match="500 workflows were seen"):
        sample.index(fewer, pause=0)


def test_two_readings_of_the_index_are_held_to_each_other():
    whole, asked = Library(1000), itertools.count()

    def moved(url):  # the second reading gives other workflows on a page than the first
        got = whole(url)
        if next(asked) == 14:
            return {**got, "workflows": [{**w, "id": w["id"] + 5000} for w in got["workflows"]]}
        return got

    with pytest.raises(sample.Stopped, match="two readings of the list differ by 200"):
        sample.index(moved, pause=0)

    def hidden(url):  # some that it counts and never gives
        got = whole(url)
        return {**got, "workflows": [w for w in got["workflows"] if w["id"] % 50]}

    got = sample.index(hidden, pause=0)
    assert (got["said"], got["seen"], got["in one reading"]) == (1000, 980, 0)


def test_what_fails_is_asked_for_again_and_never_skipped(monkeypatch, tmp_path):
    waits: list[float] = []
    clock = SimpleNamespace(sleep=waits.append, monotonic=time.monotonic)
    monkeypatch.setattr(sample, "time", clock)  # the runner of the tests sleeps too
    library, failures = Library(200), iter([OSError(), ValueError(), http.client.HTTPException()])

    def shaky(url):
        if e := next(failures, None):
            raise e
        return library(url)

    assert sample.fetch([1], tmp_path, 1, 1, shaky, pause=1)[0]["number"] == 1
    assert waits == [1, 4, 16, 64]

    def dead(url):
        raise OSError

    with pytest.raises(sample.Stopped):
        sample.fetch([2], tmp_path, 1, 1, dead, pause=0)
    assert not list(tmp_path.glob("2*"))


def test_the_seen_cannot_be_drawn_and_the_seed_fixes_the_order():
    numbers, seen = list(range(1, 500)), [3, 77, 400]
    drawn = sample.order(numbers, seen, 1)
    assert set(drawn) == set(numbers) - set(seen)
    assert drawn == sample.order(numbers[::-1], seen, 1) != sample.order(numbers, seen, 2)


def test_it_fetches_until_enough_are_eligible_and_none_twice(tmp_path):
    library, drawn = Library(200), list(range(1, 200))
    rows = sample.fetch(drawn, tmp_path, 12, 150, library, pause=0)
    assert sum("set aside" not in r for r in rows) == 12 and "set aside" not in rows[-1]
    assert {"number": 17, "set aside": "not there"} in rows
    asked = len(library.asked)
    again = sample.fetch(drawn, tmp_path, 12, 150, library, pause=0)
    assert again == rows
    assert len(library.asked) == asked
    assert len(sample.fetch(drawn, tmp_path, 10**6, 20, library, pause=0)) == 20


def test_nothing_of_a_workflow_is_in_the_records(tmp_path):
    rows = sample.fetch(list(range(1, 120)), tmp_path, 25, 119, Library(200), pause=0)
    text = json.dumps(sample.measured(rows, tmp_path))
    names = {n["name"] for r in rows if "hash" in r for n in workflow(r["number"])["nodes"]}
    kinds = {"slack", "gmail", "example", "n8n"}
    assert not [w for w in names | kinds | {"A NAME", "SOMEBODY"} if f'"{w}' in text]


def test_a_workflow_that_was_changed_since_is_noticed(tmp_path):
    rows = sample.fetch(list(range(1, 80)), tmp_path, 1, 79, Library(200), pause=0)
    at = tmp_path / f"{rows[-1]['number']}.json"
    data = json.loads(at.read_text())
    data["nodes"][-1]["parameters"]["new"] = 1
    at.write_text(json.dumps(data))
    with pytest.raises(SystemExit, match="not what was fetched"):
        sample.measured(rows, tmp_path)


def _chain(*steps: tuple[str, dict]) -> dict:
    nodes = [{"name": "T", "type": "n8n-nodes-base.webhook", "parameters": {}}]
    nodes += [{"name": f"N{i}", "type": f"n8n-nodes-base.{k}", "typeVersion": 3.4, "parameters": p}
              for i, (k, p) in enumerate(steps)]  # fmt: skip
    links = {
        a["name"]: {"main": [[{"node": b["name"], "type": "main", "index": 0}]]}
        for a, b in itertools.pairwise(nodes)
    }
    return {"nodes": nodes, "connections": links}


SEND = ("slack", {"operation": "send", "text": "={{ $('T').item.json.a }}"})
COPY = ("set", {"includeOtherFields": True, "assignments": {"assignments": [
    {"name": "b", "value": "={{ $json.a }}"}]}})  # fmt: skip
CODE = ("code", {"jsCode": "return items"})
SAY = ("slack", {"operation": "send", "text": "={{ $json.a }}"})


def test_the_share_can_be_none_or_all():
    [least] = measure.measure(_chain(*[COPY] * 7, SAY))["destinations"]
    assert (least["listed"], least["wired"]) == (0, 8)
    [most] = measure.measure(_chain(*[CODE] * 7, SAY))["destinations"]
    assert (most["listed"], most["code"], most["kinds"]) == (7, 7, {"hand-written code": 7})


def test_steps_after_the_one_that_acts_are_not_listed():
    [d] = measure.measure(_chain(CODE, SAY, *[CODE] * 6))["destinations"]
    assert d["listed"] == 1


def test_a_condition_on_a_text_is_what_the_second_figure_leaves_out():
    test = {"conditions": [{"leftValue": "={{ $json.a }}", "rightValue": "x",
                            "operator": {"type": "string", "operation": "equals"}}]}  # fmt: skip
    [d] = measure.measure(_chain(("filter", {"conditions": test}), *[COPY] * 6, SAY))[
        "destinations"
    ]
    assert (d["listed"], d["if_held"]) == (1, 0)
    assert d["decides"] == {"whether or where it goes on": 1}


def test_who_is_eligible():
    assert measure.set_aside(_chain(*[COPY] * 7, SAY)) is None
    assert "fewer" in measure.set_aside(_chain(*[COPY] * 6, SAY))
    assert "fewer" in measure.set_aside(_chain(*[COPY] * 6, ("noOp", {}), SAY))
    assert "nothing acts" in measure.set_aside(_chain(*[COPY] * 8))
    assert measure.set_aside({"nodes": [], "connections": {}}) == "no trigger"
    twice = _chain(*[COPY] * 7, SAY)
    twice["nodes"][3]["name"] = "N0"
    assert measure.set_aside(twice) == "two steps of one name"
    loop = _chain(*[COPY] * 7, SAY)
    loop["connections"]["N7"] = {"main": [[{"node": "N0", "type": "main", "index": 0}]]}
    assert measure.set_aside(loop) is None  # a loop is in the sample, and refused
    got = measure.measure(loop)
    assert got["refused"] == "a loop" and got["leads"] == [8]


def _row(steps=10, code=1, leads=None, **of) -> dict:
    d = {
        "leads": leads or 10,
        "wired": 10,
        "listed": 5,
        "if_held": 5,
        "code": 1,
        "kinds": {},
        "decides": {},
    }
    return {"steps": steps, "code": code, "leads": [leads or steps], "unreached": 0,
            "destinations": [{**d, **of}]}  # fmt: skip


def _refused(steps=10, why="a loop") -> dict:
    return {"steps": steps, "code": 0, "leads": [steps], "unreached": 0, "refused": why}


def _report(*rows: dict) -> dict:
    return report.report({"library": 100, "drawn": list(rows)})


def _records(listed: int, wired: int, refused: int = 0) -> dict:
    row = _row(listed=listed, wired=wired, leads=wired, if_held=listed)
    return {"library": 100, "drawn": [row] * (20 - refused) + [_refused()] * refused}


@pytest.mark.parametrize(
    "of, reading",
    [
        ((3, 10), "at most about ours"),
        ((7, 10), "longer"),
        ((9, 10), "between"),
        ((10, 10), "little use"),
        ((3, 10, 10), "at most about ours"),
        ((3, 10, 11), "refused"),
        ((3, 10, 20), "refused"),
    ],
)
def test_every_reading_can_come_out(of, reading):
    assert report.report(_records(*of))["reading"] == reading


def test_the_belief_moves_both_ways_and_begins_at_its_prior():
    for prior in report.PRIORS.values():
        before = report.summary(report.belief([], prior))
        low = report.summary(report.belief([[0.2]] * 100, prior))
        high = report.summary(report.belief([[0.95]] * 100, prior))
        assert low["middle"] < before["middle"] < high["middle"]
        assert low["at most 0.55"] > 0.99 and high["at most 0.55"] < 0.01
    assert 0.55 < report.summary(report.belief([], report.PRIORS["expected"]))["middle"] < 0.8


def test_a_workflow_counts_once_however_many_destinations_it_has():
    one = report.belief([[0.9] * 50] + [[0.2]] * 9, report.PRIORS["wide"])
    assert report.summary(one)["middle"] < 0.4
    assert report.once([[0.9] * 50] + [[0.2]] * 9) == 0.2
    for n in range(1, 12):  # half the weight on each side, whatever the fractions
        assert report.once([[0.0] * n, [1.0]]) == 0.5


def test_what_the_other_outcomes_say_moves_with_the_records():
    small = _row(steps=10, listed=2, wired=8, leads=4, if_held=1, code=0,
                 kinds={"a model": 2}, decides={"what it sends": 2})  # fmt: skip
    large = _row(steps=30, listed=30, wired=30, leads=20, if_held=None, code=1,
                 kinds={"a model": 1, "hand-written code": 1}, decides={"what it hands on": 2})  # fmt: skip
    got = _report(small, large, large, _refused(15), _refused(30, "other"),
                  {"number": 9, "set aside": "no trigger"})  # fmt: skip
    assert got["set aside"] == {"no trigger": 1}
    assert got["refused"] == {
        "by reason": {"a loop": 1, "other": 1},
        "by size": {"8 to 12": [0, 1], "13 to 20": [1, 1], "21 or more": [1, 3]},
    }
    assert got["share"]["listed"] == 1.0 and got["share"]["if conditions were held"] == 1.0
    assert got["of single destinations"]["without a figure for held conditions"] == 2
    worth = got["what contracts are worth"]
    assert (worth["not shortened"], worth["as long as the edges' or longer"]) == (2, 2)
    assert worth["of the steps that edges lead from"] == 1.5
    assert got["by size"]["8 to 12"]["listed"] == 0.2
    assert got["by size"]["8 to 12"]["if conditions were held"] == 0.1
    # Where a workflow has no figure for held conditions, its list as it is stands in.
    assert got["by size"]["21 or more"]["if conditions were held"] == 1.0
    assert got["by size"]["13 to 20"] == {"workflows": 0, "listed": None, "by the edges alone": None,
                                          "with no contract": None, "if conditions were held": None}  # fmt: skip
    assert got["what is listed"] == {
        "kinds": {"a model": 4, "hand-written code": 2},
        "decides": {"what it hands on": 4, "what it sends": 2},
    }
    assert got["hand-written steps"] == {"workflows with any": 2, "listed": 2, "of": 2}
    assert _report(_refused())["reading"] == "refused"


def _vaguer(data: dict, rng: random.Random) -> dict:
    """The same workflow with up to three settings that name a value made into something worked out. Not
    one that takes a whole item: as it goes, a field may turn from a record into a text, which a
    contract can then state, and a list be shorter for that."""
    data = json.loads(json.dumps(data))
    at = [(n["parameters"], k) for n in data["nodes"] for k, v in n["parameters"].items()
          if isinstance(v, str) and "$" in v and k != "jsCode" and "$json }}" not in v]  # fmt: skip
    at += [(r, "value") for n in data["nodes"] if n["type"].endswith(".set")
           for r in n["parameters"].get("assignments", {}).get("assignments", [])
           if "$" in r["value"] and "$json }}" not in r["value"]]  # fmt: skip
    for of, k in rng.sample(at, min(3, len(at))):
        of[k] = "={{ [" + ", ".join(re.findall(r"{{(.*?)}}", of[k])) + "].join() }}"
    return data


def test_lists_are_in_order_and_a_vaguer_setting_never_shortens_one():
    compared = changed = 0
    for n in range(40):  # 150 were tried once, when this was written
        data = workflow(n, size=9)
        w = measure.read(data)
        t, full = measure.translate(w), measure.translate(w, whole=True)
        if measure.refusals(t):
            continue
        held, plain, bare = measure._lists(full), measure._lists(t), measure._lists(t, bare=True)
        for to in plain:
            assert set(held[to]) <= set(plain[to]) <= set(bare[to])
            assert set(bare[to]) <= {s.name for s in measure.steps(w)}
        other = measure._lists(measure.translate(measure.read(_vaguer(data, random.Random(n)))))
        for to in plain:
            assert set(plain[to]) <= set(other[to]), (n, to)
            compared, changed = compared + 1, changed + (set(plain[to]) != set(other[to]))
    assert compared > 12 and changed > 2


def _spoiled(data: dict, rng: random.Random) -> dict:
    """The same workflow with something in it that no export should hold."""
    data = json.loads(json.dumps(data))
    places = []

    def walk(v):
        for k in list(v) if isinstance(v, dict) else range(len(v)) if isinstance(v, list) else ():
            places.append((v, k))
            walk(v[k])

    walk(data)
    of, k = rng.choice(places)
    of[k] = rng.choice((None, "", "={{ $json.x }}", 7, [], {}, [None], {"a": None}, True, "x"))
    return data


def test_no_workflow_stops_the_run():
    """A stress pass: whatever is in a file, it is set aside, refused or measured."""
    found: Counter = Counter()
    for n in range(400):
        data = _spoiled(workflow(n, size=9), random.Random(n))
        if why := measure.set_aside(data):
            found[why.split(":")[0]] += 1
            continue
        got = measure.measure(data)
        found[got.get("refused", "measured").split(":")[0]] += 1
    assert found["measured"] > 50 and found["cannot be read"] > 10, found
    assert not found["a fault of ours"], found


def test_a_fault_of_ours_and_a_long_run_are_recorded_and_do_not_stop_it(monkeypatch):
    data = _chain(*[COPY] * 7, SAY)

    def broken(*_, **__):
        raise KeyError("a word of the workflow")

    monkeypatch.setattr(measure, "translate", broken)
    assert measure.measure(data)["refused"] == "a fault of ours: KeyError"
    monkeypatch.setattr(measure, "translate", lambda *_, **__: time.sleep(5))
    monkeypatch.setattr(measure, "LIMIT", 1)
    assert measure.measure(data)["refused"] == "took too long"


def test_the_run_starts_only_as_registered(monkeypatch, tmp_path):
    """Against a repository: approved, committed, unedited, and by the code that was registered. What
    is mended afterwards is measured only under an amendment with its hash."""
    gitrepo.scratch_repo(tmp_path)
    at = tmp_path / "poc" / "others-registration.json"
    at.parent.mkdir()
    now = {"a.py": "1", "b.py": "2"}
    monkeypatch.setattr(registration, "ROOT", tmp_path)
    monkeypatch.setattr(registration, "REGISTRATION", at)
    monkeypatch.setattr(registration, "hashes", lambda: now)

    def refused(why):
        with pytest.raises(registration.NotApproved, match=why):
            registration.approved()

    def put(commit=True, **of):
        at.write_text(json.dumps({"fixed": {"a.py": "1", "b.py": "2"}, **of}))
        if commit:
            gitrepo.commit_all(tmp_path, "x")

    refused("no registration")
    put(approved=False, approval=None)
    refused("not approved")
    put(commit=False, approved=True, approval="x")
    refused("not committed")
    put(approved=True, approval="x")
    assert registration.approved()["approved"]
    now["b.py"] = "3"
    refused("changed since the registration: b[.]py")
    put(approved=True, approval="x", amendments=[{"why": "y", "fixed": {"b.py": "3"}}])
    assert registration.approved()["amendments"]


def test_a_name_that_is_worked_out_is_refused_and_not_set_aside():
    for kind, params in (("slack", {"text": "={{ $($json.x).item.json.a }}"}),
                         ("code", {"jsCode": "return $($json.x).first()"})):  # fmt: skip
        data = _chain(*[COPY] * 7, (kind, params), SAY)
        assert measure.set_aside(data) is None
        assert measure.measure(data)["refused"] == "a step named in a way that is worked out"
