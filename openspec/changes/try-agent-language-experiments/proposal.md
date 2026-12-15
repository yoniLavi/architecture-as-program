# Agent languages: test the gate on a second source language, and try node reflection as a library

> **Status: proposed, not approved.** Written on 15 December 2026, after a discussion
> with the author about Armin Ronacher's post *A Language For Nobody* (13 December 2026)
> and the Blood language it mentions. The author asked for it to wait until the
> `add-paper-5` 2.7 work is done, so it does not disturb that session's tree or its runs.
> Nothing is implemented before task 0.1.

## Why

Ronacher reports that agents now build languages, and languages for agents: forks of
the Rust toolchain, and whole agent-built languages. He worries that such a language
may become "a language community of one". One example is Blood (blood-lang.org, by
Anomaly). Its site describes typed effects that "declare which services a function
uses" (`save_note needs { Fs, Clock }`), with undeclared effects a compile error. It
compiles to native code and wasm, and it is pre-release (compiler and docs "next week").
Blood's `needs` is our `with` clause at function scope, and that is convergence. But
Blood enforces it in its own compiler, and its authors report building that compiler
largely with agents.

Our gate does not trust any compiler. It derives a node's interfaces from its `with`
clause (`poc/sandbox/interfaces.py`) and holds the *built component's* imports to them
(`poc/sandbox/host.py: ungranted_imports`). So in principle it does not care what
language produced a component. That claim has not been tested. At `0d8ca2e`:

- **One source language.** All 39 crates under `poc/sandbox/rust/` are Rust (34
  committed components), built by one path (`make wasm`: cargo, `wit-bindgen`,
  `wasm-tools component new`).
- **Toolchains on the build machine:** `wasm-tools`, `cargo`, `clang` and `node` are
  present; `tinygo` is not.
- **No second language has been through the gate**, and the negative control
  (`hostile_ungranted`) is Rust too.

If agent-built languages come and go, a boundary that does not depend on the language
matters more. That makes "a component from another language goes through the gate
unchanged" a claim worth testing before a paper leans on it.

The author also floated a "recommended language" of our own for node bodies,
possibly a Blood fork. It would add no new authority. It would be about ergonomics and
**reflection**: a body able to see its own signature, contract, grants and trust labels.
Its features might also be offered to Rust and other languages as libraries. The HN
discussion of Ronacher's post had two relevant notes:

- One commenter, building an effects language with agents, found agents "cannot …
  reliably choose the effect system". Our stack already avoids this: the graph assigns
  authority, and the body does not choose it.
- BAML's author reports that agents work well with code that is "self-describing".

Both are anecdotes, not evidence. A language is a large commitment, so this change
does the cheap, measurable part first: reflection **as a library**, measured with the
generation harness we already have. Whether to build a language is left as a decision
made from that measurement.

## What Changes

- **A Blood watch entry in `docs/PRIOR-ART.md`**: what is announced and what is
  unverified. Three things to check once its compiler ships: ambient authority at the
  entry point, attenuation (narrowing) of effects, and what its wasm output imports. It
  sits beside the existing effect-system positioning (Koka, Effekt, Scala capture
  checking, Roc, Effect-TS; Paper 2 §6).
- **A second-language spike.** At least one existing node body is rebuilt in a second
  source language against the same WIT world. That build and a hostile twin with one
  ungranted import both go through the **unchanged** gate. The clean build must pass
  and the hostile one must be caught for that interface. Candidates are C (`clang` with
  `wit-bindgen c`) and JavaScript (`componentize-js`); the design picks one. The result
  is recorded as a spike `RESULT.md`. It becomes a pinned figure only if the author asks
  (open question).
- **A node-reflection library, tried in a generation pilot.** The graph and WIT generate
  a per-node module. It exposes the node's signature, contract, granted interfaces and
  trust labels as data the body can read, plus typed helpers for its contract's checks.
  A small pilot compares Rust with the library against plain Rust, using the generation
  harness. Outcomes are chosen so the library cannot win by handing over the answer
  (design D3).
- **A decision record, not a language.** The change ends with a written recommendation
  to the author on whether a recommended language is worth building, and what it would
  have to do that the library cannot.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `evaluation`: a requirement that the derivation gate is shown on a component from a
  second source language, clean and hostile, with the gate unchanged.
- `node-generation`: a requirement that a reflection-library arm is compared with
  plain Rust, never pooled with earlier runs, and never scored on an outcome the library
  gives away.

## Not in this change

- **No language is built or forked.** No Blood fork, no new compiler. That decision
  comes after task 4.
- **No paper text.** A later paper may cite this in one or two sentences. Which paper,
  and whether at all, is decided when it is written. Blood is described as announced or
  reported, never as verified.
- **No registered run.** The generation part is a pilot. A registered replication, if
  the pilot earns one, is a separate change, held to the five pre-approval steps for any
  registration.
- **No new capability kind**, no change to `caps.wit` (the registered generation run
  pins its hash), and no change to the gate's derivation.
- **No Paper 2 figure moves.** `tests/test_paper2_figures_pinned.py` stays green.
- **No paid API.** Pilot trials run on the subscription through `ClaudeCLIBackend`.

## Impact

- **Docs:** `docs/PRIOR-ART.md`.
- **Spike:** `spikes/agent-languages/` (a second-language crate or package, its built
  components, a `RESULT.md`), plus one `make` target with its own optional toolchain,
  outside `make build`, like `make wasm`.
- **Library:** a generator under `poc/sandbox/` (graph JSON + WIT → per-node Rust
  module), a crate under `poc/sandbox/rust/`, tests.
- **Generation:** one new arm in `poc/generation/`, pilot records under
  `poc/generation/runs/reflection-pilot/`, and the report's separate section.
- **Timing:** starts only after `add-paper-5` 2.7 is done. Nothing in `poc/`,
  `scripts/` or `caps.wit` is edited while a generation or architect run is in progress.
