"""The developer agent (weave 8.0h): a model writes a node's core and its proof.

`poc/developer.py` holds the brief and the gate; this module is what stands between them
and a model. One trial is one node, one model and one repetition:

1. the model is sent the brief (`developer.brief_text`) and the reply format;
2. its reply is parsed into a core and a proof. A reply of another shape is classified
   (`MALFORMED`) and not gated; it uses an attempt, and its reason goes back;
3. the gate judges the submission. A refusal goes back as its stage and reason, with the
   attempt it refused. Every call is a fresh process, so the prompt carries both;
4. up to a registered number of attempts, or until one is accepted.

**What a record keeps**: every reply, prompt hash, submission and verdict, the model's own
seconds and usage, the brief's hash, and the lines of the statement and the accepted
proof (O6). The **first attempt** is what the readers read (O2): it was written before any
feedback, whatever became of it. The **accepted** one is what O5 pairs.

**Resuming.** An attempt is saved under `var/` as soon as its verdict is in, so stopping
at the usage ceiling loses no call. The record itself is written whole, at the end. The
directory is named for the registration (`experiment.Run.var`), so attempts made before
it, or under another, are never gone on from; a digest catches one edited in between.

**Faults.** A failed call records nothing and is made again on a rerun. A gate timeout is
charged to the developer only if the machine was not overloaded: past one runnable
process per core it is a `HarnessFault`, since a slow machine is not a slow proof (7.3).

No command here calls a model: `poc.experiment develop` does, once a registration is
ready.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import sys
from collections.abc import Callable, Mapping
from dataclasses import asdict
from pathlib import Path
from typing import Any

from . import developer as dev
from . import observe as o
from .llm import LLMBackend, LLMRequest
from .records import Store

NO_CORE, NO_PROOF, SEVERAL = "no-core", "no-proof", "several-blocks"
MALFORMED = (NO_CORE, NO_PROOF, SEVERAL)
FORMAT = "format"  # the stage a malformed reply is refused at, before the gate's own

SYSTEM = """\
You are an expert in Rust and in Lean 4. You write one small Rust function and a Lean \
proof that it meets its statement. The function is translated to Lean by Charon and \
Aeneas, and the proof is about that translation, so keep the Rust plain: loops, `Vec`, \
and the types and traits you are given.

Reply with exactly two fenced code blocks and nothing that matters outside them:
1. a ```rust block: the whole text of your section of the core crate, with the types and \
traits it was given and every function it needs;
2. a ```lean block: the whole proof module, with its imports."""


class Malformed(ValueError):
    def __init__(self, reason: str, detail: str):
        super().__init__(detail)
        self.reason, self.detail = reason, detail


def rules() -> str:
    """What the gate's screen refuses, in the words it refuses it with."""
    rust = ", ".join(dev.FORBIDDEN_RUST)
    lean = ", ".join(dev.FORBIDDEN_LEAN)
    return (
        f"The core may not use: {rust}.\n"
        "Give the core without its section's header line (`// ── …`), which is already there.\n"
        f"The proof may not use: {lean}, `sorry`, or an axiom of its own. It may import "
        "only `Statements`, `Hosts`, `Cores`, `Proofs.Text`, and modules of Aeneas and Mathlib."
    )


def prompt(brief: dev.Brief, last: Mapping[str, Any] | None = None) -> str:
    """The request for one attempt: the brief, and after a refusal the attempt refused
    and why, and nothing else."""
    text = f"{dev.brief_text(brief)}\n{rules()}\n"
    if last is None:
        return text
    verdict = last["verdict"]
    return (
        f"{text}\nYour previous reply was:\n\n{last['reply'].strip()}\n\n"
        f"It was refused at the `{verdict['stage']}` stage:\n\n{verdict['reason'].strip()}\n\n"
        "Reply again, with both blocks whole.\n"
    )


def parse(reply: str) -> dev.Submission:
    """The core and the proof of a reply, or `Malformed`."""
    blocks = re.findall(r"^```(\w+)[^\n]*\n(.*?)^```\s*$", reply, re.M | re.S)
    found = {lang: [b for name, b in blocks if name.lower() == lang] for lang in ("rust", "lean")}
    for lang, reason in (("rust", NO_CORE), ("lean", NO_PROOF)):
        if not found[lang] or not found[lang][0].strip():
            raise Malformed(reason, f"the reply holds no ```{lang} block")
        if len(found[lang]) > 1:
            raise Malformed(SEVERAL, f"the reply holds {len(found[lang])} ```{lang} blocks, not 1")
    return dev.Submission(found["rust"][0], found["lean"][0])


# ── one trial ────────────────────────────────────────────────────────

Gate = Callable[..., dev.Verdict]
# The gate's own words for a stage it stopped waiting for. The translators' message is
# empty when they were killed rather than when they refused.
_TIMED_OUT = re.compile(
    r"did not finish within|did not terminate: still running|"
    r"(?:Charon could not read|Aeneas could not translate) the core:\s*$"
)


