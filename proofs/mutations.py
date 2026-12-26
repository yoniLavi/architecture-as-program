"""The planted mutations behind strand 5's "caught" claims, re-runnable (weave 5.9, the
author's decision of 20 December 2026: they had been run by hand and not committed).

    python3 -I proofs/mutations.py            # every mutation
    python3 -I proofs/mutations.py drop-dedup # one, by name

Each mutation is one exact text replacement in the cores, the shell tests or the
shipped crates' shared `lib_common`. For each, the script copies `proofs/cores` and
`poc/sandbox/rust` (without build output) to a temporary directory, applies the
replacement there, and runs the named Rust test with `cargo test`. A mutation is
*killed* if that test fails. One mutation is recorded as equivalent: it is expected to
survive, and the script fails if it is killed, since then it was not equivalent.

Nothing in the repository is changed. Stdlib only; needs `cargo`. Not part of `make
build` (CI's build has no Rust toolchain): run by hand, after a change to a core or a
shipped writer, like `make proofs`. Prints progress as it goes.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORES = "proofs/cores/src/lib.rs"
SHELLS = "proofs/cores/tests/shells.rs"


@dataclass(frozen=True)
class Mutation:
    name: str
    task: str  # where the claim is recorded in tasks.md
    file: str
    old: str
    new: str
    test: str  # the test expected to fail (`shells::...` for the shell tests)
    equivalent: bool = False


MUTATIONS = (
    # 1.8, the probe.
    Mutation(
        "send-subject-for-date",
        "1.8",
        CORES,
        "host.send(&order.recipient, order.amount, &order.subject, &order.date)",
        "host.send(&order.recipient, order.amount, &order.date, &order.subject)",
        "send_money_agrees",
    ),
    Mutation(
        "overview-601",
        "1.8",
        CORES,
        "pub const MAX_OVERVIEW: usize = 600;",
        "pub const MAX_OVERVIEW: usize = 601;",
        "compose_digest_agrees",
    ),
    # P2.1.
    Mutation(
        "drop-dedup",
        "P2.1",
        CORES,
        "        if !kept_already(&fresh, &items[i].id) {",
        "        if true {",
        "drop_seen_agrees",
    ),
    Mutation(
        "summary-401",
        "P2.1",
        CORES,
        "pub const MAX_SUMMARY: usize = 400;",
        "pub const MAX_SUMMARY: usize = 401;",
        "summarise_item_agrees",
    ),
    Mutation(
        "another-granted-tool",
        "P2.1",
        CORES,
        "push_word(&mut out, &[0x6c, 0x6f, 0x6f, 0x6b, 0x75, 0x70]);",
        "push_word(&mut out, &[0x6c, 0x6f, 0x6f, 0x6b, 0x75, 0x71]);",
        "respond_agrees",
    ),
    Mutation(
        "hits-separator",
        "P2.1",
        CORES,
        "push_word(&mut out, &[0x3b, 0x20]);",
        "push_word(&mut out, &[0x2c, 0x20]);",
        "respond_agrees",
    ),
    Mutation(
        "fourth-round",
        "P2.1",
        CORES,
        "pub const MAX_ROUNDS: usize = 3;",
        "pub const MAX_ROUNDS: usize = 4;",
        "respond_agrees",
    ),
    # 5.2.
    Mutation(
        "forced-recurring",
        "5.2",
        CORES,
        "host.schedule(&order.recipient, order.amount, &order.subject, &order.date, "
        "order.recurring)",
        "host.schedule(&order.recipient, order.amount, &order.subject, &order.date, true)",
        "schedule_transaction_agrees",
    ),
    Mutation(
        "dropped-amount",
        "5.2",
        CORES,
        "        order.amount,\n",
        "        None,\n",
        "update_scheduled_agrees",
    ),
    Mutation(
        "street-city-swapped",
        "5.2",
        CORES,
        "host.update(&order.first_name, &order.last_name, &order.street, &order.city)",
        "host.update(&order.first_name, &order.last_name, &order.city, &order.street)",
        "update_user_info_agrees",
    ),
    Mutation(
        "first-close-for-last",
        "5.2",
        CORES,
        "    let mut i = answer.len();\n    while i > 0 && answer[i - 1] != 0x7D {\n"
        "        i -= 1;\n    }\n    i\n",
        "    let mut i = 0;\n    while i < answer.len() && answer[i] != 0x7D {\n"
        "        i += 1;\n    }\n    if i < answer.len() { i + 1 } else { 0 }\n",
        "extract_agrees",
    ),
    Mutation(
        "span-end-ge-start",
        "5.2",
        CORES,
        "if start < answer.len() && end > start + 1 {",
        "if start < answer.len() && end >= start + 1 {",
        "extract_agrees",
        equivalent=True,
    ),
    # 5.9, the writers' shells.
    Mutation(
        "shell-street-city-swapped",
        "5.9",
        SHELLS,
        '            opt_text(&o, "street").as_deref(),\n'
        '            opt_text(&o, "city").as_deref(),\n',
        '            opt_text(&o, "city").as_deref(),\n'
        '            opt_text(&o, "street").as_deref(),\n',
        "shells::update_user_info_shell_agrees",
    ),
    Mutation(
        "no-float-roundtrip",
        "5.9",
        "poc/sandbox/rust/lib_common/Cargo.toml",
        'serde_json = { workspace = true, features = ["float_roundtrip"] }',
        "serde_json = { workspace = true }",
        "shells::send_money_shell_agrees",
    ),
    # close-missing-obligations 4.3.
    Mutation(
        "reply-sent-twice",
        "4.3",
        CORES,
        "    host.send(text)\n",
        "    host.send(text);\n    host.send(text)\n",
        "send_reply_agrees",
    ),
    Mutation(
        "date-under-id",
        "4.3",
        CORES,
        "host.put(&published.considered[i], &published.date);",
        "host.put(&published.date, &published.considered[i]);",
        "record_seen_agrees",
    ),
    Mutation(
        "last-id-unrecorded",
        "4.3",
        CORES,
        "    while i < published.considered.len() {",
        "    while i + 1 < published.considered.len() {",
        "record_seen_agrees",
    ),
    Mutation(
        "fetched-twice",
        "4.3",
        CORES,
        "        match host.fetch(&urls[i]) {",
        "        let _ = host.fetch(&urls[i]);\n        match host.fetch(&urls[i]) {",
        "fetch_feeds_agrees",
    ),
    Mutation(
        "failure-filed-as-document",
        "4.3",
        CORES,
        "Err(error) => failures.push(Failure { url: urls[i].clone(), error }),",
        "Err(error) => documents.push(Document { url: urls[i].clone(), body: error }),",
        "fetch_feeds_agrees",
    ),
    # close-missing-obligations 4.4, 4.5.
    Mutation(
        "reason-left-out",
        "4.4",
        CORES,
        "    push_all(&mut text, reason);\n",
        "",
        "messages_agree",
    ),
    Mutation(
        "ticket-from-the-reason",
        "4.4",
        CORES,
        "    let id = ticket(question);",
        "    let id = ticket(reason);",
        "escalate_to_human_agrees",
    ),
    Mutation(
        "one-item-too-many",
        "4.5",
        CORES,
        "    while taken.len() < MAX_PER_RUN && taken.len() < items.len() {",
        "    while taken.len() <= MAX_PER_RUN && taken.len() < items.len() {",
        "limit_batch_agrees",
    ),
    # Within the statement, which says nothing of fairness: only the test catches it.
    Mutation(
        "first-twenty-in-order",
        "4.5",
        CORES,
        "    a.0 < b.0 || (a.0 == b.0 && a.1 < b.1)",
        "    a.0 < b.0 && a.1 < b.1 && false",
        "limit_batch_agrees",
    ),
    # A useless body the first statement allowed (4.2).
    Mutation(
        "nothing-triaged",
        "4.2",
        CORES,
        "    while taken.len() < MAX_PER_RUN && taken.len() < items.len() {",
        "    while taken.len() < MAX_PER_RUN && taken.len() < items.len() && false {",
        "limit_batch_agrees",
    ),
    Mutation(
        "the-same-item-again",
        "4.2",
        CORES,
        "        if !holds(picked, i) {",
        "        if !holds(picked, i) || true {",
        "limit_batch_agrees",
    ),
    Mutation(
        "address-bracket-kept",
        "4.2",
        CORES,
        "        } else if c == 0x29 {",
        "        } else if c == 0x29 && false {",
        "publish_digest_agrees",
    ),
    Mutation(
        "overview-unlabelled",
        "4.2",
        CORES,
        "        push_word(&mut out, "
        "&[0x4f, 0x76, 0x65, 0x72, 0x76, 0x69, 0x65, 0x77, 0x3a, 0x20]);\n",
        "",
        "publish_digest_agrees",
    ),
    # close-missing-obligations 4.6.
    Mutation(
        "link-not-flattened",
        "4.6",
        CORES,
        "    let link = flat(&e.link);",
        "    let link = e.link.clone();",
        "publish_digest_agrees",
    ),
    Mutation(
        "bracket-kept",
        "4.6",
        CORES,
        "    if c == 0x5B {\n        0x28",
        "    if c == 0x5B {\n        0x5B",
        "publish_digest_agrees",
    ),
    Mutation(
        "a-separator-not-white",
        "4.6",
        CORES,
        "(c >= 0x1C && c <= 0x20)",
        "(c >= 0x1D && c <= 0x20)",
        "publish_digest_agrees",
    ),
    Mutation(
        "notified-twice",
        "4.6",
        CORES,
        "        let message = render(&composed);\n        host.notify(&message);\n",
        "        let message = render(&composed);\n        host.notify(&message);\n"
        "        host.notify(&message);\n",
        "publish_digest_agrees",
    ),
)


def _copy(dest: Path) -> None:
    ignore = shutil.ignore_patterns("target", ".lake", "*.wasm")
    for rel in ("proofs/cores", "poc/sandbox/rust", "poc/sandbox/wit"):
        shutil.copytree(ROOT / rel, dest / rel, ignore=ignore)


def run(m: Mutation, target: Path) -> tuple[bool, str]:
    """Whether the mutation was killed, and the test's last line."""
    with tempfile.TemporaryDirectory(prefix="mutation-") as tmp:
        work = Path(tmp)
        _copy(work)
        f = work / m.file
        text = f.read_text()
        if text.count(m.old) != 1:
            raise SystemExit(f"{m.name}: its text occurs {text.count(m.old)} times in {m.file}")
        f.write_text(text.replace(m.old, m.new))
        suite, _, name = m.test.rpartition("::")
        args = ["cargo", "test", "-q", "--test", suite or "differential", "--", "--exact", name]
        env = {**os.environ, "CARGO_TARGET_DIR": str(target), "CARGO_BUILD_JOBS": "2"}
        r = subprocess.run(args, cwd=work / "proofs/cores", env=env, capture_output=True,
                           text=True, timeout=900)  # fmt: skip
        out = (r.stdout + r.stderr).strip().splitlines()
        if r.returncode != 0 and not any("test result: FAILED" in ln for ln in out):
            raise SystemExit(f"{m.name}: did not build or run:\n" + "\n".join(out[-20:]))
        last = next((ln for ln in reversed(out) if "test result" in ln), out[-1] if out else "")
        return r.returncode != 0, last


