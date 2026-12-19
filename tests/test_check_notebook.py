"""Tests for the lab notebook's check (scripts/check-notebook.py, `add-lab-notebook`).

As with the other guards, the point is the failure path: each test builds a small
corpus in a temporary directory, valid as built, and breaks one rule. No test runs the
git binary: the check's five git questions are answered through pygit2 here, and the
append-only cases build their history with `tests/gitrepo.py`.

Covers the `lab-notebook` requirements "A registration is closed by an entry", "A
closed entry is append-only", "Entries are deployed beside the papers but not
published" (the header and DOI half), the artifact scenario of "An experiment is
recorded in a notebook entry built from its records", and the `paper-corpus`
requirement "A paper never cites the lab notebook".
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pygit2
import pytest

from tests.gitrepo import commit_all, scratch_repo

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location(
        "check_notebook", ROOT / "scripts" / "check-notebook.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = _load()


def _git_show(root: Path, commit: str, rel: str) -> bytes | None:
    try:
        repo = pygit2.Repository(str(root))
        return repo.revparse_single(commit).peel(pygit2.Commit).tree[rel].data
    except (KeyError, ValueError, pygit2.GitError):
        return None


def _is_shallow(root: Path) -> bool:
    try:
        return pygit2.Repository(str(root)).is_shallow
    except pygit2.GitError:
        return True


def _is_ancestor(root: Path, commit: str) -> bool:
    try:
        repo = pygit2.Repository(str(root))
        target = repo.revparse_single(commit).peel(pygit2.Commit).id
        head = repo.head.target
        return target == head or repo.descendant_of(head, target)
    except (KeyError, ValueError, pygit2.GitError):
        return False


def _file_commits(root: Path, rel: str) -> list[str]:
    try:
        repo = pygit2.Repository(str(root))
        if repo.head_is_unborn:
            return []
    except pygit2.GitError:
        return []

    def blob(commit):
        try:
            return commit.tree[rel].id
        except KeyError:
            return None

    changed = [
        str(c.id)
        for c in repo.walk(repo.head.target, pygit2.enums.SortMode.TOPOLOGICAL)
        if blob(c) is not None and all(blob(parent) != blob(c) for parent in c.parents)
    ]
    return list(reversed(changed))


def _paths_ever(root: Path, pattern: str) -> list[str]:
    """Every `notebook/<id>/entry.json` present in any commit on HEAD's history (the
    only pattern the check asks about)."""
    assert pattern == "notebook/*/entry.json"
    try:
        repo = pygit2.Repository(str(root))
        if repo.head_is_unborn:
            return []
    except pygit2.GitError:
        return []
    found = set()
    for commit in repo.walk(repo.head.target, pygit2.enums.SortMode.TOPOLOGICAL):
        try:
            notebook = commit.tree["notebook"]
        except KeyError:
            continue
        for item in repo[notebook.id]:
            if item.type_str == "tree" and "entry.json" in repo[item.id]:
                found.add(f"notebook/{item.name}/entry.json")
    return sorted(found)


@pytest.fixture(autouse=True)
def _git_through_pygit2(monkeypatch):
    monkeypatch.setattr(check, "git_show", _git_show)
    monkeypatch.setattr(check, "is_shallow", _is_shallow)
    monkeypatch.setattr(check, "is_ancestor", _is_ancestor)
    monkeypatch.setattr(check, "file_commits", _file_commits)
    monkeypatch.setattr(check, "paths_ever", _paths_ever)


HEADER = "#align(center)[*This is a lab notebook entry, not a publication.*]\n\n"
BODY = '#let g = json("/dist/x.json")\n\n= Results\n\nIt ran #g.n times.\n'


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _entry(
    root: Path, name: str, *, registrations, artifacts=("/dist/x.json",), source=None, **extra
):
    d = root / "notebook" / name
    _write(d / "entry.typ", source if source is not None else HEADER + BODY)
    meta = {"title": name, "registrations": list(registrations), "artifacts": list(artifacts)}
    meta.update(extra)
    _write(d / "entry.json", json.dumps(meta))
    return d


@pytest.fixture
def corpus(tmp_path):
    """A corpus that passes: the two exempt registrations with their papers' markers,
    and one registration closed by one entry."""
    for reg in check.EXEMPT:
        _write(tmp_path / reg, "{}")
    for exemption in check.EXEMPT.values():
        _write(
            tmp_path / exemption["paper"] / "RECORD.json",
            json.dumps({"status": "published", "doi": exemption["doi"]}),
        )
    _write(tmp_path / "poc/x/cost-registration.json", "{}")
    _write(tmp_path / "citations.bib", "@misc{someone_2025,\n  title = {A thing},\n}\n")
    _write(tmp_path / "papers/05-next/proposal.typ", "= Intro\n\nText.\n")
    _entry(tmp_path, "01-x", registrations=["poc/x/cost-registration.json"])
    _write(tmp_path / "dist/x.json", '{"n": 3}')
    return tmp_path


def problems(root: Path) -> list[str]:
    return check.find_problems(root)


def test_the_valid_corpus_passes(corpus):
    assert problems(corpus) == []


def test_the_real_corpus_passes(monkeypatch):
    """The figure check is left to `make check-notebook`, which builds the artifacts
    first: here `dist/` may be stale or empty, and that is not the corpus's fault."""
    monkeypatch.setattr(check, "figure_problems", lambda *_: [])
    assert problems(ROOT) == []


