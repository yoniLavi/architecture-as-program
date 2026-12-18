#!/usr/bin/env python3
"""Hold the lab notebook to its rules (`openspec/changes/add-lab-notebook`).

An experiment closes with a lab notebook entry (`notebook/<NN>-<slug>/entry.typ`, with
`entry.json` beside it), never with a paper, and no paper cites an entry
(`notebook/README.md`). This checks the mechanical part of that:

1. **Registrations are closed** (design D3). Every registration file under `poc/`
   (`registration*.json`, `*-registration.json`) is named by exactly one entry, or is on
   `EXEMPT`, the fixed list of registrations a published paper reports. An exemption
   names its paper and DOI, and fails if that paper's marker does not say it is
   published with that DOI. An entry naming a file that is not a registration fails.
2. **Entries read only what they list.** Every data read in an entry's source (`json`,
   `read`, `yaml`, `toml`, `csv`, `xml`, `cbor`) is a string literal among the
   `artifacts` its `entry.json` lists, and each of those is a generated JSON file under
   `/dist/`. A read whose path is not a literal fails, since it cannot be checked.
3. **Entries say what they are.** The source before its first heading says "This is a
   lab notebook entry, not a publication.", and neither it nor `entry.json` carries a
   DOI.
4. **A closed entry is append-only** (the author's answer 1). Once `entry.json` names
   `closed.commit`, the entry's text before its `= Addenda` heading must equal that
   commit's, earlier addenda must be unchanged, and each addendum (a `==` heading under
   `= Addenda`) must begin with a date.
5. **No paper cites the notebook** (design D2). No `citations.bib` entry may name a
   notebook path (`notebook/`, which the deployed URL and a tagged link both contain),
   and no paper source under `papers/` may name one outside its Availability paragraph:
   from a line beginning `*Availability.*` to the next heading.

What it does not do. It cannot tell whether a paper's claim quietly rests on an entry
through prose that names no path ("as recorded"); that stays on review
(`/review-proposal`). It trusts a publication marker, as check-corpus-citations does.
The append-only check compares text, not meaning, and trusts `entry.json`: an entry
whose `closed` field is removed is unguarded again, which only review of the diff sees.

Stdlib-only, like the validator, so the pre-commit hook stays portable. Its git
questions are two functions (`git_show`, `is_shallow`) that its test replaces, as
check-freeze's are: no test runs the git binary.
"""

from __future__ import annotations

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
BIB_ENTRY = re.compile(r"@\w+\s*\{\s*([^,\s]+)\s*,(.*?)\n\}", re.DOTALL)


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


# ── reading the notebook ────────────────────────────────────────────


def registration_files(root: Path) -> list[str]:
    poc = root / "poc"
    if not poc.is_dir():
        return []
    found = {
        p.relative_to(root).as_posix()
        for p in poc.rglob("*.json")
        if p.is_file()
        and (p.name.startswith("registration") or p.name.endswith("-registration.json"))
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
    header = source[: first.start()] if first else source
    problems = []
    if HEADER_PHRASE not in header:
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


def append_only_problems(root: Path, entry: dict, warnings: list[str]) -> list[str]:
    where = f"notebook/{entry['id']}"
    closed = entry["meta"].get("closed")
    if closed is None:
        return []
    if (
        not isinstance(closed, dict)
        or not COMMIT.match(str(closed.get("commit", "")))
        or not DATE.match(str(closed.get("date", "")))
    ):
        return [f"{where}/entry.json: `closed` must give a commit (hex) and a date"]
    old_bytes = git_show(root, closed["commit"], f"{where}/entry.typ")
    if old_bytes is None:
        if is_shallow(root):
            warnings.append(f"{where}: closing commit unavailable (shallow checkout?); skipped")
            return []
        return [f"{where}: cannot read entry.typ at its closing commit {closed['commit']}"]
    old_before, old_after = split_addenda(old_bytes.decode("utf-8"))
    now_before, now_after = split_addenda(entry["source"])
    problems = []
    # Trailing whitespace is not content: appending the heading adds a blank line.
    if now_before.rstrip() != old_before.rstrip():
        problems.append(
            f"{where}/entry.typ: closed at {closed['commit']}, but its text before "
            f"`= Addenda` has changed. A closed entry changes only by dated addenda at "
            f"its end."
        )
    if not now_after.startswith(old_after):
        problems.append(f"{where}/entry.typ: an addendum made before or at closing has changed")
    for title in ADDENDUM.findall(now_after):
        if not DATE.match(title.strip()):
            problems.append(
                f"{where}/entry.typ: addendum `{title.strip()}` must begin with its date"
            )
    return problems


# ── 5. no paper cites the notebook ──────────────────────────────────


def citation_problems(root: Path) -> list[str]:
    problems = []
    bib = root / "citations.bib"
    if bib.is_file():
        for key, body in BIB_ENTRY.findall(bib.read_text(encoding="utf-8")):
            if NOTEBOOK_PATH.search(body):
                problems.append(
                    f"citations.bib: `{key}` points into the lab notebook. A paper never "
                    f"cites an entry; it may link one in its Availability paragraph."
                )
    papers = root / "papers"
    sources = (
        sorted(p for p in papers.rglob("*.typ") if "dist" not in p.parts) if papers.is_dir() else []
    )
    for source in sources:
        in_availability = False
        for number, line in enumerate(source.read_text(encoding="utf-8").splitlines(), 1):
            stripped = line.lstrip()
            if HEADING.match(stripped):
                in_availability = False
            elif AVAILABILITY.match(stripped):
                in_availability = True
            if NOTEBOOK_PATH.search(line) and not in_availability:
                problems.append(
                    f"{source.relative_to(root).as_posix()}:{number}: names a notebook path "
                    f"outside its Availability paragraph. A paper restates what it uses "
                    f"and may link an entry only there."
                )
    return problems


# ── the whole check ─────────────────────────────────────────────────


def find_problems(root: Path = REPO_ROOT, warnings: list[str] | None = None) -> list[str]:
    warnings = [] if warnings is None else warnings
    entries, problems = load_entries(root)
    problems += registration_problems(root, entries)
    for entry in entries:
        problems += artifact_problems(entry)
        problems += header_problems(entry)
        problems += append_only_problems(root, entry, warnings)
    problems += citation_problems(root)
    return problems


def main() -> int:
    warnings: list[str] = []
    problems = find_problems(REPO_ROOT, warnings)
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
    raise SystemExit(main())
