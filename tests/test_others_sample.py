"""The sample, its figures and the registration (try-lists-on-others-systems 3.1, 3.2). No request
is made: the library is a stand-in."""

from __future__ import annotations

import itertools
import json
import random
import re

import pytest

from poc.others import measure, registration, report, sample
from tests.others_random import workflow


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
            raise TimeoutError
        return {"workflow": {"workflow": {**workflow(n), "name": "A NAME", "user": "SOMEBODY"}}}


def test_every_free_workflow_is_in_the_index_once():
    got = sample.index(Library(250), pause=0)
    assert got == [i for i in range(1, 251) if i % 10]


def test_the_seen_cannot_be_drawn_and_the_seed_fixes_the_order():
    numbers, seen = list(range(1, 500)), [3, 77, 400]
    drawn = sample.order(numbers, seen, 1)
    assert set(drawn) == set(numbers) - set(seen)
    assert drawn == sample.order(numbers[::-1], seen, 1) != sample.order(numbers, seen, 2)


def test_it_fetches_until_enough_are_eligible_and_none_twice(tmp_path):
    library, drawn = Library(200), list(range(1, 200))
    rows = sample.fetch(drawn, tmp_path, 5, 150, library, pause=0)
    assert sum(bool(r.get("eligible")) for r in rows) == 5 and rows[-1]["eligible"]
    asked = len(library.asked)
    again = sample.fetch(drawn, tmp_path, 5, 150, library, pause=0)
    assert again == rows
    assert len(library.asked) - asked == sum("failed" in r for r in rows)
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
    with pytest.raises(AssertionError):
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
    assert (most["listed"], most["code"], most["causes"]) == (7, 7, {"hand-written code": 7})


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
    assert d["causes"] == {"a condition we cannot hold": 1}


def test_who_is_eligible():
    assert measure.eligible(_chain(*[COPY] * 7, SAY))
    assert not measure.eligible(_chain(*[COPY] * 6, SAY))  # too few
    assert not measure.eligible(_chain(*[COPY] * 8))  # nothing acts outside
    loop = _chain(*[COPY] * 7, SAY)
    loop["connections"]["N7"] = {"main": [[{"node": "N0", "type": "main", "index": 0}]]}
    assert measure.eligible(loop)  # a loop is in the sample, and refused
    got = measure.measure(loop)
    assert got["refused"] == "a loop" and got["leads"] == [8]


def _records(listed: int, wired: int, steps: int = 10, n: int = 20, refused: int = 0) -> dict:
    row = {"eligible": True, "steps": steps, "code": 1, "leads": [wired], "unreached": 0}
    d = {
        "wired": wired,
        "leads": wired,
        "listed": listed,
        "if_held": listed,
        "code": 1,
        "causes": {},
    }
    rows = [{**row, "destinations": [d]}] * (n - refused) + [{**row, "refused": "a loop"}] * refused
    return {"library": 100, "drawn": rows}


@pytest.mark.parametrize(
    "of, reading",
    [
        ((3, 10), "near ours"),
        ((7, 10), "longer"),
        ((9, 10), "between"),
        ((10, 10), "little use"),
        ((3, 10, 10, 20, 11), "refused"),
        ((3, 10, 10, 20, 20), "refused"),
    ],
)
def test_every_reading_can_come_out(of, reading):
    assert report.report(_records(*of))["reading"] == reading


def test_the_belief_moves_both_ways_and_begins_at_its_prior():
    for prior in report.PRIORS.values():
        before = report._summary(report.belief([], prior))
        low = report._summary(report.belief([[0.2]] * 100, prior))
        high = report._summary(report.belief([[0.95]] * 100, prior))
        assert low["middle"] < before["middle"] < high["middle"]
        assert low["near ours"] > 0.99 and high["near ours"] < 0.01
    assert 0.55 < report._summary(report.belief([], report.PRIORS["expected"]))["middle"] < 0.8


def test_a_workflow_counts_once_however_many_destinations_it_has():
    one = report.belief([[0.9] * 50] + [[0.2]] * 9, report.PRIORS["wide"])
    assert report._summary(one)["middle"] < 0.4
    assert report.once([[0.9] * 50] + [[0.2]] * 9) == 0.2


def test_the_run_is_refused_until_the_registration_is_approved(monkeypatch, tmp_path):
    at = tmp_path / "others-registration.json"
    monkeypatch.setattr(registration, "REGISTRATION", at)
    monkeypatch.setattr(registration, "ROOT", tmp_path)
    monkeypatch.setattr(registration, "hashes", lambda: {"a.py": "1"})

    class Repo:
        known, moved = True, ""

        def tracked(self, _):
            return self.known

        def diff_head(self, _):
            return self.moved

    repo = Repo()
    monkeypatch.setattr(registration, "repo_git", repo)

    def refused(why, **reg):
        if reg:
            at.write_text(json.dumps(reg))
        with pytest.raises(registration.NotApproved, match=why):
            registration.approved()

    good = {"approved": True, "approval": {"by": "the author"}, "fixed": {"a.py": "1"}}
    refused("there is no registration")
    refused("not approved", **{**good, "approved": False})
    refused("not approved", **{**good, "approval": None})
    refused("a.py", **{**good, "fixed": {"a.py": "2"}})
    at.write_text(json.dumps(good))
    assert registration.approved() == good
    repo.moved = "+x"
    refused("not committed")
    repo.moved, repo.known = "", False
    refused("not committed")


def _vaguer(data: dict, rng: random.Random) -> dict:
    """The same workflow with up to three settings that name a value made into something worked out."""
    data = json.loads(json.dumps(data))
    at = [(n["parameters"], k) for n in data["nodes"] for k, v in n["parameters"].items()
          if isinstance(v, str) and "$" in v and k != "jsCode"]  # fmt: skip
    at += [(r, "value") for n in data["nodes"] if n["type"].endswith(".set")
           for r in n["parameters"]["assignments"]["assignments"] if "$" in r["value"]]  # fmt: skip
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
            assert held[to] <= plain[to] <= bare[to] <= {s.name for s in measure.steps(w)}
        other = measure._lists(measure.translate(measure.read(_vaguer(data, random.Random(n)))))
        for to in plain:
            assert plain[to] <= other[to], (n, to)
            compared, changed = compared + 1, changed + (plain[to] != other[to])
    assert compared > 12 and changed > 2
