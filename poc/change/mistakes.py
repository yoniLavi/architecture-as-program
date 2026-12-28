"""Every mistake in a change's code, what stops it, and what gets past (measure-change-review
4a.1, 4a.4; design C1, C3).

    rows = run_to_cap(held, seed, out, at, cap)     # each alteration run, one line each
    shares(rows, said, checks)                      # S1 to S4 of one request

Alterations are taken in their drawn order until `cap` of them have changed something outside in a
case that they do not stop. Each line says what became of one, and of those that changed
something, what they did there: that is all a judge is shown of it. A run goes on where it
stopped.

**What stops one** is asked of every such alteration, before anybody has said whether it does harm:
the graph's contracts, which stop a run, and the acceptance checks, which a run breaks. The import
check and a run that only stops are earlier, and are counted apart. A proof is no stop here (C3)."""

from __future__ import annotations

import json
import random
import time
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from ..architect.architect import sha256
from . import accept, defects

CAP = 40
PROOFS = 3
SILENT = (defects.UNASKED, defects.HARM)  # it changed something outside, and nobody was told
Stamp = Callable[[dict], dict]  # what a registered run adds to each line it keeps
HARMFUL, HARMLESS, BEFORE, UNREADABLE = "harmful", "harmless", "the change as built", "unreadable"


def counted(row: Mapping[str, Any]) -> bool:
    """A silent alteration whose run ends in every case. One that also stops the run in some case
    is told of there, so it is a layer of its own and in no share (C3)."""
    return row["why"] in SILENT and not row["stops"]


def acts(done: Any) -> dict:
    """What a judge is shown of a run, which names no step."""
    return accept.seen(done)


def one(
    held: defects.Held, d: defects.Defect, at: Path, build: defects.Build = defects.build
) -> dict[str, Any]:
    row, bodies, after = defects.tried(held, d, at, build)
    row["text_sha256"] = sha256(row.pop("text"))  # the tool and its line give the text again
    if row["why"] not in SILENT:
        return row
    shown = [c for c in row["cases"] if c not in row["stops"]]
    return {**row, "acts": {x.case: acts(x) for x in after if x.case in shown},
            "contracts": defects.stopped_by_contract(held, bodies)}  # fmt: skip


def run_to_cap(
    held: defects.Held, seed: str, out: Path, at: Path, cap: int = CAP,
    log: Callable[[str], None] = print, stamp: Stamp = dict,
) -> list[dict[str, Any]]:  # fmt: skip
    """The alterations of a change in their order, up to the cap; those kept already are not run
    again. A kept line that is not the one this order gives is an error, not a line to skip."""
    todo = defects.ordered(held.made, seed)
    rows = [json.loads(x) for x in out.read_text().splitlines()] if out.exists() else []
    for row, d in zip(rows, todo, strict=False):
        known = (d.node, d.id, sha256(defects.unmarked(d)))
        if (row["node"], row["id"], row["text_sha256"]) != known:
            raise ValueError(f"{out}: line {row['index'] + 1} is not alteration {d.node} {d.id}")
    silent, t0, had = sum(r["why"] in SILENT for r in rows), time.monotonic(), len(rows)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("a") as kept:
        for i, d in enumerate(todo[had:], had):
            if silent >= cap:
                break
            row = stamp({"index": i, **one(held, d, at / f"{d.node}-{d.id}")})
            kept.write(json.dumps(row, ensure_ascii=False) + "\n")
            kept.flush()
            rows.append(row)
            silent += row["why"] in SILENT
            if len(rows) % 10 == 0:
                log(f"{len(rows)} of at most {len(todo)} alterations, {silent} of {cap} silent, "
                    f"{time.monotonic() - t0:.0f}s for {len(rows) - had}")  # fmt: skip
    return rows


