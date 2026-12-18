#!/usr/bin/env python3
"""Hold the lab notebook to its rules (`openspec/changes/add-lab-notebook`).

An experiment closes with a lab notebook entry (`notebook/<NN>-<slug>/entry.typ`, with
`entry.json` beside it), never with a paper, and no paper cites an entry
(`notebook/README.md`). This checks the mechanical part of that:

1. **Registrations are closed** (design D3). Every registration file under `poc/` (any
   `.json` whose name contains `registration`) is named by exactly one entry, or is on
   `EXEMPT`, the fixed list of registrations a published paper reports. An exemption
   names its paper and DOI, and fails if that paper's marker does not say it is
   published with that DOI. An entry naming a file that is not a registration fails.
2. **Entries read only what they list.** Every data read in an entry's source (`json`,
   `read`, `yaml`, `toml`, `csv`, `xml`, `cbor`) is a string literal among the
   `artifacts` its `entry.json` lists, and each of those is a generated JSON file under
   `/dist/`. A read whose path is not a literal fails, since it cannot be checked, and
   so does a loader passed or bound as a value (`#let j = json`). An entry is one
   source: it may not `#import` or `#include` a file (a package, `@…`, is allowed).
3. **Entries say what they are.** The source before its first heading, comments
   aside, says "This is a lab notebook entry, not a publication.", and neither that
   header nor `entry.json` carries the entry's own DOI (cited works may show theirs).
4. **A closed entry is append-only** (the author's answer 1). Once `entry.json` names
   `closed.commit`, the entry's text before its `= Addenda` heading must equal that
   commit's, and the addenda there must be unchanged. Everything under `= Addenda` sits
   under a `==` heading that begins with a date. The `closed` field is fixed once
   committed: it must equal the first committed value, may not be removed once
   committed, and must name an ancestor of HEAD. At commit time (the pre-commit hook)
   the addenda committed at HEAD must also be unchanged.
   A closed entry's figures are held too (the author, 19 December 2026): `closed.artifacts`
   gives the canonical-JSON SHA-256 of each artifact it reads (`--hashes <entry>` prints
   them), and the built artifacts must still match. Re-pinning them needs a new dated
   addendum in the same commit. `make build` runs with `--require-artifacts`, after the
   artifacts are built; the pre-commit hook warns where one is not built.
5. **No paper cites the notebook** (design D2). No `citations.bib` entry may name a
   notebook path (`notebook/`, which the deployed URL and a tagged link both contain),
   and no paper source under `papers/` may name one outside its Availability paragraph:
   from a line beginning `*Availability.*` to the next blank line or heading. A paper
   has at most one Availability paragraph.

What it does not do. It cannot tell whether a paper's claim quietly rests on an entry
through prose that names no path ("as recorded"); that stays on review (`/review-
proposal`). It trusts a publication marker, as check-corpus-citations does. The append-
only check compares text, not meaning, and the figure check compares hashes: a re-pin
with an addendum that says nothing useful passes. Addenda made after closing are held
against HEAD only at commit time, so a rewrite of history, or a commit made without the
hook, can change them; CI sees only the tip. It trusts the history it is given:
rewriting history defeats every git-based guard here, as it would check-freeze's. And a
commit that only deletes files does not trigger the pre-commit hook; CI's `make build`
runs the check.

Stdlib-only, like the validator, so the pre-commit hook stays portable. Its git
questions are four functions (`git_show`, `is_shallow`, `is_ancestor`, `file_commits`)
that its test replaces, as check-freeze's are: no test runs the git binary.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# Registrations reported by a published paper, closed by that paper rather than by an
# entry (design D3). Fixed: a new registration closes with an entry.
EXEMPT = {
    "poc/generation/registration.json": {
        "paper": "papers/03-generation",
        "doi": "10.5281/zenodo.24043532",
    },
    "poc/architect/registration.json": {
        "paper": "papers/04-architect",
        "doi": "10.5281/zenodo.24425073",
    },
}
MARKERS = ("PUBLISHED.json", "RECORD.json")

ENTRY_DIR = re.compile(r"^\d{2}-[a-z0-9][a-z0-9-]*$")
HEADER_PHRASE = "This is a lab notebook entry, not a publication."
FIRST_HEADING = re.compile(r"^=\s", re.MULTILINE)
HEADING = re.compile(r"^=+\s")
ADDENDA = re.compile(r"^=[ \t]+Addenda\b.*$", re.MULTILINE)
ADDENDUM = re.compile(r"^==[ \t]+(.*)$", re.MULTILINE)
COMMENT_LINE = re.compile(r"^[ \t]*//.*$", re.MULTILINE)
LOCAL_IMPORT = re.compile(r'#(import|include)\s+"(?!@)')
LOADER_AS_VALUE = re.compile(r"(?:=|\(|,)\s*(json|read|yaml|toml|csv|xml|cbor)\s*(?=[\n,;)\]])")
DATE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}|\d{1,2} (January|February|March|April|May|June|July|August"
    r"|September|October|November|December) \d{4})\b"
)
DOI = re.compile(r"doi\.org|10\.\d{4,9}/", re.IGNORECASE)
COMMIT = re.compile(r"^[0-9a-f]{7,40}$")
READER = re.compile(r"\b(json|read|yaml|toml|csv|xml|cbor)\(")
LITERAL_READ = re.compile(r'\b(?:json|read|yaml|toml|csv|xml|cbor)\(\s*"([^"]*)"\s*[,)]')
NOTEBOOK_PATH = re.compile(r"\bnotebook/")
AVAILABILITY = re.compile(r"^\*Availability\.\*")
HEADING_CALL = re.compile(r"^#heading\b")
BIB_KEY = re.compile(r"@\w+\s*[{(]\s*([^,\s]+)\s*,")


# ── git, through two functions the test replaces ────────────────────


def git_show(root: Path, commit: str, rel: str) -> bytes | None:
    """The bytes of `rel` at `commit`, or None if git cannot give them."""
    result = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=root, capture_output=True)
    return result.stdout if result.returncode == 0 else None


def is_shallow(root: Path) -> bool:
    """True for a shallow clone, or where git cannot say (treated alike: skip)."""
    shallow = subprocess.run(
        ["git", "rev-parse", "--is-shallow-repository"],
        cwd=root,
        capture_output=True,
        text=True,
    )
    return shallow.returncode != 0 or shallow.stdout.strip() == "true"


def is_ancestor(root: Path, commit: str) -> bool:
    """True if `commit` is an ancestor of HEAD (or HEAD itself)."""
    result = subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, "HEAD"], cwd=root, capture_output=True
    )
    return result.returncode == 0


def file_commits(root: Path, rel: str) -> list[str]:
    """The commits that changed `rel`, oldest first, following HEAD's history."""
    result = subprocess.run(
        ["git", "log", "--reverse", "--format=%H", "--", rel],
        cwd=root,
        capture_output=True,
        text=True,
    )
    return result.stdout.split() if result.returncode == 0 else []


