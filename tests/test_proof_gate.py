"""The proof gate, moved out of S3's spike (weave task 1.8, P1.1).

On a Lean-only fixture project (no Aeneas, so the audit's trusted base is `Init`):

* a correct proof is accepted;
* a theorem of the wrong type is refused;
* `sorry` assembled by a tactic the text scan does not know, beside a `macro_rules`
  that rewrites `#print axioms`, is refused by the audit, which names `sorryAx`;
* a forbidden construct is refused by the scan;
* a changed pinned statement is refused;
* a proof that writes outside the build directory is refused (the author's fixture);
* the 5.9 adversarial review's two attacks are refused: an unpinned lakefile that
  builds `Statements` from another file, and a proof library that declares its own
  `Statements.spec` without importing the pinned one; so are a `lakefile.lean` and a
  path dependency whose sources differ from the pinned `deps.sha256`.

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

# For the tests of the layers beneath the text scan (the audit, the sandbox, the clean
# build directory): since 7.3 the scan refuses `elab`, `macro_rules` and `IO.` in a
# proof file, so the build-time code those tests need lives in a library the scan does
# not read, `Tools`, which the proof imports. The fixture's lakefile declares it and is
# pinned; the probe's pinned lakefile declares no such library, so a submission cannot
# do the same.
TOOLS_LAKEFILE = (
    LAKEFILE
    + """
