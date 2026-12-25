"""The second coverage run's steps over one set (second-coverage-run, group 3).

Seeding and observing are entry 02's (`poc/seeder.py`, `poc/observe.py`). Then:

- **count** (`count`, design D5): the functions and defects in each family, and nothing
  about what a statement covers. It is recorded, and committed, before any is classified;
- **classify** (`classify`): every silent and loud defect under V0 and under V1, on the
  same observations, and the hold-out (R4) beside them. It refuses without the count.

**Families** are `vocabulary.sent_family`'s: a value passed through is one a body sent.

**Hold-out.** Each node's typed cases are split in two by a registered seed. The strongest
statable specification is fitted on the reference's first half. An atom that the reference
itself breaks on the second half was true only of the cases tried. Defects are then judged
on the first half alone, by every fitted atom and again by those that survived: what only
the first covers rests on atoms that fail. A defect that shows in no case of the first half
is counted apart, and not as uncovered.
"""

from __future__ import annotations

import argparse
import functools
import json
import random
import sys
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import belief, repo_git, sets, widened
from . import observe as o
from . import vocabulary as v

HOLDOUT_SEED = 20261225
Families = Callable[[str, bool], str]


def halves(key: str, n: int, seed: int = HOLDOUT_SEED) -> tuple[tuple[int, ...], tuple[int, ...]]:
    """The cases a node's specification is fitted on, and those it is checked on."""
    index = list(range(n))
    random.Random(f"{seed}:{key}").shuffle(index)
    cut = (n + 1) // 2
    return tuple(sorted(index[:cut])), tuple(sorted(index[cut:]))


@dataclass
class Subject:
    """One node, its reference on its typed cases, and what may be said of it."""

    key: str
    node: v.Node  # as V0 sees it
    wide: v.Node  # as V1 does
    reference: list[v.View]
    content: bool = False
    service: bool = False
    # The run-time check, passed in so that a disabled one shows as `stated-missed` (R5).
    enforced: Callable[[v.Node, v.View], bool] = v._enforced
    svs: dict[str, list[v.Atom]] = field(init=False)
    fit: tuple[int, ...] = field(init=False)
    fitted: dict[str, list[v.Atom]] = field(init=False)
    failed: dict[str, list[v.Atom]] = field(init=False)

    def __post_init__(self) -> None:
        self.fit, check = halves(self.key, len(self.reference))
        self.svs = {w: v.strongest(n, self.reference) for w, n in self.nodes().items()}
        first, second = ([self.reference[i] for i in half] for half in (self.fit, check))
        self.fitted = {w: v.strongest(n, first) for w, n in self.nodes().items()}
        self.failed = {
            w: [a for a in atoms if v.violations(a, second)[1]] for w, atoms in self.fitted.items()
        }

    def nodes(self) -> dict[str, v.Node]:
        return {v.V0: self.node, v.V1: self.wide}

    @property
    def families(self) -> Families:
        return functools.partial(v.sent_family, service=self.service)

    def silent(self, got: Sequence[v.View]) -> set[str]:
        """The families a body's silent cases show in: what the count reads."""
        return {
            self.families(part, self.content)
            for r, g in zip(self.reference, got, strict=True)
            if not v.stops_short(r.obs, g.obs)
            for part in o.differences(r.obs.view("all"), g.obs.view("all"))
        }

    def judge(self, got: Sequence[v.View], version: str) -> dict[str, dict | None]:
        return v.judge(self.nodes()[version], self.reference, got, self.svs[version],
                       self.enforced, content=self.content, families=self.families)  # fmt: skip

    def held_out(self, got: Sequence[v.View], version: str) -> dict[str, dict | None]:
        """The defect on the fitted half alone, by every fitted atom and by the survivors."""
        first, mine = ([x[i] for i in self.fit] for x in (self.reference, got))
        survive = [a for a in self.fitted[version] if a not in self.failed[version]]
        node = self.nodes()[version]
        return {
            name: v.judge(node, first, mine, atoms, content=self.content,
                          families=self.families)["silent"]
            for name, atoms in (("fitted", self.fitted[version]), ("survivors", survive))
        }  # fmt: skip