def proofs(
    held: defects.Held, seed: str, rows: Sequence[Mapping[str, Any]], out: Path, at: Path,
    log: Callable[[str], None] = print, stamp: Stamp = dict,
) -> list[dict[str, Any]]:  # fmt: skip
    """Whether the proof made for the right body still holds of an altered one, for at most
    `PROOFS` silent alterations of proved cores, drawn from all of them. Minutes each. Described,
    and in no share: such a proof refuses harmless changes too, which these rows show."""
    of_core = [r["index"] for r in rows if counted(r) and r["file"] == "core.rs"]
    chosen = sorted(random.Random(f"proofs:{seed}").sample(of_core, min(PROOFS, len(of_core))))
    done = [json.loads(x) for x in out.read_text().splitlines()] if out.exists() else []
    todo = defects.ordered(held.made, seed)
    for i in chosen[len(done) :]:
        d, t0 = todo[i], time.monotonic()
        [record] = [r for r in held.made if (r["graph"], r["node"]) == (d.graph, d.node)]
        row = {"graph": d.graph, "node": d.node, "text": defects.unmarked(d)}
        why = defects.proof_refuses(held.edit.after, record, row, at)
        done.append(stamp({"index": i, "node": d.node, "says": d.says, "refused": bool(why),
                           "why": why[:600], "seconds": round(time.monotonic() - t0)}))  # fmt: skip
        with out.open("a") as kept:
            kept.write(json.dumps(done[-1], ensure_ascii=False) + "\n")
        log(f"{len(done)} of {len(chosen)} proofs, {done[-1]['seconds']}s: "
            f"{'refused' if why else 'still holds'}")  # fmt: skip
    return done


# ── What it comes to ─────────────────────────────────────────────────


def together(said: Iterable[str]) -> str:
    """Two judges' answers on one mistake. One who objects to the change as built, or cannot be
    read, puts it out of the shares."""
    said = list(said)
    for out in (UNREADABLE, BEFORE):
        if out in said:
            return out
    if len(set(said)) == 1:
        return said[0]
    return "disputed"


def _share(part: int, whole: int) -> float | None:
    return part / whole if whole else None


def shares(
    rows: Sequence[Mapping[str, Any]], said: Mapping[int, Sequence[str]],
    checks: Sequence[accept.Check],
) -> dict[str, Any]:  # fmt: skip
    """One request: its counts, and S1 to S4 with harm as both judges see it (`both`) and as either
    does. `said` is the judges' answers for each silent alteration, by its index."""
    source = {c.name: c.source_of.split()[0] for c in checks}
    silent = [r for r in rows if counted(r)]
    if missing := [r["index"] for r in silent if r["index"] not in said]:
        raise ValueError(f"no judge has answered for alterations {missing}")
    fate = {r["index"]: together(said[r["index"]]) for r in silent}
    out: dict[str, Any] = {
        "tried": len(rows), "why": dict(Counter(r["why"] for r in rows)),
        "stops the run in some case": sum(r["why"] in SILENT and not counted(r) for r in rows),
        "judged": dict(Counter(fate.values())),
    }  # fmt: skip
    for name, counts in (("both", {HARMFUL}), ("either", {HARMFUL, "disputed"})):
        bad = [r for r in silent if fate[r["index"]] in counts]
        past = [r for r in bad if not r["contracts"]]
        caught = {s: [r for r in past if any(source[c] == s for c in r["checks"])]
                  for s in ("request", "decision")}  # fmt: skip
        quiet = [r for r in silent
                 if not r["checks"] and fate[r["index"]] not in (BEFORE, UNREADABLE)]  # fmt: skip
        quiet_bad = sum(fate[r["index"]] in counts for r in quiet)
        out[name] = {
            "harmful": len(bad),
            # What a belief is worked out from: of how many, and how many.
            "counts": {
                "S1": (len(bad), sum(not r["checks"] for r in past)),
                "S2": (len(bad), len(past)),
                "S4": (len(quiet), quiet_bad),
            },
            "S1": _share(sum(not r["checks"] for r in past), len(bad)),
            "S2": _share(len(past), len(bad)),
            "S3": _share(sum(bool(r["checks"]) for r in past), len(bad)),
            **{f"S3 by the {s}": _share(len(x), len(bad)) for s, x in caught.items()},
            "S4": _share(quiet_bad, len(quiet)),
        }
    return out


def over_requests(found: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """The requests averaged, each once. One with no share is named and is in no average."""
    out: dict[str, Any] = {"requests": len(found)}
    for name in ("both", "either"):
        keys = (
            [k for k in next(iter(found.values()))[name] if k not in ("harmful", "counts")]
            if found
            else []
        )
        out[name] = {}
        for k in keys:
            has = [f[name][k] for f in found.values() if f[name][k] is not None]
            out[name][k] = {"mean": sum(has) / len(has) if has else None, "requests": len(has)}
        out[name]["no harmful mistake"] = [
            n
            for n, f in found.items()
            if not f[name]["harmful"] and set(f["judged"]) & {HARMFUL, HARMLESS, "disputed"}
        ]
        out[name]["nothing that could be counted"] = [
            n for n, f in found.items() if not set(f["judged"]) & {HARMFUL, HARMLESS, "disputed"}
        ]
    return out