def test_the_two_real_exemptions_are_the_published_papers_and_pass():
    assert set(check.EXEMPT) == {
        "poc/generation/registration.json",
        "poc/architect/registration.json",
    }
    entries, _ = check.load_entries(ROOT)
    assert check.registration_problems(ROOT, entries) == []


# ── registrations ───────────────────────────────────────────────────


def test_an_unclosed_registration_fails_and_is_named(corpus):
    _write(corpus / "poc/y/registration.json", "{}")
    found = problems(corpus)
    assert len(found) == 1 and found[0].startswith("poc/y/registration.json: no notebook entry")


def test_a_registration_closed_by_two_entries_fails(corpus):
    _entry(corpus, "02-y", registrations=["poc/x/cost-registration.json"])
    assert any("closed more than once" in p for p in problems(corpus))


def test_an_exempt_registration_also_named_by_an_entry_fails(corpus):
    _entry(corpus, "02-y", registrations=["poc/architect/registration.json"])
    assert any(
        p.startswith("poc/architect/registration.json: closed more than once")
        for p in problems(corpus)
    )


def test_an_exemption_whose_paper_has_no_marker_fails(corpus):
    (corpus / "papers/04-architect/RECORD.json").unlink()
    assert any("has no publication marker" in p for p in problems(corpus))


def test_an_exemption_whose_marker_is_not_published_or_names_another_doi_fails(corpus):
    marker = corpus / "papers/03-generation/RECORD.json"
    marker.write_text(
        json.dumps(
            {"status": "draft", "doi": check.EXEMPT["poc/generation/registration.json"]["doi"]}
        )
    )
    assert any("has no publication marker" in p for p in problems(corpus))
    marker.write_text(json.dumps({"status": "published", "doi": "10.5281/zenodo.1"}))
    assert any("has no publication marker" in p for p in problems(corpus))


def test_an_entry_naming_a_file_that_is_not_a_registration_fails(corpus):
    _entry(corpus, "02-y", registrations=["poc/x/notes.json"])
    assert any("is not a registration file" in p for p in problems(corpus))


def test_both_name_forms_count_as_registrations(corpus):
    _write(corpus / "poc/z/registration-two.json", "{}")
    _write(corpus / "poc/z/third-registration.json", "{}")
    found = problems(corpus)
    assert {p.split(":")[0] for p in found} == {
        "poc/z/registration-two.json",
        "poc/z/third-registration.json",
    }


# ── artifacts ───────────────────────────────────────────────────────