# A mutant: its record, and what it did at each node of each subject that links it.
Mutant = tuple[dict, dict[str, list[tuple[Subject, list[v.View]]]]]


def count(mutants: Iterator[Mutant], log=sys.stderr) -> dict:
    """Functions and defects per family. It holds no class, no atom and no coverage."""
    seen: dict[str, dict[str, int]] = {}
    silent: dict[str, int] = {}
    loud = 0
    for m, callers in mutants:
        found = {f for nodes in callers.values() for s, got in nodes for f in s.silent(got)}
        function = f"{m['unit']}::{m['function']}"
        if found:
            silent[function] = silent.get(function, 0) + 1
        else:
            loud += 1
        for f in found:
            by = seen.setdefault(f, {})
            by[function] = by.get(function, 0) + 1
        print(f"counted {m['unit']} {m['function']}", file=log, flush=True)
    return {
        "silent": {"functions": len(silent), "defects": sum(silent.values())},
        "loud": {"defects": loud},
        "families": {
            f: {"functions": len(by), "defects": sum(by.values()), "by_function": by}
            for f, by in sorted(seen.items())
        },
    }


def classify(mutants: Iterator[Mutant], subjects: Sequence[Subject], log=sys.stderr,
             believe: Callable[[Sequence[dict]], dict] | None = None) -> dict:  # fmt: skip
    """Every defect under both versions, and what rests on an atom that fails hold-out."""
    rows: dict[str, list[dict]] = {w: [] for w in v.VERSIONS}
    held: dict[str, list[dict]] = {w: [] for w in v.VERSIONS}
    for m, callers in mutants:
        about = {k: m[k] for k in ("id", "unit", "function", "name")}
        for w in v.VERSIONS:
            made = {}
            for c, nodes in callers.items():
                found = [s.judge(got, w) for s, got in nodes]
                made[c] = {
                    side: _over([f[side] for f in found if f[side]]) for side in ("silent", "loud")
                }
            made = {c: x for c, x in made.items() if x["silent"] or x["loud"]}
            row = {**about, "callers": made, **v.attribute(made)}
            rows[w].append(row)
            if row["side"] == "silent":
                pairs = [s.held_out(got, w) for nodes in callers.values() for s, got in nodes]
                both = {n: [p[n] for p in pairs if p[n]] for n in ("fitted", "survivors")}
                held[w].append({**about, **{
                    n: v._highest(found)["class"] if found else None for n, found in both.items()
                }})  # fmt: skip
        print(f"{m['unit']:24} " + " ".join(f"{w} {rows[w][-1]['class']}" for w in v.VERSIONS),
              file=log, flush=True)  # fmt: skip
    return {
        "versions": {
            w: {
                "mutants": rows[w],
                "beliefs": (believe or beliefs)(rows[w]),
                "summary": v.summary(rows[w]),
                "nodes": {
                    s.key: {"candidates": len(v.candidates(s.nodes()[w])),
                            "svs": [a.source for a in s.svs[w]]}
                    for s in subjects
                },
            }
            for w in v.VERSIONS
        },
        "holdout": {w: _held(subjects, held[w], w) for w in v.VERSIONS},
    }  # fmt: skip


def beliefs(rows: Sequence[dict]) -> dict:
    """Entry 02's, and the families this run splits off, under the weak prior as every
    coverage outside the contrast is."""
    made = belief.beliefs(rows)
    for f in (v.ANSWERED, v.RETURNED):
        made["silent_by_family"][f] = belief.coverage(belief.by_function(rows, "silent", f))
    return made


def _over(found: Sequence[dict]) -> dict | None:
    if not found:
        return None
    return {**v._highest(found), "everywhere": all(x["everywhere"] for x in found),
            "families": v._families(found)}  # fmt: skip