# ── reading the notebook ────────────────────────────────────────────


def registration_files(root: Path) -> list[str]:
    poc = root / "poc"
    if not poc.is_dir():
        return []
    found = {
        p.relative_to(root).as_posix()
        for p in poc.rglob("*.json")
        if p.is_file() and "registration" in p.name.lower()
    }
    return sorted(found)


def load_entries(root: Path) -> tuple[list[dict], list[str]]:
    """Each entry's id, metadata and source, and the problems reading them."""
    entries, problems = [], []
    notebook = root / "notebook"
    if not notebook.is_dir():
        return entries, problems
    for d in sorted(p for p in notebook.iterdir() if p.is_dir()):
        where = f"notebook/{d.name}"
        source_path, meta_path = d / "entry.typ", d / "entry.json"
        if not ENTRY_DIR.match(d.name):
            problems.append(f"{where}: an entry directory is named <NN>-<slug>")
        if not source_path.is_file() or not meta_path.is_file():
            problems.append(f"{where}: an entry needs both entry.typ and entry.json")
            continue
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            problems.append(f"{where}/entry.json: not JSON ({e})")
            continue
        if not isinstance(meta, dict):
            problems.append(f"{where}/entry.json: must be an object")
            continue
        for key in ("registrations", "artifacts"):
            value = meta.get(key)
            if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
                problems.append(f"{where}/entry.json: `{key}` must be a list of paths")
                meta[key] = []
        entries.append(
            {"id": d.name, "meta": meta, "source": source_path.read_text(encoding="utf-8")}
        )
    return entries, problems