def test_an_entry_reading_an_unlisted_path_fails(corpus):
    _entry(
        corpus,
        "01-x",
        registrations=["poc/x/cost-registration.json"],
        source=HEADER + BODY + '#let h = json("/dist/other.json")\n',
    )
    assert any("reads `/dist/other.json`" in p for p in problems(corpus))


def test_a_read_through_another_loader_is_checked_too(corpus):
    _entry(
        corpus,
        "01-x",
        registrations=["poc/x/cost-registration.json"],
        source=HEADER + BODY + '#let h = read("/poc/x/records.json")\n',
    )
    assert any("reads `/poc/x/records.json`" in p for p in problems(corpus))


def test_a_read_whose_path_is_not_a_literal_fails(corpus):
    _entry(
        corpus,
        "01-x",
        registrations=["poc/x/cost-registration.json"],
        source=HEADER + BODY + '#let p = "/dist/x.json"\n#let h = json(p)\n',
    )
    assert any("not a string literal" in p for p in problems(corpus))


def test_a_listed_artifact_that_is_not_generated_fails(corpus):
    _entry(
        corpus,
        "01-x",
        registrations=["poc/x/cost-registration.json"],
        artifacts=["/dist/x.json", "/poc/x/records.json"],
    )
    assert any("not a generated JSON file under /dist/" in p for p in problems(corpus))


# ── the header ──────────────────────────────────────────────────────


def test_an_entry_without_the_header_fails(corpus):
    _entry(corpus, "01-x", registrations=["poc/x/cost-registration.json"], source=BODY)
    assert any("must say" in p for p in problems(corpus))


def test_the_phrase_after_the_first_heading_does_not_count(corpus):
    _entry(corpus, "01-x", registrations=["poc/x/cost-registration.json"], source=BODY + HEADER)
    assert any("must say" in p for p in problems(corpus))


def test_an_entry_carrying_a_doi_fails(corpus):
    stamped = HEADER.replace("]\n", ']\n#link("https://doi.org/10.5281/zenodo.9")\n', 1)
    _entry(corpus, "01-x", registrations=["poc/x/cost-registration.json"], source=stamped + BODY)
    assert any("header carries a DOI" in p for p in problems(corpus))
    _entry(corpus, "01-x", registrations=["poc/x/cost-registration.json"], doi="10.5281/zenodo.9")
    assert any("entry.json: carries a DOI" in p for p in problems(corpus))


# ── append-only once closed ─────────────────────────────────────────


@pytest.fixture
def closed(corpus):
    """The corpus as a repository, with entry 01 closed at its first commit."""
    scratch_repo(corpus)
    commit = commit_all(corpus, "close entry 01")
    meta_path = corpus / "notebook/01-x/entry.json"
    meta = json.loads(meta_path.read_text())
    meta["closed"] = {"commit": commit, "date": "2026-12-19", "artifacts": _hashes(corpus)}
    meta_path.write_text(json.dumps(meta))
    commit_all(corpus, "name the closing commit")
    return corpus


ENTRY = "notebook/01-x/entry.typ"
META = "notebook/01-x/entry.json"


def _hashes(root: Path) -> dict:
    return {"/dist/x.json": check.artifact_hash(root / "dist/x.json")}


def test_a_closed_entry_unchanged_passes(closed):
    assert problems(closed) == []


def test_a_closed_entry_edited_in_place_fails(closed):
    path = closed / ENTRY
    path.write_text(path.read_text().replace("It ran", "It was run"))
    found = problems(closed)
    assert len(found) == 1 and "text before `= Addenda` has changed" in found[0]


def test_a_dated_addendum_appended_passes(closed):
    path = closed / ENTRY
    path.write_text(path.read_text() + "\n= Addenda\n\n== 19 December 2026\n\nA count was wrong.\n")
    assert problems(closed) == []


def test_an_addendum_without_a_date_fails(closed):
    path = closed / ENTRY
    path.write_text(path.read_text() + "\n= Addenda\n\n== A correction\n\nA count was wrong.\n")
    assert any("must begin with its date" in p for p in problems(closed))


