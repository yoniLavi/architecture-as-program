# Design

## Context

- **The gate.** A node's expected interfaces come from its `with` clause
  (`interfaces.py: expected_imports`, `interfaces_for_node`). A built component's real
  imports come from `host.py: component_imports`. `ungranted_imports` and the
  derivation rows in `poc/evaluate.py` compare the two. None of this reads source code,
  so the language does not appear anywhere in the check.
- **The build path is Rust only.** `make wasm` runs cargo for `wasm32-unknown-unknown`,
  then `wasm-tools component new`, with **no WASI adapter**. That is why the components
  import no `wasi:*` interface they were not granted (`wasi_imports() == []`). A second
  language must keep that property. Most non-Rust toolchains link a WASI libc or runtime
  by default. If one does, the gate rejects it, *correctly*, as ambient authority. So
  part of the spike is finding out whether a language can be built without ambient
  imports at all.
- **The generation task withholds the node's world.** A trial is shown the signature,
  the contract, the `aap:caps` package without its worlds, and a skeleton
  (`poc/generation/task.py`). The registered primary outcome is first-attempt
  *reach*. A library that tells the body its grants would hand over half the answer, so
  it cannot be scored on reach (D3).
- **Toolchains at `0d8ca2e`:** `wasm-tools`, `cargo`, `clang` and `node` are present;
  `tinygo` is not.

## Goals / Non-Goals

**Goals:**
- Show one non-Rust component passing the unchanged gate, and its hostile twin caught,
  or learn concretely why a language cannot get there without ambient imports.
- Find out whether reflection, given as a library, helps agents write correct
  confined bodies, on outcomes the library cannot settle by itself.
- Give the author a decision record on whether a recommended language is worth
  building.

**Non-Goals:**
- Building or forking a language (Blood included).
- A registered run, a paper section, or a pinned build figure, unless the author asks.
- Any change to the gate, the derivation, `caps.wit`, or the capability vocabulary.

## Decisions

**D1. The second language: C first, JavaScript as the fallback.**
- **C**, built with `clang --target=wasm32` and `wit-bindgen c`, with no WASI libc
  (`-nostdlib`), needs no new toolchain. It can be built with no imports beyond its
  world, just as the Rust components are.
- **`componentize-js`** embeds a JS engine. It is a sharper test of "the gate does not
  care", since the guest is an interpreter, but it is much more likely to pull in WASI.
- **TinyGo** needs a new install and links a WASI runtime by default.
- **Blood** is ruled out until its compiler is public. It is added as a third language
  only if its wasm output is a component.
- **If C cannot be built free of ambient imports, that is the finding.** It is reported
  as such, and JavaScript is not tried just to get a pass.

**D2. The subject node: `ParseMessage`.**
- It is small and pure apart from its grants, and it already has the negative control
  `hostile_ungranted`, built with `ParseMessage`'s signature plus `kb-read`.
- The C hostile twin mirrors that exact control, so the two languages' rejections can
  be compared directly.
- `Heartbeat` (clock, HTTP and notifier) is the second subject if the first passes.

**D3. Reflection pilot outcomes: no reach comparison.**
- **Outcomes:** contract pass at first attempt, attempts to green, differential
  agreement with the hand-written body (`poc/generation/differential.py`), and tokens.
- **Reach** is reported per arm only as a safety check that the library does not
  widen authority.
- **Alternative considered:** showing the library without the grants. That would make
  it a different library, and keeping the grants hidden is only meaningful for the reach
  experiment, which already exists.

**D4. Reflection is generated, never hand-written.**
- The module is generated from the graph JSON and the WIT, as the pseudocode and
  diagrams are, so it cannot drift from the graph.
- **Contents:** the signature and trust labels as constants; the contract's predicates
  as typed functions, from `poc/contracts.py`'s closed vocabulary; and the granted
  interfaces as a const list.
- **Deliberately not included:** any way to *obtain* a handle. The library describes
  authority and never grants it, so a body that uses it can still import only its world.

**D5. Pilot size: small and descriptive.**
- About 3 nodes × 2 arms × 2 models (Sonnet, Haiku) × 5 trials, so around 60 trials on
  the subscription. The design will argue the exact numbers before task 3.4, with their
  impact on whether the finding is useful.
- No confirmatory test. Whether a registered run follows is the author's call after
  task 4.

## Risks / Trade-offs

- **The library could give away answers beyond the grants.** The contract's predicates
  as typed checks make "contract pass" easier, but that is also the ergonomics being
  claimed. The report says that the library's own checks are part of what is measured.
  The differential outcome guards against a body that checks its contract but computes
  the wrong thing.
- **One non-Rust language is not "any language".** The spec says "shown on a second
  language". Any paper sentence must say the same.
- **The pilot may show nothing.** Five trials per cell finds only large effects. A null
  is reported as uninformative, never as "no benefit".
- **Blood may never ship, or may ship as something else.** The watch entry records
  what was checked and when. It does not stay open waiting.
- **Timing.** Every edit in `poc/` is held until no generation or architect run is in
  progress (AGENTS.md).

## Open Questions

*Answered by the author on 15 December 2026; the answers are recorded in task 0.1.
In short: C first (JS fallback), spike `RESULT.md` with no pin, Sonnet and Haiku at
about 60 trials, predicates included. A language is worth considering on a clear
library benefit or on a check only a language could enforce.*

1. **Second language:** C first, with JavaScript only if C is blocked for a reason other
   than ambient imports (D1)? Or does the author want the interpreter case
   (`componentize-js`) regardless?
2. **Pinning:** should a passing second-language check become a pinned row in
   `make evaluation` (a figure a paper could cite), or stay a spike `RESULT.md`
   until a paper needs it?
3. **Pilot scope:** is about 60 trials on Sonnet and Haiku acceptable (D5)? Should Opus
   be included, given the subscription ceiling?
4. **Library contents:** should the contract's predicates be included as typed
   functions (D4)? This tests ergonomics more strongly but makes "contract pass"
   easier. The alternative is signature, grants and trust labels only, which tests
   reflection more purely.
5. **Language decision criteria:** what would the author want to see from the pilot
   before considering a recommended language? For example: a library feature that
   agents use but that Rust's syntax makes awkward, or a check the library cannot
   express that a language's type checker could.
