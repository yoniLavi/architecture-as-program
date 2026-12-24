#!/usr/bin/env bash
# The proof gate (weave task 1.8, P1.1; moved out of S3's spike, whose own check.sh
# stays as that spike's record). Does a Lean project's proof library prove the pinned
# statements about the pinned code, with nothing assumed?
#
#   check.sh <project> <pins> <base> <proof-lib> <theorem>=<statement> ...
#
#   <project>    a Lake project with the libraries named in <pins> and <proof-lib>
#   <pins>       `shasum -a 256` lines, relative to <project>: the statement and code
#                files the gate owns (the prover may not change them)
#   <base>       the module whose constants the gate trusts and does not replay
#                (`Aeneas` for translated cores, so the cores themselves are replayed;
#                `Init` for a project without it)
#   <proof-lib>  the library holding the proofs (its root module is audited)
#
# Exit 0 only if:
#   1. every pinned file matches its hash, and the pins cover how the project builds:
#      `lakefile.toml` (a `lakefile.lean` runs code, and is refused) and
#      `lean-toolchain`, and, if the lakefile requires a package, `lake-manifest.json`
#      and `deps.sha256`, which `deps.py` must reproduce from the packages' sources.
#      (The 5.9 adversarial review got a false statement accepted by an unpinned
#      lakefile whose `srcDir` built `Statements` from another file.);
#   2. a text scan of the proof library finds no axiom, opaque, kernel escape, or
#      build-time code execution command (defence in depth only: a macro can
#      assemble any of them, which is why 3-6 exist);
#   3. the project's build directory is emptied, and every library except the proofs
#      builds *first*, from source, outside the proof's reach, and its compiled
#      .olean files are hashed. Emptying it first matters: the sandbox lets a proof's
#      build write in the build directory, so an earlier run's proof could have left
#      compiled statements there that a later build would reuse (weave D21, after
#      Rattle: a verdict counts only from an empty cache);
#   4. the proofs build inside a sandbox with no network and no writes outside the
#      build directory (macOS `sandbox-exec`; Linux `bwrap`). Where neither exists
#      the gate refuses: a proof file runs code at build time;
#   5. the compiled non-proof libraries are unchanged after that build;
#   6. Audit.lean, a separate process that never elaborates the proof file, finds
#      each theorem's type to be *exactly* its statement constant, declared in the
#      statements module and identical to that module's own, its axioms within
#      propext/Classical.choice/Quot.sound, and every constant outside <base>
#      accepted again by the kernel.
set -euo pipefail
[ $# -ge 5 ] || { echo "usage: check.sh <project> <pins> <base> <proof-lib> thm=stmt ..."; exit 2; }
GATE="$(cd "$(dirname "$0")" && pwd)"
PROJECT="$(cd "$1" && pwd)"; PINS="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
BASE="$3"; PROOFS="$4"; shift 4
LOG="$(mktemp -t proof-gate.XXXXXX)"
# What a failed build said: its errors, the first ones whole, and the log's end only where
# it named none. Lean prints a file's warnings after its errors, so the last 30 lines alone
# hid the error from the prover in 14 of 48 refusals (weave 8.1).
errors() {
  awk '/^(warning|info|trace):/ || /^(✔|✖|⚠|ℹ) \[/ {on = 0}
       /^error: / {on = !/^error: (build failed|Lean exited with code)/}
       /^Some required targets logged failures/ {on = 0}
       on && said < 6000 {print; said += length($0) + 1; any = 1}
       END {exit !any}' "$LOG" || tail -30 "$LOG"
}
cd "$PROJECT"

shasum -a 256 -c "$PINS" >/dev/null 2>&1 || {
  echo "REFUSED: a pinned statement or code file changed"; exit 1; }
pinned() { awk '{print $2}' "$PINS" | grep -qx "$1"; }
[ ! -e lakefile.lean ] || { echo "REFUSED: a lakefile.lean runs code; use lakefile.toml"; exit 1; }
for f in lakefile.toml lean-toolchain; do
  pinned "$f" || { echo "REFUSED: $f is not pinned"; exit 1; }
done
if grep -q '^\[\[require\]\]' lakefile.toml; then
  for f in lake-manifest.json deps.sha256; do
    pinned "$f" || { echo "REFUSED: $f is not pinned"; exit 1; }
  done
  python3 -I "$GATE/deps.py" "$PROJECT" | cmp -s - deps.sha256 || {
    echo "REFUSED: a dependency's sources differ from deps.sha256"; exit 1; }
fi

PROOF_FILES="$(find "$PROOFS.lean" "$PROOFS" -name '*.lean' 2>/dev/null || true)"
[ -n "$PROOF_FILES" ] || { echo "REFUSED: no proof library $PROOFS"; exit 1; }
# Also anything that defines syntax or runs code at elaboration: the 7.3 review had a
# proof read a file at build time and elaborate it (the sandbox denies writes, not reads).
FORBIDDEN='^\s*(axiom|opaque|unsafe|@\[extern|@\[implemented_by|initialize|builtin_initialize|elab|elab_rules|macro|macro_rules|syntax|declare_syntax_cat)|debug\.skipKernelTC|native_decide|ofReduceBool|#eval|run_cmd|run_elab|run_meta|run_tac|IO\.|readFile|include_str|include_bytes|runParserCategory|Lean\.Elab|Lean\.Parser|sorry|sorryAx'
# shellcheck disable=SC2086
if grep -nE "$FORBIDDEN" $PROOF_FILES; then
  echo "REFUSED: the proof file uses a forbidden construct"; exit 1
fi

# A clean build for every verdict: nothing an earlier run left in the project's build
# directory is reused. (Dependencies' builds, Aeneas's included, live in their own
# directories, which the sandbox never lets a proof write.)
rm -rf .lake/build

# Every library but the proofs: read from the lakefile's [[lean_lib]] names.
LIBS="$(awk '/^\[\[lean_lib\]\]/{f=1;next} f&&/^name *=/{gsub(/[" ]/,"",$0); sub(/name=/,"",$0); print; f=0}' lakefile.toml | grep -vx "$PROOFS" | tr '\n' ' ')"
# shellcheck disable=SC2086
lake build $LIBS >"$LOG" 2>&1 || { echo "REFUSED: the pinned code does not build"; errors; exit 1; }
OLEANS=""
for lib in $LIBS; do OLEANS="$OLEANS .lake/build/lib/lean/$lib.olean"; done
# shellcheck disable=SC2086
before="$(shasum -a 256 $OLEANS)"

