# Proofs

The proof gate and, as they arrive, the proved cores (`openspec/changes/weave-specified-system`,
strand 5; its early probe is task 1.8).

- `gate/check.sh` — the gate, moved out of S3's spike (`spikes/specified-architecture/s3/`,
  whose own `check.sh` stays as that spike's record). Its header lists what it checks.
- `gate/Audit.lean` — the audit, run in a separate process over the compiled environment.
- `cores/` — the pure cores of the proved node bodies (Rust, a workspace of its own):
  so far task 1.8's probe, `SendMoney` (`lib_send_money`) and `ComposeDigest`
  (`node_compose_digest`). `cores/tests/differential.rs` holds each to a verbatim copy
  of the shipped logic on generated inputs (`cargo test` in `cores/`).
- `translate.sh` — regenerates `lean/Cores.lean` from `cores/` with Charon and Aeneas.
- `lean/` — the Lean project: `Cores.lean` (generated, never edited), `Statements.lean`
  (written by hand on the gate's side) and `Proofs.lean`. `statements.sha256` pins the
  first two. `make proofs` runs the differential tests and the gate; by hand:

      proofs/gate/check.sh proofs/lean proofs/statements.sha256 Cores Proofs \
        Proofs.send_money_holds=Statements.send_money_spec \
        Proofs.compose_digest_holds=Statements.compose_digest_spec

The gate needs Lean (elan, toolchain `v4.36.0-rc2`) and, for translated cores, the
Charon/Aeneas toolchain built by `spikes/specified-architecture/s3/setup.sh`. Its tests
(`tests/test_proof_gate.py`) are `slow` and skip without `lake`. On Linux the sandbox is
`bwrap`; where there is no sandbox, the gate refuses.