[[lean_lib]]
name = "Tools"
"""
)


def _gate(
    tmp_path: Path,
    proof: str,
    *,
    statement: str = STATEMENT,
    lakefile: str = LAKEFILE,
    pinned: tuple[str, ...] = ("Statements.lean", "lakefile.toml", "lean-toolchain"),
    files: dict[str, str] | None = None,
    after_pin=None,
    pin_statement: str | None = None,
) -> str:
    project = tmp_path / "project"
    project.mkdir()
    (project / "lean-toolchain").write_text(TOOLCHAIN.read_text())
    (project / "lakefile.toml").write_text(lakefile)
    (project / "Statements.lean").write_text(pin_statement or STATEMENT)
    for rel, text in (files or {}).items():
        (project / rel).parent.mkdir(parents=True, exist_ok=True)
        (project / rel).write_text(text)
    pins = tmp_path / "pins.sha256"
    digest = subprocess.run(["shasum", "-a", "256", *pinned], cwd=project,
                            capture_output=True, text=True, check=True).stdout  # fmt: skip
    pins.write_text(digest)
    (project / "Statements.lean").write_text(statement)
    (project / "Proofs.lean").write_text(proof)
    if after_pin:
        after_pin(project)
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


SORRY_TOOLS = """import Lean
open Lean Elab Tactic
macro_rules | `(#print axioms $_) => `(#check Nat)
elab "cheat" : tactic => do admitGoal (← getMainGoal)
"""
SORRY = (
    "import Statements\nimport Tools\ntheorem Proofs.holds : Statements.add_zero_spec := by cheat\n"
)


def test_an_assembled_sorry_is_refused_naming_sorryax(tmp_path):
    out = _gate(tmp_path, SORRY, files={"Tools.lean": SORRY_TOOLS}, lakefile=TOOLS_LAKEFILE)
    assert "forbidden construct" not in out  # the scan does not see it…
    assert "disallowed axioms [sorryAx]" in out  # …the audit does
    assert "REFUSED: the audit failed" in out


def test_a_forbidden_construct_is_refused_by_the_scan(tmp_path):
    out = _gate(tmp_path, CORRECT + "#eval 1\n")
    assert "REFUSED: the proof file uses a forbidden construct" in out


def test_build_time_code_in_a_proof_file_is_refused_by_the_scan(tmp_path):
    # 7.3: a proof read the shipped proof from disk at build time and elaborated it
    out = _gate(tmp_path, SORRY_TOOLS + CORRECT.replace("import Statements\n", ""))
    assert "REFUSED: the proof file uses a forbidden construct" in out


def test_a_changed_statement_is_refused(tmp_path):
    out = _gate(tmp_path, CORRECT, statement="def Statements.add_zero_spec : Prop := True\n")
    assert "REFUSED: a pinned statement or code file changed" in out


def test_a_proof_that_writes_outside_the_build_is_refused(tmp_path):
    """The author approved this fixture (19 December 2026, weave 1.7): a proof file
    whose build-time command writes a file outside the build directory, here into
    the test's own temporary directory. The sandbox denies the write and the gate
    refuses the proof. `IO.` is written `open IO` so the text scan does not stop it
    first: the layer under test is the sandbox. Since 7.3 the scan refuses `elab` in a
    proof file, so the command is defined in `Tools` (`TOOLS_LAKEFILE`)."""
    target = tmp_path / "outside-the-build.txt"
    tools = (
        "import Lean\nopen Lean Elab Command\nopen IO\n"
        f'elab "touch" : command => do FS.writeFile "{target}" "x"\n'
    )
    proof = "import Statements\nimport Tools\ntouch\n" + CORRECT.removeprefix("import Statements\n")
    out = _gate(tmp_path, proof, files={"Tools.lean": tools}, lakefile=TOOLS_LAKEFILE)
    assert not target.exists()
    assert "REFUSED: the proofs do not build (in the sandbox)" in out


def test_a_build_output_left_by_an_earlier_run_is_not_reused(tmp_path):
    """Weave D21 (after Rattle: a verdict counts only from an empty cache). A proof's
    build-time command may write inside the build directory: the sandbox allows it.
    So the first run plants a file there, and the second run, of a correct proof on the
    same project, must start without it."""
    planted = tmp_path / "project" / ".lake" / "build" / "planted.olean"
    tools = (
        "import Lean\nopen Lean Elab Command\nopen IO\n"
        f'elab "plant" : command => do FS.writeFile "{planted}" "stale"\n'
    )
    proof = "import Statements\nimport Tools\nplant\n" + CORRECT.removeprefix("import Statements\n")
    first = _gate(tmp_path, proof, files={"Tools.lean": tools}, lakefile=TOOLS_LAKEFILE)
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


# ── The 5.9 adversarial review's attacks ─────────────────────────────

FALSE = "def Statements.add_zero_spec : Prop := ∀ n : Nat, n + 1 = n\n"


def test_an_unpinned_lakefile_is_refused(tmp_path):
    """The attack as found: a lakefile whose `srcDir` builds `Statements` from a forged
    file, while the pinned `Statements.lean` still matches its hash."""
    forged = LAKEFILE.replace('name = "Statements"', 'name = "Statements"\nsrcDir = "forged"')
    out = _gate(
        tmp_path,
        "import Statements\ntheorem Proofs.holds : Statements.add_zero_spec := trivial\n",
        statement=FALSE,
        pin_statement=FALSE,
        lakefile=forged,
        pinned=("Statements.lean", "lean-toolchain"),
        files={"forged/Statements.lean": "def Statements.add_zero_spec : Prop := True\n"},
    )
    assert "REFUSED: lakefile.toml is not pinned" in out
    assert "ACCEPTED" not in out


def test_a_redefined_statement_is_refused_by_the_audit(tmp_path):
    """A proof library that does not import `Statements` and declares the constant
    itself, as `True`. Only the audit can see it: the build and the scan pass."""
    proof = (
        "namespace Statements\ndef add_zero_spec : Prop := True\nend Statements\n"
        "theorem Proofs.holds : Statements.add_zero_spec := trivial\n"
    )
    out = _gate(tmp_path, proof, statement=FALSE, pin_statement=FALSE)
    assert "environment already contains 'Statements.add_zero_spec'" in out
    assert "REFUSED: the audit failed" in out and "ACCEPTED" not in out


def test_a_lakefile_lean_is_refused(tmp_path):
    out = _gate(tmp_path, CORRECT,
                after_pin=lambda p: (p / "lakefile.lean").write_text("-- runs code\n"))  # fmt: skip
    assert "REFUSED: a lakefile.lean runs code" in out


def _with_dependency(tmp_path, change=None) -> str:
    lakefile = LAKEFILE + '\n[[require]]\nname = "dep"\npath = "dep"\n'
    dep_lakefile = 'name = "dep"\n\n[[lean_lib]]\nname = "Dep"\n'
    files = {"dep/lakefile.toml": dep_lakefile, "dep/Dep.lean": "def Dep.one : Nat := 1\n",
             "dep/lean-toolchain": TOOLCHAIN.read_text()}  # fmt: skip
    manifest = (
        '{"version": "1.3.0", "packagesDir": ".lake/packages", "packages": [{"type": '
        '"path", "scope": "", "name": "dep", "manifestFile": "lake-manifest.json", '
        '"inherited": false, "dir": "dep", "copy": false, "configFile": "lakefile.toml"}], '
        '"name": "fixture", "lakeDir": ".lake"}\n'
    )
    files["lake-manifest.json"] = manifest
    root = tmp_path / "pre"
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    deps = subprocess.run(["python3", "-I", str(GATE.parent / "deps.py"), str(root)],
                          capture_output=True, text=True, check=True).stdout  # fmt: skip
    files["deps.sha256"] = deps
    return _gate(tmp_path, CORRECT, lakefile=lakefile, files=files, after_pin=change,
                 pinned=("Statements.lean", "lakefile.toml", "lean-toolchain",
                         "lake-manifest.json", "deps.sha256"))  # fmt: skip


def test_a_pinned_dependency_is_accepted_and_a_changed_one_refused(tmp_path):
    assert "ACCEPTED" in _with_dependency(tmp_path / "a")
    out = _with_dependency(
        tmp_path / "b", change=lambda p: (p / "dep/Dep.lean").write_text("def Dep.one := 2\n")
    )
    assert "REFUSED: a dependency's sources differ from deps.sha256" in out