mkdir -p .lake/build/tmp
BUILD="$(cd .lake/build && pwd -P)"
# The build's temporary files go inside the build directory too: the per-user temp
# tree (/private/var/folders on macOS) holds every other process's temp files, so it
# is no more the build's to write than the home directory is (weave 1.7).
export TMPDIR="$BUILD/tmp"
# A limit, stated (the 5.9 adversarial review, untested): the macOS profile denies
# network and writes but allows the rest, process-exec and mach-lookup included, so a
# command run at build time could ask a service outside the sandbox to write for it.
# Lake must run `lean`, so process-exec stays; the audit and the clean build bound what
# such a write could do to a verdict, and the pins what it could do to a statement.
case "$(uname -s)" in
  Darwin)
    PROFILE="(version 1)(allow default)(deny network*)(deny file-write*)
(allow file-write* (subpath \"$BUILD\") (literal \"/dev/null\"))"
    SANDBOX=(sandbox-exec -p "$PROFILE") ;;
  Linux)
    command -v bwrap >/dev/null || { echo "REFUSED: no sandbox (install bubblewrap)"; exit 1; }
    SANDBOX=(bwrap --ro-bind / / --dev /dev --proc /proc --tmpfs /tmp
             --bind "$BUILD" "$BUILD" --unshare-net --die-with-parent --chdir "$PROJECT") ;;
  *) echo "REFUSED: no sandbox on $(uname -s)"; exit 1 ;;
esac
"${SANDBOX[@]}" lake build "$PROOFS" >"$LOG" 2>&1 || {
  echo "REFUSED: the proofs do not build (in the sandbox)"; errors; exit 1; }

# shellcheck disable=SC2086
after="$(shasum -a 256 $OLEANS)"
[ "$before" = "$after" ] || {
  echo "REFUSED: building the proofs changed the compiled statements or code"; exit 1; }

lake env lean --run "$GATE/Audit.lean" "$BASE" "$PROOFS" "$@" || {
  echo "REFUSED: the audit failed"; exit 1; }
echo "ACCEPTED"
