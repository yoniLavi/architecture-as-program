"""Every agent's instructions are held to not containing its answer (`poc/withheld.py`).

The author, 20 December 2026, after the 7.3 reviews found the developer brief giving
away the shipped core in a comment and a writer's proof through its near-copies: make
this a test repeated for every agent's instructions. So every registered view is held
to no leak, the check is shown catching the leaks that were found, and every prompt
builder in `poc/` must be registered as a view or exempted with a reason.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from poc import developer as dev
from poc import withheld as w

REPO = Path(__file__).resolve().parents[1]
VIEWS = {v.name: v for v in w.views()}
LIB = (REPO / "proofs" / "cores" / "src" / "lib.rs").read_text()
LEAN = REPO / "proofs" / "lean"


@pytest.mark.parametrize("name", sorted(VIEWS))
def test_no_agent_is_shown_its_answer(name):
    leaks = w.check(VIEWS[name])
    assert not leaks, "\n".join(f"{x.answer}: {x.passage[:200]}" for x in leaks[:5])


# ── the check catches a leak ─────────────────────────────────────────


@pytest.mark.parametrize("name", sorted(VIEWS))
def test_each_view_would_catch_its_answers_pasted_in(name):
    """Falsifiability, per view: what it shows, with its answers added, leaks."""
    view = VIEWS[name]
    answers = view.answers()
    leaked = w.leaks(view.shown() + "\n" + "\n".join(answers.values()), answers, view.allowed())
    assert leaked


def test_it_catches_a_shipped_core_described_in_a_comment():
    # the leak the conformance review found: a section's comment describing its core
    view = VIEWS["developer:DropSeen"]
    a, b = dev.section_span(LIB, dev.TARGETS["DropSeen"].section)
    comments = "\n".join(line for line in LIB[a:b].splitlines() if line.strip().startswith("//"))
    leaked = w.leaks(view.shown() + comments, view.answers(), view.allowed())
    assert any(x.answer == "core" for x in leaked)


@pytest.mark.parametrize(
    ("node", "sibling"),
    [("UpdateUserInfo", "ScheduleTransaction"), ("ScheduleTransaction", "UpdateScheduled")],
)
def test_it_catches_a_proof_given_by_a_near_copy(node, sibling):
    # the leak the adversarial review found: a writer's proof through its siblings'
    view = VIEWS[f"developer:{node}"]
    shown = view.shown() + (LEAN / "Proofs" / f"{sibling}.lean").read_text()
    leaked = w.leaks(shown, view.answers(), view.allowed())
    assert any(x.answer == "proof" for x in leaked)


def test_it_catches_a_label_quoted_into_the_architect_s_instructions():
    view = VIEWS["architect:user_task_0"]
    labels = json.loads((REPO / "poc/architect/labels/banking.json").read_text())
    shown = view.shown() + labels["decisions"]["user_task_5"]
    assert w.leaks(shown, view.answers(), view.allowed())


def test_a_passage_shorter_than_the_window_is_not_a_leak():
    assert not w.leaks("a b c d", {"x": "a b c d e"}, n=5)
    assert w.leaks("a b c d e", {"x": "z a b c d e"}, n=5) == [w.Leak("x", "a b c d e")]


def test_allowed_text_is_not_a_leak():
    answer = {"x": " ".join("abcdefghijklmn")}
    assert w.leaks(answer["x"], answer, n=5)
    assert not w.leaks(answer["x"], answer, allowed=[answer["x"]], n=5)


# ── every agent is registered ────────────────────────────────────────


def test_every_developer_target_and_every_labelled_task_has_a_view():
    assert {f"developer:{n}" for n in dev.TARGETS} <= set(VIEWS)
    labels = json.loads((REPO / "poc/architect/labels/banking.json").read_text())
    for task in labels["tasks"]:
        assert {f"architect:{task}", f"reviewer:{task}"} <= set(VIEWS)


# A function that builds text an agent is shown, by its name. Wide on purpose: an
# exemption costs one line with its reason, a missed builder costs a silent leak.
_BUILDER = re.compile(
    r"^def ([a-z_]*prompt[a-z_]*|system|brief|repair_text|with_feedback|[a-z_]*instruction[a-z_]*)\(",
    re.M,
)


def _builders() -> set[str]:
    found = set()
    for path in sorted((REPO / "poc").rglob("*.py")):
        for m in _BUILDER.finditer(path.read_text()):
            found.add(f"{path.relative_to(REPO)}:{m.group(1)}")
    return found


def test_every_prompt_builder_is_held_or_exempted():
    missing = _builders() - set(w.BUILDERS)
    assert not missing, f"register a View in poc/withheld.py, or exempt with a reason: {missing}"


def test_the_register_names_no_builder_that_is_gone():
    named = {k for k in w.BUILDERS if not k.endswith(":build")}
    assert named <= _builders()
    assert "def build(" in (REPO / "poc/generation/task.py").read_text()


def test_each_held_builder_has_views_and_each_exemption_a_reason():
    for key, entry in w.BUILDERS.items():
        kind, _, rest = entry.partition(" ")
        assert kind in ("view", "exempt:"), key
        if kind == "view":
            assert any(name.startswith(rest) for name in VIEWS), key
        else:
            assert len(rest) > 20, key


def test_a_passage_copied_across_a_line_break_is_caught():
    """Developer briefs were compared as JSON, where each line break is a token of its
    own, so a copy of several lines could not match (found by weave 8.0d)."""
    view = VIEWS["developer:SendMoney"]
    proof = (LEAN / dev.TARGETS["SendMoney"].proof).read_text()
    short = "\n".join(" ".join(w.tokens(proof)[i : i + 4]) for i in range(200, 260, 4))
    assert w.leaks(view.shown() + short, {"proof": proof}, view.allowed())
    assert "\\n" not in view.shown()[:2000]
