# Proofs

The proof gate and, as they arrive, the proved cores (`openspec/changes/weave-specified-system`,
strand 5; its early probe is task 1.8).

- `gate/check.sh` — the gate, moved out of S3's spike (`spikes/specified-architecture/s3/`,
  whose own `check.sh` stays as that spike's record). Its header lists what it checks.
- `gate/Audit.lean` — the audit, run in a separate process over the compiled environment.

The gate needs Lean (elan, toolchain `v4.36.0-rc2`) and, for translated cores, the
Charon/Aeneas toolchain built by `spikes/specified-architecture/s3/setup.sh`. Its tests
(`tests/test_proof_gate.py`) are `slow` and skip without `lake`. On Linux the sandbox is
`bwrap`; where there is no sandbox, the gate refuses.