def test_an_addendum_inserted_before_the_end_fails(closed):
    path = closed / ENTRY
    text = path.read_text()
    path.write_text(text.replace("= Results", "= Addenda\n\n== 2026-12-19\n\nNote.\n\n= Results"))
    assert any("has changed" in p for p in problems(closed))


def _close(root: Path) -> str:
    """Commit the tree, then record that commit as entry 01's closing one."""
    scratch_repo(root)
    commit = commit_all(root, "close entry 01")
    meta_path = root / "notebook/01-x/entry.json"
    meta = json.loads(meta_path.read_text())
    meta["closed"] = {"commit": commit, "date": "2026-12-19", "artifacts": _hashes(root)}
    meta_path.write_text(json.dumps(meta))
    commit_all(root, "name the closing commit")
    return commit


def test_an_addendum_made_before_closing_changed_fails(corpus):
    path = corpus / ENTRY
    path.write_text(path.read_text() + "\n= Addenda\n\n== 2026-12-19\n\nFirst.\n")
    _close(corpus)
    path.write_text(path.read_text().replace("First.", "Rewritten."))
    assert any("addendum made before or at closing has changed" in p for p in problems(corpus))


def test_an_addendum_committed_after_closing_changed_fails_at_commit_time(closed):
    path = closed / ENTRY
    path.write_text(path.read_text() + "\n= Addenda\n\n== 2026-12-20\n\nFirst.\n")
    commit_all(closed, "an addendum")
    assert problems(closed) == []
    path.write_text(path.read_text().replace("First.", "Rewritten."))
    assert any("addendum committed at HEAD has changed" in p for p in problems(closed))


def test_text_under_addenda_without_a_dated_heading_fails(closed):
    path = closed / ENTRY
    path.write_text(path.read_text() + "\n= Addenda\n\nActually it ran 9 times.\n")
    assert any("must sit under a dated `==` heading" in p for p in problems(closed))


def test_moving_the_closing_commit_to_one_holding_an_edit_fails(closed):
    path = closed / ENTRY
    path.write_text(path.read_text().replace("It ran", "It was run"))
    edited = commit_all(closed, "an edit")
    meta_path = closed / "notebook/01-x/entry.json"
    meta = json.loads(meta_path.read_text())
    meta["closed"]["commit"] = edited
    meta_path.write_text(json.dumps(meta))
    assert any("differs from its first committed value" in p for p in problems(closed))
    commit_all(closed, "move the closing commit")
    assert any("differs from its first committed value" in p for p in problems(closed))


def test_removing_a_committed_closed_field_fails(closed):
    meta_path = closed / "notebook/01-x/entry.json"
    meta = json.loads(meta_path.read_text())
    del meta["closed"]
    meta_path.write_text(json.dumps(meta))
    commit_all(closed, "reopen")
    assert any("has been removed" in p for p in problems(closed))


def test_a_closing_commit_off_the_history_fails(corpus):
    """A dangling commit holding an edit, named when the entry is first closed."""
    repo = scratch_repo(corpus)
    commit_all(corpus, "base")
    path = corpus / ENTRY
    original = path.read_text()
    path.write_text(original.replace("It ran", "It was run"))
    repo.index.add_all()
    repo.index.write()
    sig = pygit2.Signature("t", "t@example.com")
    dangling = repo.create_commit(
        None, sig, sig, "off", repo.index.write_tree(), [repo.head.target]
    )
    meta_path = corpus / "notebook/01-x/entry.json"
    meta = json.loads(meta_path.read_text())
    meta["closed"] = {"commit": str(dangling), "date": "2026-12-19"}
    meta_path.write_text(json.dumps(meta))
    assert any("is not an ancestor of HEAD" in p for p in problems(corpus))


def test_line_endings_do_not_count_as_an_edit(closed):
    path = closed / ENTRY
    path.write_bytes(path.read_text().replace("\n", "\r\n").encode())
    entries, _ = check.load_entries(closed)
    entries[0]["source"] = entries[0]["source"].replace("\n", "\r\n")
    assert check.append_only_problems(closed, entries[0], []) == []


