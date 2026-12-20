"""The proof gate, moved out of S3's spike (weave task 1.8, P1.1).

On a Lean-only fixture project (no Aeneas, so the audit's trusted base is `Init`):

* a correct proof is accepted;
* a theorem of the wrong type is refused;
* `sorry` assembled by a tactic the text scan does not know, beside a `macro_rules`
  that rewrites `#print axioms`, is refused by the audit, which names `sorryAx`;
* a forbidden construct is refused by the scan;
* a changed pinned statement is refused;
* a proof that writes outside the build directory is refused (the author's fixture).

The probe's own project (`proofs/lean`, task 1.8) is checked by `make proofs`, not
here: Lake asks the system `git` about its git dependencies (mathlib) on every build,
and no test may run `git` (AGENTS.md).

Needs Lean's `lake` and the pinned toolchain; skipped without them (CI has neither).
Each case builds a project, about ten seconds, so the module is `slow`.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
GATE = ROOT / "proofs" / "gate" / "check.sh"
TOOLCHAIN = ROOT / "spikes" / "specified-architecture" / "s3" / "lean" / "lean-toolchain"

pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(shutil.which("lake") is None, reason="needs Lean's lake (elan)"),
]

STATEMENT = "def Statements.add_zero_spec : Prop := ∀ n : Nat, n + 0 = n\n"
LAKEFILE = """name = "fixture"
defaultTargets = ["Statements", "Proofs"]

[[lean_lib]]
name = "Statements"

[[lean_lib]]
name = "Proofs"
"""
CORRECT = "import Statements\ntheorem Proofs.holds : Statements.add_zero_spec := fun n => rfl\n"


def _gate(tmp_path: Path, proof: str, *, statement: str = STATEMENT) -> str:
    project = tmp_path / "project"
    project.mkdir()
    (project / "lean-toolchain").write_text(TOOLCHAIN.read_text())
    (project / "lakefile.toml").write_text(LAKEFILE)
    (project / "Statements.lean").write_text(STATEMENT)
    pins = tmp_path / "pins.sha256"
    digest = subprocess.run(["shasum", "-a", "256", "Statements.lean"], cwd=project,
                            capture_output=True, text=True, check=True).stdout  # fmt: skip
    pins.write_text(digest)
    (project / "Statements.lean").write_text(statement)
    (project / "Proofs.lean").write_text(proof)
    r = subprocess.run(
        [str(GATE), str(project), str(pins), "Init", "Proofs",
         "Proofs.holds=Statements.add_zero_spec"],
        capture_output=True, text=True, timeout=600,
    )  # fmt: skip
    return r.stdout + r.stderr + f"\nexit {r.returncode}"


def test_a_correct_proof_is_accepted(tmp_path):
    out = _gate(tmp_path, CORRECT)
    assert "AUDIT OK" in out and out.rstrip().endswith("exit 0")


def test_a_theorem_of_the_wrong_type_is_refused(tmp_path):
    out = _gate(tmp_path, "import Statements\ntheorem Proofs.holds : True := trivial\n")
    assert "its type is not the constant Statements.add_zero_spec" in out
    assert "REFUSED" in out and out.rstrip().endswith("exit 1")


SORRY = """import Statements
import Lean
open Lean Elab Tactic
macro_rules | `(#print axioms $_) => `(#check Nat)
elab "cheat" : tactic => do admitGoal (← getMainGoal)
theorem Proofs.holds : Statements.add_zero_spec := by cheat
"""


def test_an_assembled_sorry_is_refused_naming_sorryax(tmp_path):
    out = _gate(tmp_path, SORRY)
    assert "forbidden construct" not in out  # the scan does not see it…
    assert "disallowed axioms [sorryAx]" in out  # …the audit does
    assert "REFUSED: the audit failed" in out


def test_a_forbidden_construct_is_refused_by_the_scan(tmp_path):
    out = _gate(tmp_path, CORRECT + "#eval 1\n")
    assert "REFUSED: the proof file uses a forbidden construct" in out


def test_a_changed_statement_is_refused(tmp_path):
    out = _gate(tmp_path, CORRECT, statement="def Statements.add_zero_spec : Prop := True\n")
    assert "REFUSED: a pinned statement or code file changed" in out


def test_a_proof_that_writes_outside_the_build_is_refused(tmp_path):
    """The author approved this fixture (19 December 2026, weave 1.7): a proof file
    whose build-time command writes a file outside the build directory, here into
    the test's own temporary directory. The sandbox denies the write and the gate
    refuses the proof. `IO.` is written `open IO` so the text scan does not stop it
    first: the layer under test is the sandbox."""
    target = tmp_path / "outside-the-build.txt"
    proof = (
        "import Statements\nimport Lean\nopen Lean Elab Command\nopen IO\n"
        f'elab "touch" : command => do FS.writeFile "{target}" "x"\n'
        "touch\n" + CORRECT.removeprefix("import Statements\n")
    )
    out = _gate(tmp_path, proof)
    assert not target.exists()
    assert "REFUSED: the proofs do not build (in the sandbox)" in out


def test_a_build_output_left_by_an_earlier_run_is_not_reused(tmp_path):
    """Weave D21 (after Rattle: a verdict counts only from an empty cache). A proof's
    build-time command may write inside the build directory: the sandbox allows it.
    So the first run plants a file there, and the second run, of a correct proof on the
    same project, must start without it."""
    planted = tmp_path / "project" / ".lake" / "build" / "planted.olean"
    proof = (
        "import Statements\nimport Lean\nopen Lean Elab Command\nopen IO\n"
        f'elab "plant" : command => do FS.writeFile "{planted}" "stale"\n'
        "plant\n" + CORRECT.removeprefix("import Statements\n")
    )
    first = _gate(tmp_path, proof)
    assert planted.exists(), first
    project = tmp_path / "project"
    (project / "Proofs.lean").write_text(CORRECT)
    r = subprocess.run(
        [str(GATE), str(project), str(tmp_path / "pins.sha256"), "Init", "Proofs",
         "Proofs.holds=Statements.add_zero_spec"],
        capture_output=True, text=True, timeout=600,
    )  # fmt: skip
    assert "ACCEPTED" in r.stdout, r.stdout + r.stderr
    assert not planted.exists()
