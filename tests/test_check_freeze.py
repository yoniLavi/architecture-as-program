"""Tests for the published-paper half of the freeze guard (scripts/check-freeze.py).

As with the hedge guard, the point is the failure path: a guard that only ever
passes is indistinguishable from none. Each test copies a published paper's real
marker and stored artifacts into a temporary directory and damages one thing, for
every published paper: Paper 1, frozen (PUBLISHED.json), and Papers 2 and 3,
versioned (RECORD.json).

Covers the `paper-corpus` requirement added by `mark-published-papers` and widened
by `serve-published-papers`:
  - A published paper is served from its published artifacts
"""

import hashlib
import importlib.util
import json
import shutil
from pathlib import Path

import pygit2
import pytest

ROOT = Path(__file__).resolve().parent.parent
PAPER = ROOT / "papers" / "01-vision"


def _load():
    spec = importlib.util.spec_from_file_location(
        "check_freeze", ROOT / "scripts" / "check-freeze.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_freeze = _load()


PUBLISHED = [ROOT / p for p in check_freeze.PUBLISHED_PAPERS]


def _marker_name(paper_dir: Path) -> str:
    return next(n for n in check_freeze.MARKERS if (paper_dir / n).exists())


@pytest.fixture(params=PUBLISHED, ids=lambda p: p.name)
def paper(request, tmp_path):
    """A copy of one published paper's marker and store, safe to damage."""
    name = _marker_name(request.param)
    shutil.copy(request.param / name, tmp_path / name)
    shutil.copytree(request.param / "published", tmp_path / "published")
    return tmp_path


def test_every_published_paper_is_guarded():
    """Every paper whose marker says it is published is in the guard's list, so a
    paper published later is held to its store the day its marker is committed."""
    marked = {
        d.relative_to(ROOT).as_posix()
        for d in (ROOT / "papers").iterdir()
        for name in check_freeze.MARKERS
        if (d / name).is_file() and json.loads((d / name).read_text()).get("status") == "published"
    }
    assert marked == set(check_freeze.PUBLISHED_PAPERS)
    assert {
        "papers/01-vision",
        "papers/02-demonstrator",
        "papers/03-generation",
        "papers/04-architect",
    } <= marked


def test_a_missing_record_file_fails_even_if_unlisted(paper):
    """The record PDF is checked by name from record_file, not only via artifacts."""
    marker_path = paper / _marker_name(paper)
    marker = json.loads(marker_path.read_text())
    pdf = marker["record_file"]["path"]
    (paper / "published" / pdf).unlink()
    del marker["artifacts"][pdf]
    marker_path.write_text(json.dumps(marker))
    problems = check_freeze.published_problems(paper)
    assert any("record's file is missing" in p for p in problems)


@pytest.mark.parametrize("real", PUBLISHED, ids=lambda p: p.name)
def test_the_real_published_paper_passes(real):
    assert check_freeze.published_problems(real) == []


@pytest.mark.parametrize("real", PUBLISHED, ids=lambda p: p.name)
def test_every_listed_artifact_is_guarded(real):
    """The marker covers every file served for the paper, figures included."""
    marker = json.loads((real / _marker_name(real)).read_text())
    served = {
        p.relative_to(real / "published").as_posix()
        for p in (real / "published").rglob("*")
        if p.is_file()
    }
    assert set(marker["artifacts"]) == served
    assert marker["record_file"]["path"] in marker["artifacts"]


def test_an_altered_artifact_fails(paper):
    html = paper / "published" / "proposal.html"
    html.write_bytes(html.read_bytes() + b"\n")
    problems = check_freeze.published_problems(paper)
    assert any("proposal.html" in p and "SHA-256" in p for p in problems)


def test_a_missing_artifact_fails(paper):
    (paper / "published" / "proposal.md").unlink()
    problems = check_freeze.published_problems(paper)
    assert any("proposal.md" in p and "missing" in p for p in problems)


def test_an_unlisted_file_fails(paper):
    (paper / "published" / "extra.md").write_text("added later\n")
    problems = check_freeze.published_problems(paper)
    assert any("extra.md" in p and "not listed" in p for p in problems)


def test_a_rehashed_but_replaced_pdf_still_fails_on_the_record_md5(paper):
    """Updating the SHA-256 to match a new PDF is not enough: the served PDF must
    still be the file the publication record holds."""
    marker_path = paper / _marker_name(paper)
    marker = json.loads(marker_path.read_text())
    pdf = paper / "published" / marker["record_file"]["path"]
    pdf.write_bytes(pdf.read_bytes() + b"%rebuilt\n")
    marker["artifacts"][pdf.name] = hashlib.sha256(pdf.read_bytes()).hexdigest()
    marker_path.write_text(json.dumps(marker))
    problems = check_freeze.published_problems(paper)
    assert any("publication record" in p for p in problems)


def test_a_missing_marker_fails(paper):
    (paper / _marker_name(paper)).unlink()
    assert check_freeze.published_problems(paper)


def test_two_markers_fail(paper):
    """One marker per paper, so the guard never has to choose which one to trust."""
    for name in check_freeze.MARKERS:
        if not (paper / name).exists():
            shutil.copy(paper / _marker_name(paper), paper / name)
    problems = check_freeze.published_problems(paper)
    assert any("exactly one marker" in p for p in problems)


def test_a_marker_listing_nothing_fails(paper):
    marker_path = paper / _marker_name(paper)
    marker = json.loads(marker_path.read_text())
    marker["artifacts"] = {}
    marker_path.write_text(json.dumps(marker))
    problems = check_freeze.published_problems(paper)
    assert any("lists no artifacts" in p for p in problems)


# The source half. A history rewrite once left FREEZE_REF naming a commit no fresh
# clone had, and the guard skipped itself there without failing.


# The suite may not run the git binary (tests/conftest.py), so the guard's git
# questions are answered here through pygit2. The stand-ins read FREEZE_REF when
# called, so a test that re-points it is honoured.

REPO = pygit2.Repository(str(ROOT))


def _object(spec: str):
    try:
        return REPO.revparse_single(spec)
    except (KeyError, ValueError, pygit2.GitError):
        return None


def _git_show(ref_path: str) -> bytes | None:
    blob = _object(f"{check_freeze.FREEZE_REF}:{ref_path}")
    return blob.data if isinstance(blob, pygit2.Blob) else None


def _has_freeze_commit(_root) -> bool:
    return _object(f"{check_freeze.FREEZE_REF}:papers/01-vision/proposal.typ") is not None


def _freeze_commit_reachable(_root) -> bool:
    freeze = _object(check_freeze.FREEZE_REF)
    if freeze is None:
        return False
    head = REPO.head.target
    return freeze.id == head or REPO.descendant_of(head, freeze.id)


def _is_shallow(_root=ROOT) -> bool:
    return REPO.is_shallow


@pytest.fixture(autouse=True)
def _git_through_pygit2(monkeypatch):
    monkeypatch.setattr(check_freeze, "git_show", _git_show)
    monkeypatch.setattr(check_freeze, "has_freeze_commit", _has_freeze_commit)
    monkeypatch.setattr(check_freeze, "freeze_commit_reachable", _freeze_commit_reachable)
    monkeypatch.setattr(check_freeze, "is_shallow", _is_shallow)


def test_the_marker_and_the_guard_name_the_same_commit():
    marker = json.loads((PAPER / "PUBLISHED.json").read_text())
    assert marker["source_commit"] == check_freeze.FREEZE_REF


@pytest.mark.skipif(_is_shallow(), reason="a shallow checkout cannot see the freeze commit")
def test_the_freeze_commit_is_reachable_from_head():
    assert _has_freeze_commit(ROOT)
    assert _freeze_commit_reachable(ROOT)


@pytest.mark.skipif(_is_shallow(), reason="a shallow checkout skips by design")
def test_the_guard_passes_on_this_clone(capsys):
    assert check_freeze.main() == 0, capsys.readouterr().err


@pytest.mark.skipif(_is_shallow(), reason="a shallow checkout skips by design")
def test_an_unreachable_freeze_commit_fails_in_a_full_clone(monkeypatch, capsys):
    monkeypatch.setattr(check_freeze, "FREEZE_REF", "0" * 40)
    assert check_freeze.main() == 1
    assert "not reachable from HEAD" in capsys.readouterr().err