def test_a_closing_commit_that_cannot_be_read_fails_in_a_full_clone(closed):
    meta_path = closed / "notebook/01-x/entry.json"
    meta = json.loads(meta_path.read_text())
    meta["closed"]["commit"] = "0" * 40
    meta_path.write_text(json.dumps(meta))
    assert any("cannot read entry.typ at its closing commit" in p for p in problems(closed))


def test_a_closing_commit_unavailable_in_a_shallow_clone_warns_and_skips(closed, monkeypatch):
    monkeypatch.setattr(check, "git_show", lambda *_: None)
    monkeypatch.setattr(check, "is_shallow", lambda _root: True)
    warnings: list[str] = []
    assert check.find_problems(closed, warnings) == []
    assert warnings and "shallow" in warnings[0]


def test_a_malformed_closed_field_fails(corpus):
    _entry(
        corpus, "01-x", registrations=["poc/x/cost-registration.json"], closed={"commit": "HEAD"}
    )
    assert any("`closed` must give a commit" in p for p in problems(corpus))


# ── no paper cites the notebook ─────────────────────────────────────


def test_a_bib_entry_pointing_into_the_notebook_fails(corpus):
    bib = corpus / "citations.bib"
    bib.write_text(
        bib.read_text()
        + "@misc{grants_entry,\n  url = {https://example.github.io/architecture-as-program/notebook/01-grants/entry.pdf},\n}\n"
    )
    found = problems(corpus)
    assert len(found) == 1 and "`grants_entry` points into the lab notebook" in found[0]


def test_a_paper_naming_a_notebook_path_outside_availability_fails_with_its_line(corpus):
    _write(
        corpus / "papers/05-next/proposal.typ",
        "= Intro\n\nAs notebook/01-x/ records, it ran.\n\n= End\n\n*Availability.* The code.\n",
    )
    found = problems(corpus)
    assert len(found) == 1 and found[0].startswith("papers/05-next/proposal.typ:3:")


def test_a_link_inside_the_availability_paragraph_passes(corpus):
    _write(
        corpus / "papers/05-next/proposal.typ",
        "= End\n\nDone.\n\n*Availability.* The code is in the repository; the record\n"
        'of the runs is at notebook/01-x/ (tag v1).\n\n#bibliography("/citations.bib")\n',
    )
    assert problems(corpus) == []


def test_the_availability_paragraph_ends_at_the_next_heading(corpus):
    _write(
        corpus / "papers/05-next/proposal.typ",
        "*Availability.* See notebook/01-x/.\n\n= Appendix\n\nAnd notebook/01-x/ again.\n",
    )
    found = problems(corpus)
    assert len(found) == 1 and found[0].startswith("papers/05-next/proposal.typ:5:")


# ── found by the adversarial review of strand 1 ─────────────────────


def test_an_underscore_registration_name_counts(corpus):
    _write(corpus / "poc/y/second_registration.json", "{}")
    assert any(
        p.startswith("poc/y/second_registration.json: no notebook entry") for p in problems(corpus)
    )


def test_an_entry_importing_a_file_fails(corpus):
    _entry(
        corpus,
        "01-x",
        registrations=["poc/x/cost-registration.json"],
        source=HEADER + '#import "helper.typ": d\n' + BODY,
    )
    assert any("imports or includes a file" in p for p in problems(corpus))


def test_a_package_import_is_allowed(corpus):
    _entry(
        corpus,
        "01-x",
        registrations=["poc/x/cost-registration.json"],
        source=HEADER + '#import "@preview/tablex:0.0.8": tablex\n' + BODY,
    )
    assert problems(corpus) == []


def test_a_loader_bound_as_a_value_fails(corpus):
    _entry(
        corpus,
        "01-x",
        registrations=["poc/x/cost-registration.json"],
        source=HEADER + BODY + '#let j = json\n#let h = j("/dist/other.json")\n',
    )
    assert any("other than as a direct call" in p for p in problems(corpus))