# ── 1. registrations ────────────────────────────────────────────────


def marker(paper_dir: Path) -> dict | None:
    for name in MARKERS:
        path = paper_dir / name
        if path.is_file():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                return None
    return None


def registration_problems(root: Path, entries: list[dict]) -> list[str]:
    files = registration_files(root)
    claims: dict[str, list[str]] = {f: [] for f in files}
    problems = []
    for entry in entries:
        for reg in entry["meta"]["registrations"]:
            if reg not in claims:
                problems.append(
                    f"notebook/{entry['id']}/entry.json names `{reg}`, which is not a "
                    f"registration file under poc/"
                )
                continue
            claims[reg].append(entry["id"])
    for reg in files:
        closers = [f"notebook/{e}" for e in claims[reg]]
        if reg in EXEMPT:
            closers.append(f"the exemption for {EXEMPT[reg]['paper']}")
        if not closers:
            problems.append(
                f"{reg}: no notebook entry closes this registration. A registered "
                f"experiment closes with an entry that names it in entry.json "
                f"(notebook/README.md)."
            )
        elif len(closers) > 1:
            problems.append(f"{reg}: closed more than once ({', '.join(closers)})")
    for reg, exemption in EXEMPT.items():
        if reg not in claims:
            problems.append(f"{reg}: exempt, but no such registration file exists")
        found = marker(root / exemption["paper"])
        if not found or found.get("status") != "published" or found.get("doi") != exemption["doi"]:
            problems.append(
                f"{reg}: exempt as reported by {exemption['paper']} "
                f"({exemption['doi']}), but that paper has no publication marker "
                f'({" or ".join(MARKERS)} with "status": "published" and that DOI)'
            )
    return problems


# ── 2. artifacts ────────────────────────────────────────────────────


def artifact_problems(entry: dict) -> list[str]:
    where = f"notebook/{entry['id']}"
    listed = entry["meta"]["artifacts"]
    problems = [
        f"{where}/entry.json: artifact `{a}` is not a generated JSON file under /dist/"
        for a in listed
        if not (a.startswith("/dist/") and a.endswith(".json") and ".." not in a)
    ]
    source = entry["source"]
    if LOCAL_IMPORT.search(source):
        problems.append(
            f"{where}/entry.typ: imports or includes a file; an entry is one source, so "
            f"that every read it makes is checked here"
        )
    if LOADER_AS_VALUE.search(source):
        problems.append(
            f"{where}/entry.typ: binds or passes a data loader as a value, so its reads "
            f"cannot be checked against entry.json"
        )
    if len(READER.findall(source)) != len(LITERAL_READ.findall(source)):
        problems.append(
            f"{where}/entry.typ: reads data from a path that is not a string literal, "
            f"which cannot be checked against entry.json"
        )
    for path in LITERAL_READ.findall(source):
        if path not in listed:
            problems.append(
                f"{where}/entry.typ reads `{path}`, which its entry.json does not list "
                f"among its artifacts"
            )
    return problems


# ── 3. the header ───────────────────────────────────────────────────