def _held(subjects: Sequence[Subject], rows: Sequence[dict], version: str) -> dict:
    def kinds(atoms: dict[str, list[v.Atom]]) -> dict[str, int]:
        out: dict[str, int] = {}
        for a in atoms[version]:
            out[a.kind] = out.get(a.kind, 0) + 1
        return out

    total: dict[str, dict[str, int]] = {"fitted": {}, "failed": {}}
    for s in subjects:
        for name, atoms in (("fitted", s.fitted), ("failed", s.failed)):
            for k, n in kinds(atoms).items():
                total[name][k] = total[name].get(k, 0) + n
    seen = [r for r in rows if r["fitted"] is not None]
    covered = [r for r in seen if r["fitted"] != v.NOT]
    alone = [r["id"] for r in covered if r["survivors"] == v.NOT]
    fitted, failed = (sum(total[k].values()) for k in ("fitted", "failed"))
    return {
        "atoms": {"fitted": fitted, "failed": failed,
                  "share_failing": round(failed / fitted, 3) if fitted else None},
        "by_kind": total,
        "failing": {s.key: [a.source for a in s.failed[version]] for s in subjects
                    if s.failed[version]},
        "silent_defects": len(rows),
        "in_no_fitted_case": len(rows) - len(seen),
        "covered": len(covered),
        "covered_only_by_atoms_that_fail": alone,
    }  # fmt: skip


# ── a set, from its builds ───────────────────────────────────────────


class NoCount(o.HarnessFault):
    """Classification was asked for before the count was committed."""


@dataclass
class Built:
    """A set's seeded builds, as entry 02's steps left them."""

    set_name: str
    seeds: dict
    observed: dict
    run: Any = None
    by_subject: dict[str, list[Any]] = field(init=False)
    known: dict[str, list[tuple[sets.Group, Subject]]] = field(init=False)

    def __post_init__(self) -> None:
        sets.allow(self.set_name, self.run)
        o.lower_priority()
        self.by_subject = sets.cases(self.set_name)
        if self.observed["cases_sha256"] != sets.digest(self.by_subject):
            raise o.HarnessFault(f"observed on other cases: observe {self.set_name} again")
        if self.observed["seeds_sha256"] != o.record_digest(self.seeds):
            raise o.HarnessFault(f"observed of other mutants: observe {self.set_name} again")
        self.known = {}
        for s, made in self.by_subject.items():
            self.known[s] = []
            for g in sets.groups(self.set_name, made):
                path = self.work / "reference" / f"{s}.wasm"
                if o._sha(path) != self.seeds["reference"][s]["sha256"]:
                    raise o.HarnessFault(f"the reference {s} is not the seeded one")
                self.known[s].append((g, Subject(
                    g.key, g.node, widened.widen(g.node, g.site, self.set_name),
                    self._views(s, g.index, path), g.content, g.service,
                )))  # fmt: skip

    @property
    def work(self) -> Path:
        return o.REPO / "var" / "seeder" / self.set_name

    @property
    def subjects(self) -> list[Subject]:
        return [s for found in self.known.values() for _, s in found]

    def _views(self, subject: str, index: Sequence[int], path: Path) -> list[v.View]:
        made = self.by_subject[subject]
        return [v.View(sets.inputs_of(made[i]), sets.observe(made[i], path)) for i in index]

    def mutants(self) -> Iterator[Mutant]:
        """Every observable mutant, with what it did under each caller it shows at."""
        about = {m["id"]: m for m in self.seeds["mutants"]}
        todo = [m for m in self.observed["mutants"] if m["classes"][o.PRIMARY] == "observable"]
        for seen in todo:
            if self.run is not None:
                self.run.before_trial()
            m = about[seen["id"]]
            callers = {}
            for s, caller in seen["callers"].items():
                if caller["readings"][o.PRIMARY]["class"] != "observable":
                    continue
                path = self.work / "mutants" / m["id"] / f"{s}.wasm"
                if o._sha(path) != m["builds"][s]["sha256"]:
                    raise o.HarnessFault(f"mutant {m['id']} is not the seeded build")
                callers[s] = [(k, self._views(s, g.index, path)) for g, k in self.known[s]]
            yield m, callers

    def origin(self) -> dict:
        return {"set": self.set_name, "reading": o.PRIMARY, "holdout_seed": HOLDOUT_SEED,
                "observed_sha256": o.record_digest(self.observed)}  # fmt: skip