def test_the_header_phrase_in_a_comment_does_not_count(corpus):
    commented = "// This is a lab notebook entry, not a publication.\n\n"
    _entry(corpus, "01-x", registrations=["poc/x/cost-registration.json"], source=commented + BODY)
    assert any("must say" in p for p in problems(corpus))


@pytest.mark.parametrize(
    "shape",
    [
        "@misc{a,\n  url = {https://x.github.io/notebook/01-x/}\n  }\n",
        "@misc(a,\n  url = {https://x.github.io/notebook/01-x/}\n)\n",
        "@misc{a,\n  note = {one\n}\n  and more},\n  url = {notebook/01-x/},\n}\n",
    ],
    ids=["indented-brace", "parenthesised", "brace-line-in-field"],
)
def test_bib_shapes_that_once_escaped_are_caught(corpus, shape):
    bib = corpus / "citations.bib"
    bib.write_text(bib.read_text() + shape)
    found = problems(corpus)
    assert len(found) == 1 and "`a` points into the lab notebook" in found[0]


def test_the_availability_paragraph_ends_at_a_blank_line(corpus):
    _write(
        corpus / "papers/05-next/proposal.typ",
        "= End\n\n*Availability.* The code.\n\nAs notebook/01-x/ records, it ran.\n",
    )
    found = problems(corpus)
    assert len(found) == 1 and found[0].startswith("papers/05-next/proposal.typ:5:")


def test_a_heading_call_ends_the_availability_paragraph(corpus):
    _write(
        corpus / "papers/05-next/proposal.typ",
        "*Availability.* The code.\n#heading[Appendix]\nSee notebook/01-x/.\n",
    )
    assert any(p.startswith("papers/05-next/proposal.typ:3:") for p in problems(corpus))


def test_a_second_availability_paragraph_fails(corpus):
    _write(
        corpus / "papers/05-next/proposal.typ",
        "= Intro\n\n*Availability.* notebook/01-x/ shows it.\n\n= End\n\n*Availability.* The code.\n",
    )
    assert any("2 Availability paragraphs" in p for p in problems(corpus))


# ── a closed entry's figures (the author, 19 December 2026) ─────────


def test_a_closed_entry_without_artifact_hashes_fails(closed):
    meta = json.loads((closed / META).read_text())
    del meta["closed"]["artifacts"]
    (closed / META).write_text(json.dumps(meta))
    assert any("`closed.artifacts` must give the hash" in p for p in problems(closed))


def test_an_artifact_moved_under_a_closed_entry_fails(closed):
    _write(closed / "dist/x.json", '{"n": 4}')
    assert any("has changed since the entry closed" in p for p in problems(closed))


def test_reformatting_an_artifact_is_not_a_change(closed):
    _write(closed / "dist/x.json", '{\n  "n": 3\n}\n')
    assert problems(closed) == []


def test_an_unbuilt_artifact_warns_unless_required(closed):
    (closed / "dist/x.json").unlink()
    warnings: list[str] = []
    assert check.find_problems(closed, warnings) == []
    assert any("is not built" in w for w in warnings)
    assert any("is not built" in p for p in check.find_problems(closed, [], require_artifacts=True))


def _repin(root: Path) -> None:
    meta = json.loads((root / META).read_text())
    meta["closed"]["artifacts"] = _hashes(root)
    (root / META).write_text(json.dumps(meta))


def test_a_repin_without_a_new_addendum_fails(closed):
    _write(closed / "dist/x.json", '{"n": 4}')
    _repin(closed)
    assert any("re-pinned with no new dated addendum" in p for p in problems(closed))
    commit_all(closed, "re-pin quietly")
    assert any("re-pinned at" in p for p in problems(closed))