def header_problems(entry: dict) -> list[str]:
    where = f"notebook/{entry['id']}"
    source = entry["source"]
    first = FIRST_HEADING.search(source)
    header = COMMENT_LINE.sub("", source[: first.start()] if first else source)
    problems = []
    if HEADER_PHRASE not in " ".join(header.split()):
        problems.append(
            f'{where}/entry.typ: its header (before the first heading) must say "{HEADER_PHRASE}"'
        )
    if DOI.search(header):
        problems.append(f"{where}/entry.typ: its header carries a DOI; no entry has one")
    if any("doi" in k.lower() for k in entry["meta"]):
        problems.append(f"{where}/entry.json: carries a DOI; no entry has one")
    return problems


# ── 4. append-only once closed ──────────────────────────────────────


def split_addenda(text: str) -> tuple[str, str]:
    """The text before the `= Addenda` heading, and the heading and all after it."""
    found = ADDENDA.search(text)
    return (text[: found.start()], text[found.start() :]) if found else (text, "")


def _text(data: bytes) -> str:
    return data.decode("utf-8").replace("\r\n", "\n")


def _meta_at(root: Path, commit: str, rel: str) -> dict | None:
    data = git_show(root, commit, rel)
    if data is None:
        return None
    try:
        meta = json.loads(_text(data))
    except json.JSONDecodeError:
        return None
    return meta if isinstance(meta, dict) else None


def closed_history_problems(root: Path, entry: dict) -> list[str]:
    """`closed` is fixed once committed: equal to its first committed value, and never
    removed. A moved closing commit would let an edit become the record."""
    where = f"notebook/{entry['id']}"
    rel = f"{where}/entry.json"
    first = None
    for commit in file_commits(root, rel):
        meta = _meta_at(root, commit, rel)
        if meta and meta.get("closed") is not None:
            first = (commit, meta["closed"])
            break
    if first is None:
        return []  # not yet committed closed: this commit may close it
    commit, value = first
    current = entry["meta"].get("closed")
    if current is None:
        return [f"{rel}: `closed` was committed at {commit[:12]} and has been removed"]
    if _without_hashes(current) != _without_hashes(value):
        return [
            f"{rel}: `closed` differs from its first committed value (at {commit[:12]}); "
            f"a closing commit is fixed once recorded"
        ]
    return repin_problems(root, entry)


def _without_hashes(closed) -> object:
    return (
        {k: v for k, v in closed.items() if k != "artifacts"}
        if isinstance(closed, dict)
        else closed
    )


def _addenda_count(data: bytes | str | None) -> int:
    if data is None:
        return 0
    text = _text(data) if isinstance(data, bytes) else data
    return len(ADDENDUM.findall(split_addenda(text)[1]))


def repin_problems(root: Path, entry: dict) -> list[str]:
    """A closed entry's artifact hashes change only with a new dated addendum, in the
    same commit, saying why its figures moved. Checked over every commit that changed
    `entry.json`, and over the working tree against HEAD."""
    where = f"notebook/{entry['id']}"
    meta_rel, text_rel = f"{where}/entry.json", f"{where}/entry.typ"
    problems = []
    previous = None
    for commit in file_commits(root, meta_rel):
        closed = (_meta_at(root, commit, meta_rel) or {}).get("closed")
        hashes = closed if isinstance(closed, dict) else {}
        moved = previous is not None and hashes.get("artifacts") != previous.get("artifacts")
        if moved and _addenda_count(git_show(root, commit, text_rel)) <= _addenda_count(
            git_show(root, f"{commit}~1", text_rel)
        ):
            problems.append(
                f"{meta_rel}: artifact hashes re-pinned at {commit[:12]} with no new "
                f"dated addendum in that commit"
            )
        if hashes:
            previous = hashes
    head = _meta_at(root, "HEAD", meta_rel)
    head_closed = (head or {}).get("closed")
    now_closed = entry["meta"].get("closed")
    if (
        isinstance(head_closed, dict)
        and isinstance(now_closed, dict)
        and head_closed.get("artifacts") != now_closed.get("artifacts")
        and _addenda_count(entry["source"]) <= _addenda_count(git_show(root, "HEAD", text_rel))
    ):
        problems.append(
            f"{meta_rel}: artifact hashes re-pinned with no new dated addendum beside them"
        )
    return problems


