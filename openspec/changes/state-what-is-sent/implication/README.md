# Each new statement implies the one it replaces (task 3.2)

`Old.lean` holds the statements of `proofs/lean/` as they were at `5f15e2d2`. `Implies.lean` proves that each statement made from the new lines implies
the old one: ten that changed, and seven that are the same by `rfl`. Lean accepted both on 27 December 2026.

It is a record, and no build runs it. To run it again at the commit that added it, copy both files into `proofs/lean/`, add them to a library of
`lakefile.toml`, and build it.
