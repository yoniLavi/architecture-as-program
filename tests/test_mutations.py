"""The planted mutations re-run (weave 5.9): every recorded "caught" claim of strand 5
holds, and the one equivalent mutant survives. Needs cargo; `slow`."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(shutil.which("cargo") is None, reason="needs cargo"),
]


def test_every_planted_mutation_comes_out_as_recorded():
    r = subprocess.run([sys.executable, "-I", str(ROOT / "proofs/mutations.py")],
                       capture_output=True, text=True, timeout=1800)  # fmt: skip
    assert r.returncode == 0, r.stdout + r.stderr
    assert "14 of 14 as expected" in r.stdout