# ── 4b. a closed entry's figures ────────────────────────────────────


def artifact_hash(path: Path) -> str:
    """SHA-256 of the artifact's JSON in canonical form, so formatting cannot move it."""
    data = json.loads(path.read_text(encoding="utf-8"))
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def figure_problems(root: Path, entry: dict, require: bool, warnings: list[str]) -> list[str]:
    """A closed entry records the hash of every artifact it reads; the built artifacts
    must still have them, or the entry's figures have moved under a closed record."""
    where = f"notebook/{entry['id']}"
    closed = entry["meta"].get("closed")
    if not isinstance(closed, dict):
        return []
    hashes = closed.get("artifacts")
    listed = entry["meta"]["artifacts"]
    if not isinstance(hashes, dict) or set(hashes) != set(listed):
        return [
            f"{where}/entry.json: `closed.artifacts` must give the hash of each listed "
            f"artifact (scripts/check-notebook.py --hashes {entry['id']})"
        ]
    problems = []
    for artifact, expected in sorted(hashes.items()):
        path = root / artifact.lstrip("/")
        if not path.is_file():
            message = f"{where}: {artifact} is not built, so its hash cannot be checked"
            (problems if require else warnings).append(message)
        elif artifact_hash(path) != expected:
            problems.append(
                f"{where}: {artifact} has changed since the entry closed, so its figures "
                f"have moved. Re-pin only with a dated addendum saying why."
            )
    return problems


def addenda_problems(where: str, after: str) -> list[str]:
    problems = []
    first_addendum = ADDENDUM.search(after)
    preamble = after[after.find("\n") + 1 : first_addendum.start() if first_addendum else None]
    if after and preamble.strip():
        problems.append(
            f"{where}/entry.typ: text under `= Addenda` must sit under a dated `==` heading"
        )
    for title in ADDENDUM.findall(after):
        if not DATE.match(title.strip()):
            problems.append(
                f"{where}/entry.typ: addendum `{title.strip()}` must begin with its date"
            )
    return problems


def append_only_problems(root: Path, entry: dict, warnings: list[str]) -> list[str]:
    where = f"notebook/{entry['id']}"
    rel = f"{where}/entry.typ"
    closed = entry["meta"].get("closed")
    if closed is not None and (
        not isinstance(closed, dict)
        or not COMMIT.match(str(closed.get("commit", "")))
        or not DATE.match(str(closed.get("date", "")))
    ):
        return [f"{where}/entry.json: `closed` must give a commit (hex) and a date"]
    if is_shallow(root):
        if closed is not None:
            warnings.append(f"{where}: shallow checkout; the append-only check is skipped")
        return []
    problems = closed_history_problems(root, entry)
    if closed is None:
        return problems
    old_bytes = git_show(root, closed["commit"], rel)
    if old_bytes is None:
        return [
            *problems,
            f"{where}: cannot read entry.typ at its closing commit {closed['commit']}",
        ]
    if not is_ancestor(root, closed["commit"]):
        problems.append(
            f"{where}/entry.json: the closing commit {closed['commit']} is not an ancestor of HEAD"
        )
    now = entry["source"].replace("\r\n", "\n")
    old_before, old_after = split_addenda(_text(old_bytes))
    now_before, now_after = split_addenda(now)
    # Trailing whitespace is not content: appending the heading adds a blank line.
    if now_before.rstrip() != old_before.rstrip():
        problems.append(
            f"{rel}: closed at {closed['commit']}, but its text before `= Addenda` has "
            f"changed. A closed entry changes only by dated addenda at its end."
        )
    if not now_after.startswith(old_after):
        problems.append(f"{rel}: an addendum made before or at closing has changed")
    # Addenda committed since closing, held against HEAD (bites at commit time).
    head_meta = _meta_at(root, "HEAD", f"{where}/entry.json")
    head_bytes = git_show(root, "HEAD", rel)
    if head_meta and head_meta.get("closed") is not None and head_bytes is not None:
        _, head_after = split_addenda(_text(head_bytes))
        if not now_after.startswith(head_after):
            problems.append(f"{rel}: an addendum committed at HEAD has changed")
    return problems + addenda_problems(where, now_after)