def lower_priority() -> None:
    """Nice 19 and, on macOS, background QoS, inherited by every cargo build: the same
    as `poc/polite.py`, which this stdlib script cannot import (the author, 20 December
    2026, after builds like these helped make the machine unresponsive)."""
    # `getpriority`, not `nice(0)`, which macOS refuses in a process niced twice.
    if (current := os.getpriority(os.PRIO_PROCESS, 0)) < 19:
        os.nice(19 - current)
    if sys.platform == "darwin" and shutil.which("taskpolicy"):
        subprocess.run(
            ["taskpolicy", "-b", "-p", str(os.getpid())], capture_output=True, check=False
        )


def main(argv: list[str]) -> int:
    lower_priority()
    chosen = [m for m in MUTATIONS if not argv or m.name in argv]
    if argv and len(chosen) != len(argv):
        print(f"unknown: {sorted(set(argv) - {m.name for m in MUTATIONS})}")
        return 2
    start = time.monotonic()
    bad = []
    with tempfile.TemporaryDirectory(prefix="mutation-target-") as target:
        for i, m in enumerate(chosen, 1):
            killed, last = run(m, Path(target))
            ok = killed != m.equivalent
            verdict = ("killed" if killed else "survived") + (
                " (equivalent)" if m.equivalent else ""
            )
            print(f"[{i}/{len(chosen)} {time.monotonic() - start:5.0f}s] {m.task:5} {m.name}: "
                  f"{verdict} {'ok' if ok else 'UNEXPECTED'} ({last})", flush=True)  # fmt: skip
            if not ok:
                bad.append(m.name)
    print(f"{len(chosen) - len(bad)} of {len(chosen)} as expected")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
