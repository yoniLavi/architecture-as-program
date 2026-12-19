#!/usr/bin/env bash
# Regenerate lean/Cores.lean from cores/ with the pinned Charon and Aeneas, built by
# spikes/specified-architecture/s3/setup.sh. Re-pin statements.sha256 afterwards
# (a deliberate act: the pinned code changed).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
V="$HERE/../spikes/specified-architecture/s3/vendor/aeneas"
(cd "$HERE/cores" && "$V/charon/bin/charon" cargo --preset=aeneas)
"$V/bin/aeneas" -backend lean -dest "$HERE/lean" "$HERE/cores/cores.llbc"