# ── 5. no paper cites the notebook ──────────────────────────────────


def citation_problems(root: Path) -> list[str]:
    problems = []
    bib = root / "citations.bib"
    if bib.is_file():
        key = None
        for number, line in enumerate(bib.read_text(encoding="utf-8").splitlines(), 1):
            found = BIB_KEY.search(line)
            if found:
                key = found.group(1)
            if NOTEBOOK_PATH.search(line):
                problems.append(
                    f"citations.bib:{number}: `{key}` points into the lab notebook. A paper "
                    f"never cites an entry; it may link one in its Availability paragraph."
                )
    papers = root / "papers"
    sources = (
        sorted(p for p in papers.rglob("*.typ") if "dist" not in p.parts) if papers.is_dir() else []
    )
    for source in sources:
        name = source.relative_to(root).as_posix()
        in_availability = False
        markers = 0
        for number, line in enumerate(source.read_text(encoding="utf-8").splitlines(), 1):
            stripped = line.strip()
            if not stripped or HEADING.match(stripped) or HEADING_CALL.match(stripped):
                in_availability = False
            elif AVAILABILITY.match(stripped):
                in_availability = True
                markers += 1
            if NOTEBOOK_PATH.search(line) and not in_availability:
                problems.append(
                    f"{name}:{number}: names a notebook path outside its Availability "
                    f"paragraph. A paper restates what it uses and may link an entry only there."
                )
        if markers > 1:
            problems.append(f"{name}: has {markers} Availability paragraphs; a paper has one")
    return problems


# ── the whole check ─────────────────────────────────────────────────


def find_problems(
    root: Path = REPO_ROOT, warnings: list[str] | None = None, require_artifacts: bool = False
) -> list[str]:
    warnings = [] if warnings is None else warnings
    entries, problems = load_entries(root)
    problems += registration_problems(root, entries)
    for entry in entries:
        problems += artifact_problems(entry)
        problems += header_problems(entry)
        problems += append_only_problems(root, entry, warnings)
        problems += figure_problems(root, entry, require_artifacts, warnings)
    problems += citation_problems(root)
    return problems


def main(argv: list[str]) -> int:
    if argv[:1] == ["--hashes"] and len(argv) == 2:
        entries, _ = load_entries(REPO_ROOT)
        entry = next((e for e in entries if e["id"] == argv[1]), None)
        if entry is None:
            print(f"check-notebook: no entry {argv[1]}", file=sys.stderr)
            return 2
        hashes = {a: artifact_hash(REPO_ROOT / a.lstrip("/")) for a in entry["meta"]["artifacts"]}
        print(json.dumps(hashes, indent=2))
        return 0
    if argv not in ([], ["--require-artifacts"]):
        print("usage: check-notebook.py [--require-artifacts | --hashes <entry>]", file=sys.stderr)
        return 2
    warnings: list[str] = []
    problems = find_problems(REPO_ROOT, warnings, require_artifacts=bool(argv))
    for warning in warnings:
        print(f"check-notebook: warning: {warning}", file=sys.stderr)
    if problems:
        print("check-notebook: failed", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 1
    entries, _ = load_entries(REPO_ROOT)
    closed = sum(1 for e in entries if e["meta"].get("closed"))
    regs = registration_files(REPO_ROOT)
    print(
        f"check-notebook: {len(entries)} entries ({closed} closed); {len(regs)} "
        f"registrations, each closed once ({len(EXEMPT)} by a published paper); "
        f"no paper cites the notebook."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
