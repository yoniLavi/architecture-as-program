# Tasks

## 0. Approval and timing

- [ ] 0.1 The author approves the proposal and answers `design.md`'s open questions 1–5; the answers are recorded here. Verify: this task's entry names each answer.
  - **Answered 15 December 2026** (questions tool); **approval itself still pending**:
    1. Language: **C first, JavaScript fallback** only if C is blocked for a reason other than ambient imports.
    2. Pinning: **spike `RESULT.md` for now**. Task 2.5 does not run unless a paper needs the figure.
    3. Pilot: **Sonnet + Haiku, about 60 trials.** No Opus.
    4. Library contents: **include the contract's predicates** as typed checks. The differential outcome does the real work, and the report says so.
    5. Bar for a language: **a clear library benefit** (attempts to green or differential agreement), and/or **a check a library cannot express**, which only a language's type checker could enforce (e.g. refinement types for bounds). Awkwardness in Rust and token savings alone were not chosen as grounds.
- [ ] 0.2 Confirm `add-paper-5` 2.7 is done and no generation or architect run is in progress before any edit outside `openspec/` and `docs/`. Verify: `openspec list` shows 2.7's tasks ticked, and no harness process is running.

## 1. Prior art

- [ ] 1.1 Add a Blood watch entry to `docs/PRIOR-ART.md`, next to the effect-system entries. It records what is announced (typed effects as `needs`, native and wasm, no unsafe), what is unverified, the date read, and the three checks: entry-point ambient authority, effect attenuation, and wasm imports. Ronacher's post is cited as a practice signal. Verify: the entry exists, and every Blood claim in it is marked announced or reported.
- [ ] 1.2 If Blood's compiler is public when this task runs, carry out the three checks and record the result. Otherwise record "not yet public" with the date. Verify: the entry states one or the other.

## 2. Second-language spike

- [ ] 2.1 Build `ParseMessage`'s body in the language chosen at 0.1 (D1), against its WIT world, under `spikes/agent-languages/`, with no WASI libc or adapter. Verify: `wasm-tools component wit` on the output shows only the world's imports, and `wasi_imports()` on it returns `[]`. If neither holds, record exactly which imports appear and why, and stop at 2.4.
- [ ] 2.2 Build the hostile twin, mirroring `hostile_ungranted` (the same signature plus `kb-read`). Verify: `ungranted_imports` names `kb-read` and nothing else.
- [ ] 2.3 Run both components through the unchanged gate and run the clean one on the confined tier against `ParseMessage`'s contract inputs. Verify: a test under `tests/` passes for the clean component, catches the hostile one, and skips without the toolchain. `git diff` shows no change to `interfaces.py` or to the gate's functions in `host.py`.
- [ ] 2.4 Add a `make` target for the spike's toolchain, outside `make build`, and write `spikes/agent-languages/RESULT.md`. Verify: `make build` passes on a machine without the toolchain, and `tests/test_paper2_figures_pinned.py` passes.
- [ ] 2.5 If the answer to 0.1 open question 2 was "pin it", add the second-language rows to `make evaluation` as a separate block that leaves the Rust rows unchanged. Verify: a pin test fails if the hostile row stops being caught.

## 3. Node-reflection library and pilot

- [ ] 3.1 Write the generator: graph JSON + WIT → a per-node Rust module, with the contents answered at 0.1 open question 4 (D4) and no handle-producing API. Verify: generating twice gives byte-identical output, and a test fails if the module exposes any function returning a capability handle.
- [ ] 3.2 Port one hand-written body to use the module, and run it through the gate and its contract. Verify: the gate passes it with the same imports as the original, and the contract and differential checks agree with the original.
- [ ] 3.3 Add the reflection arm to `poc/generation/` (task and prompt) and the report's separate pilot section. Verify: a test shows the two arms' tasks differ only in the module and its introduction, and that the pilot's counts appear in no other section's totals.
- [ ] 3.4 Fix the pilot's numbers (nodes, models, trials) with the argued impact of each on whether the finding is useful, and get the author's go. Verify: the numbers and the author's go are recorded here.
- [ ] 3.5 Run the pilot at low priority with progress output (done/total, elapsed, written to a log). Verify: records under `poc/generation/runs/reflection-pilot/`; `make generation` renders the section; reach is shown per arm only as a safety check.

## 4. Decision record

- [ ] 4.1 Write a recommendation to the author on a recommended language: what the pilot showed, which library features agents used, what (if anything) only a language could add, and whether a Blood fork or a fresh language would fit. Verify: the record is in this change's `design.md` under a "Findings" heading, and the decision is put to the author with the questions tool.

## 5. Verify and close

- [ ] 5.1 Two read-only subagents, in parallel: conformance (every requirement, scenario and task's *Verify* against the code and tests) and adversarial review (bugs, tests passing for the wrong reason, claims that overstate or understate). Each is briefed with the change and the code, never with conclusions. Verify: each finding is recorded here with what was done about it.
- [ ] 5.2 Run `make build` and `make spec-check`. Verify: both pass.

## Workflow follow-up

- Archive with the author's go (`openspec-archive-change`), running `make spec-check` before and after.
- If a recommended language is approved at 4.1, it is a new change.