def test_a_repin_with_a_dated_addendum_passes(closed):
    _write(closed / "dist/x.json", '{"n": 4}')
    _repin(closed)
    path = closed / ENTRY
    path.write_text(path.read_text() + "\n= Addenda\n\n== 2026-12-20\n\nA record was corrected.\n")
    assert problems(closed) == []
    commit_all(closed, "re-pin with an addendum")
    assert problems(closed) == []


# ── found by the final reviews (task 5.1) ───────────────────────────


@pytest.mark.parametrize(
    "code",
    [
        '#let m = (a: json)\n#let h = (m.a)("/dist/other.json")\n',
        '#let j = json.with("/dist/other.json")\n#let h = j()\n',
        '#{\n  import "helper.typ": s\n}\n',
        '#include ("helper.typ")\n',
    ],
    ids=["dict-alias", "with", "code-mode-import", "parenthesised-include"],
)
def test_evasions_found_in_review_fail(corpus, code):
    _entry(
        corpus, "01-x", registrations=["poc/x/cost-registration.json"], source=HEADER + BODY + code
    )
    assert problems(corpus) != []


def test_prose_mentioning_a_loader_or_a_json_file_passes(corpus):
    prose = "\nThe value was read from a field, and the import of `dist/x.json` is listed.\n"
    _entry(
        corpus, "01-x", registrations=["poc/x/cost-registration.json"], source=HEADER + BODY + prose
    )
    assert problems(corpus) == []


def test_a_notebook_path_inside_a_change_name_is_not_a_notebook_path(corpus):
    _write(
        corpus / "papers/05-next/proposal.typ",
        "= Intro\n\nSee openspec/changes/add-lab-notebook/design.md.\n",
    )
    assert problems(corpus) == []


def test_a_closed_entry_renamed_fails(closed):
    (closed / "notebook/01-x").rename(closed / "notebook/02-x")
    meta = json.loads((closed / "notebook/02-x/entry.json").read_text())
    del meta["closed"]
    (closed / "notebook/02-x/entry.json").write_text(json.dumps(meta))
    commit_all(closed, "rename and reopen")
    assert any("was committed closed and is gone" in p for p in problems(closed))


def test_a_closed_entry_deleted_fails(closed):
    import shutil

    shutil.rmtree(closed / "notebook/01-x")
    _entry(closed, "02-y", registrations=["poc/x/cost-registration.json"])
    commit_all(closed, "delete a closed entry")
    assert any(
        "notebook/01-x/entry.json: this entry was committed closed" in p for p in problems(closed)
    )


def test_a_repin_can_be_answered_by_a_later_addendum(closed):
    _write(closed / "dist/x.json", '{"n": 4}')
    _repin(closed)
    commit_all(closed, "re-pin without its addendum")
    assert any("re-pinned at" in p for p in problems(closed))
    path = closed / ENTRY
    path.write_text(
        path.read_text() + "\n= Addenda\n\n== 2026-12-21\n\nThe record was corrected.\n"
    )
    commit_all(closed, "the addendum, one commit late")
    assert problems(closed) == []


def test_an_impossible_date_fails(closed):
    path = closed / ENTRY
    path.write_text(path.read_text() + "\n= Addenda\n\n== 31 February 2026\n\nNote.\n")
    assert any("must begin with its date" in p for p in problems(closed))


def test_a_top_level_heading_after_the_addenda_fails(closed):
    path = closed / ENTRY
    path.write_text(
        path.read_text() + "\n= Addenda\n\n== 2026-12-20\n\nNote.\n\n= More results\n\nNew.\n"
    )
    assert any("top-level heading after `= Addenda`" in p for p in problems(closed))


def test_the_header_phrase_in_a_block_comment_does_not_count(corpus):
    commented = "/* This is a lab notebook entry, not a publication. */\n\n"
    _entry(corpus, "01-x", registrations=["poc/x/cost-registration.json"], source=commented + BODY)
    assert any("must say" in p for p in problems(corpus))


def test_an_unreadable_artifact_is_reported_not_raised(closed):
    _write(closed / "dist/x.json", "{not json")
    assert any("cannot read as JSON" in p for p in problems(closed))
