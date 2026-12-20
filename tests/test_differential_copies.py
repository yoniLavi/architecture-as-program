"""Each shipped `run` copied into `proofs/cores/tests/shells.rs` is the shipped body's,
line for line (weave 5.9). The Rust test then compares that copy with the proved core
on generated JSON; this test is what makes the copy the shipped code."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHELLS = ROOT / "proofs" / "cores" / "tests" / "shells.rs"
BLOCK = re.compile(r"// SHIPPED (\S+)\n(.*?)\n\s*// END SHIPPED", re.S)


def _lines(text: str) -> list[str]:
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


def _contains(haystack: list[str], needle: list[str]) -> bool:
    n = len(needle)
    return any(haystack[i : i + n] == needle for i in range(len(haystack) - n + 1))


def test_every_copied_shell_is_the_shipped_one():
    blocks = BLOCK.findall(SHELLS.read_text())
    assert {p for p, _ in blocks} == {
        "poc/sandbox/rust/lib_send_money/src/lib.rs",
        "poc/sandbox/rust/lib_schedule_transaction/src/lib.rs",
        "poc/sandbox/rust/lib_update_scheduled/src/lib.rs",
        "poc/sandbox/rust/lib_update_user_info/src/lib.rs",
    }
    for path, body in blocks:
        copied = _lines(body)
        assert copied[0].startswith("fn run(")
        assert _contains(_lines((ROOT / path).read_text()), copied), path


def test_a_swapped_field_in_the_shipped_body_breaks_the_copy():
    shipped = (ROOT / "poc/sandbox/rust/lib_update_user_info/src/lib.rs").read_text()
    swapped = shipped.replace('"street"', '"tmp"').replace('"city"', '"street"')
    swapped = swapped.replace('"tmp"', '"city"')
    assert swapped != shipped
    body = dict(BLOCK.findall(SHELLS.read_text()))[
        "poc/sandbox/rust/lib_update_user_info/src/lib.rs"
    ]
    assert not _contains(_lines(swapped), _lines(body))