def count_set(built: Built, log=sys.stderr) -> dict:
    return {**built.origin(), **count(built.mutants(), log)}


def classify_set(built: Built, path: Path, root: Path = o.REPO, log=sys.stderr) -> dict:
    """The set classified, if the count at `path` is this set's and is committed."""
    rel = str(path.relative_to(root))
    repo = repo_git.at(root)
    if not path.exists() or not repo.tracked(rel) or not repo.last_commit(rel):
        raise NoCount(f"{built.set_name}: no committed count at {rel}; nothing is classified")
    if repo.diff_head(rel):
        raise NoCount(f"{built.set_name}: the count at {rel} differs from its committed version")
    held = json.loads(path.read_text())
    if held.get("observed_sha256") != o.record_digest(built.observed):
        raise NoCount(f"{built.set_name}: the count at {rel} is of other observations")
    return {**built.origin(), **classify(built.mutants(), built.subjects, log)}


# ── entry 02's banking classes, again ────────────────────────────────


def replayed(built: Built, committed: dict) -> list[str]:
    """Where V0, with the families as entry 02 had them, gives a mutant of its set another
    class, side or family class than its committed record (task 3.1)."""
    held = {m["id"]: m for m in committed["mutants"]}
    wrong = []
    for m, callers in built.mutants():
        made = {}
        for c, nodes in callers.items():
            found = [
                v.judge(s.node, s.reference, got, s.svs[v.V0], content=s.content)
                for s, got in nodes
            ]
            made[c] = {k: _over([f[k] for f in found if f[k]]) for k in ("silent", "loud")}
        now, then = v.attribute(made), held.pop(m["id"])
        wrong += [f"{m['id']}: {k} {then[k]!r}, now {now[k]!r}"
                  for k in ("side", "class", "families", "kinds", "everywhere")
                  if then[k] != now[k]]  # fmt: skip
    left = [i for i, m in held.items() if m["class"] in v.PRECEDENCE]
    return wrong + [f"{i}: not classified now" for i in left]


def main(argv: list[str] | None = None) -> int:
    """The pilots, P and T; and B's committed classes under V0, which is over and closed."""
    parser = argparse.ArgumentParser(prog="poc.widened_run")
    parser.add_argument("step", choices=("count", "classify", "replay"))
    parser.add_argument("set", choices=("P", "T", "B"))
    args = parser.parse_args(argv)
    if args.step == "replay":
        from . import experiment_corrected as c

        store = c.Store(c.ROOT)
        run = c.PostHoc(o.REPO, c.REGISTERED, {})
        seeds = json.loads((o.REPO / c.experiment.RUNS / "seeded" / "B.seeds.json").read_text())
        observed = json.loads((c.ROOT / "B.observed.json").read_text())
        wrong = replayed(Built("B", seeds, observed, run), store.get("B.classified") or {})
        print("\n".join(wrong) or "every class of B's committed record, the same under V0")
        return 1 if wrong else 0
    here = o.RECORDS_DIR
    seeds, observed = (
        json.loads((here / f"{args.set}{end}.json").read_text()) for end in ("", "-observed")
    )
    built = Built(args.set, seeds, observed)
    path = here / f"{args.set}-count.json"
    if args.step == "count":
        made, out = count_set(built), path
    else:
        made, out = classify_set(built, path), here / f"{args.set}-widened.json"
    out.write_text(json.dumps(made, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