def overloaded() -> bool:
    return os.getloadavg()[0] > (os.cpu_count() or 1)


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _lines(lean: str) -> int:
    return sum(bool(x.strip()) and not x.strip().startswith("--") for x in lean.splitlines())


def trial(
    target: dev.Target,
    model: str,
    backend: LLMBackend,
    work: Path,
    *,
    attempts: int,
    cache: Path,
    budget: dict | None = None,
    gate: Gate = dev.gate,
    busy: Callable[[], bool] = overloaded,
    log=sys.stderr,
) -> dict:
    """One trial's record. Raises the backend's own errors, and `HarnessFault`; what was
    done before either is kept under `work` and not done again."""
    brief = dev.brief(target)
    store = Store(work)
    done: list[dict] = (store.get("attempts") or {}).get("attempts", [])
    brief_sha = _sha(dev.brief_text(brief))
    if done and done[0]["brief_sha256"] != brief_sha:
        raise o.HarnessFault(f"{work} holds attempts at another brief")
    while len(done) < attempts and not (done and done[-1]["verdict"]["accepted"]):
        text = prompt(brief, done[-1] if done else None)
        reply = backend.generate(LLMRequest(SYSTEM, text, task="develop")).text
        usage = dict((getattr(backend, "usage", None) or [{}])[-1])
        if usage.get("model", model) != model:
            raise o.HarnessFault(f"{usage['model']} answered, not {model}")
        k = len(done) + 1
        submission: dev.Submission | None = None
        try:
            submission = parse(reply)
            verdict = _judge(gate, target, submission, work / f"gate-{k}", cache, budget, busy)
        except Malformed as e:
            verdict = dev.Verdict(False, FORMAT, e.detail, 0.0)
            malformed: str | None = e.reason
        else:
            malformed = None
        done.append({
            "brief_sha256": brief_sha,
            "prompt_sha256": _sha(f"{SYSTEM}\0{text}"),
            "reply": reply,
            "malformed": malformed,
            "submission": asdict(submission) if submission else None,
            "verdict": verdict.to_dict(),
            "model_seconds": round(usage.get("duration_ms", 0) / 1000, 1),
            "usage": usage,
        })  # fmt: skip
        store.put("attempts", {"attempts": done})
        where = f"{target.node} {model} attempt {k}/{attempts}"
        print(f"{where}: {verdict.stage}", file=log, flush=True)
    accepted = next((k for k, a in enumerate(done, 1) if a["verdict"]["accepted"]), None)
    return {
        "node": target.node,
        "model": model,
        "brief_sha256": brief_sha,
        "attempts": done,
        "accepted_on": accepted,
        "refusals": [a["verdict"]["stage"] for a in done if not a["verdict"]["accepted"]],
        "model_seconds": round(sum(a["model_seconds"] for a in done), 1),
        "statement_lines": _lines(brief.statement_lean),
        "proof_lines": _lines(done[accepted - 1]["submission"]["proof"]) if accepted else None,
    }


def _judge(
    gate: Gate,
    target: dev.Target,
    submission: dev.Submission,
    work: Path,
    cache: Path,
    budget: dict | None,
    busy: Callable[[], bool],
) -> dev.Verdict:
    try:
        verdict = gate(target, submission, work, cache=cache, budget=budget)
    except dev.HarnessFault as e:
        raise o.HarnessFault(f"the gate: {e}") from e
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if not verdict.accepted and _TIMED_OUT.search(verdict.reason) and busy():
        raise o.HarnessFault(f"{target.node}: {verdict.stage} timed out on an overloaded machine")
    return verdict


# ── what the other steps take from a record ──────────────────────────


def first_core(record: Mapping[str, Any]) -> str | None:
    """The core of a trial's first attempt, written before any feedback; None where that
    reply held none."""
    submission = record["attempts"][0]["submission"]
    return submission["core"] if submission else None


def accepted_core(record: Mapping[str, Any]) -> str | None:
    k = record["accepted_on"]
    return record["attempts"][k - 1]["submission"]["core"] if k else None


def component(
    target: dev.Target, core: str, work: Path, *, cache: Path, gate: Gate = dev.gate
) -> tuple[Path | None, str]:
    """A core built into the component its node's shell makes of it, holding exactly the
    imports its clause grants, and '' ; or None and the stage that refused it. The proof is
    left out: a core the readers read need not have a proof the gate would take."""
    try:
        verdict = gate(target, dev.Submission(core, ""), work, cache=cache, until="derivation")
    except dev.HarnessFault as e:
        raise o.HarnessFault(f"the gate: {e}") from e
    if verdict.stage != "unfinished":
        if _TIMED_OUT.search(verdict.reason):
            raise o.HarnessFault(f"building a body of {target.node} timed out")
        return None, verdict.stage
    return work / f"{target.artifact}.wasm", ""
