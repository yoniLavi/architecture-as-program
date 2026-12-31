ROOT := $(shell git rev-parse --show-toplevel)
DIST := $(ROOT)/dist
# Typst's bundled fonts only, so a PDF is the same bytes on every machine. Without
# this, a machine with DejaVu installed (the Ubuntu CI runner) embeds its own copy in
# place of the bundled one, and Paper 4's record PDF (built by CI) differed from the
# local build in that font's header bytes (21 November 2026).
TYPST := typst compile --ignore-system-fonts
PY   := uv run python3
# The evaluation harness is the one build step that is not stdlib-only: it reports
# capability-boundary overhead and sandbox-tier results, both of which need
# wasmtime (the `poc` group). `uv run --group poc` installs it on demand, so this
# needs no separate setup step in CI.
PY_POC := uv run --group poc python3

# ── Shared research artifact ─────────────────────────────────────────
# graphs/*.json and diagrams/*.typ live at the repository root and back
# every *living* paper. Their rendered figures land in dist/graphs and
# dist/diagrams; living papers reference them root-absolutely (/dist/...).
GRAPHS_SRC := $(filter-out graphs/schema.json,$(wildcard graphs/*.json))
GRAPHS_TXT := $(patsubst graphs/%.json,$(DIST)/graphs/%.graph,$(GRAPHS_SRC))
GRAPHS_SVG := $(patsubst graphs/%.json,$(DIST)/graphs/%.svg,$(GRAPHS_SRC))

DIAGRAMS_SRC := $(wildcard diagrams/*.typ)
DIAGRAMS_SVG := $(patsubst diagrams/%.typ,$(DIST)/diagrams/%.svg,$(DIAGRAMS_SRC))

# ── Paper corpus ─────────────────────────────────────────────────────
# Documents live under papers/<id>/; outputs under dist/papers/<id>/.
#
# Paper 1 is frozen *and published* (papers/01-vision/PUBLISHED.json), so it
# is not built at all: the build serves the files stored under
# papers/01-vision/published/ — the Zenodo PDF byte-for-byte, plus web copies
# and figures rendered once and frozen — and check-freeze holds them to the
# checksums in the marker. Rebuilding it would route the published paper
# through shared inputs (filter, CSL, bibliography, typst and pandoc versions)
# that move with the living papers; it did, until September 2026. Its frozen
# sources stay in the tree as the provenance of the record, guarded as before.
P1_DIR := papers/01-vision
P1_OUT := $(DIST)/papers/01-vision
P1_STORE := $(P1_DIR)/published
P1_SERVED := $(patsubst $(P1_STORE)/%,$(P1_OUT)/%,$(shell find $(P1_STORE) -type f))
P1_DOCS := $(P1_OUT)/proposal.pdf $(P1_OUT)/proposal.md $(P1_OUT)/proposal.html

# Publication-named PDF alias. Convention: each paper's PDF is also emitted as
# a citable, self-identifying copy named lavi-<year>-<slug>.pdf — the file to
# upload to venues. Internal build names stay proposal.*. The year is finalised
# at publication. Papers 1–3 are published, and each served name is its Zenodo
# record's file, copied from papers/<id>/published/.

# Every published paper is served, as Paper 1 is (the author, 21 November 2026,
# `serve-published-papers`). Papers 2 and 3 are versioned, not frozen: each serves
# papers/<id>/published/ (the Zenodo PDF byte-for-byte, and web copies and figures
# rendered once), held to the checksums in its RECORD.json by check-freeze. Its
# source still builds, but only as a *draft* under dist/drafts/<id>/, which Pages
# does not deploy: `make paper2-draft`, to read a revision before a new version is
# published. Publishing that version replaces the store and the marker's checksums
# in one commit.
#
# Paper 2 (published 29 October 2026, doi:10.5281/zenodo.23057135). Its draft
# typesets the crossing cost, so it needs the measured `evaluation`.
P2_DIR := papers/02-demonstrator
P2_OUT := $(DIST)/papers/02-demonstrator
P2_STORE := $(P2_DIR)/published
P2_SERVED := $(patsubst $(P2_STORE)/%,$(P2_OUT)/%,$(shell find $(P2_STORE) -type f))
P2_RECORD_PDF := lavi-2026-confinement-by-construction.pdf
P2_DRAFT := $(DIST)/drafts/02-demonstrator
P2_DRAFT_DOCS := $(P2_DRAFT)/proposal.pdf $(P2_DRAFT)/proposal.md $(P2_DRAFT)/proposal.html

# Paper 3 (published 16 November 2026, doi:10.5281/zenodo.24043532): the generation
# experiment. Its draft typesets from dist/generation.json and
# dist/evaluation-feed.json. (An earlier holder of the ordinal, the method paper, was
# merged into Paper 2 on 30 September 2026; its last text is at the tag
# paper-3-before-merge. The ordinal was reclaimed for this paper on 10 October 2026.)
P3_DIR := papers/03-generation
P3_OUT := $(DIST)/papers/03-generation
P3_STORE := $(P3_DIR)/published
P3_SERVED := $(patsubst $(P3_STORE)/%,$(P3_OUT)/%,$(shell find $(P3_STORE) -type f))
P3_RECORD_PDF := lavi-2026-granted-by-claim.pdf
P3_DRAFT := $(DIST)/drafts/03-generation
P3_DRAFT_DOCS := $(P3_DRAFT)/proposal.pdf $(P3_DRAFT)/proposal.md $(P3_DRAFT)/proposal.html
P3_DATA := $(DIST)/generation.json $(DIST)/evaluation-feed.json

# Paper 4: the architect and its reviewers. Published 21 November 2026
# (RECORD.json) and served, not built, like Papers 2 and 3. Its source still builds
# as a draft (`make paper4-draft`), typeset from dist/architect.json,
# dist/agentdojo-banking.json, and the post-hoc block of dist/slice.json.
P4_DIR := papers/04-architect
P4_OUT := $(DIST)/papers/04-architect
P4_STORE := $(P4_DIR)/published
P4_SERVED := $(patsubst $(P4_STORE)/%,$(P4_OUT)/%,$(shell find $(P4_STORE) -type f))
P4_RECORD_PDF := lavi-2026-reviewed-before-it-runs.pdf
P4_DRAFT := $(DIST)/drafts/04-architect
P4_DRAFT_DOCS := $(P4_DRAFT)/proposal.pdf $(P4_DRAFT)/proposal.md $(P4_DRAFT)/proposal.html
P4_DATA := $(DIST)/architect.json $(DIST)/agentdojo-banking.json $(DIST)/slice.json

# Paper 5, *Which Code Must Be Read* (add-paper-5): a draft only (`make paper5-draft`). It is
# not part of `build`, and nothing under dist/drafts is deployed.
P5_DIR := papers/05-reading
P5_DRAFT := $(DIST)/drafts/05-reading
P5_DRAFT_DOCS := $(P5_DRAFT)/proposal.pdf $(P5_DRAFT)/proposal.md $(P5_DRAFT)/proposal.html
P5_DATA := poc/change/listed.json poc/example_lines.json poc/made_up.json $(DIST)/reading-list.json $(DIST)/unseen-cases.json $(DIST)/change-review.json $(DIST)/hostile-code.json $(DIST)/second-attack.json $(DIST)/others-systems.json $(DIST)/shorter-lists.json graphs/customer-support.json $(DIST)/graphs/customer-support-to-read.svg

# Inspector figures: committed screenshots regenerated by the UI's e2e run
# (`make ui-e2e`), copied into dist/ for Paper 2 the same way the committed
# WASM artifacts serve the tests — the corpus build itself never needs Node.
#
# Which screenshots Paper 2 actually uses is *derived from the paper source*
# rather than listed here, on the same single-source principle as the graph
# figures: the paper references one of the five, and hardcoding that filename
# would either ship four unused images or silently break the HTML the day a
# second figure is added. Only the referenced ones are staged and copied.
UI_FIGS_USED := $(sort $(shell grep -oh '/dist/ui/[A-Za-z0-9_-]*\.png' $(P2_DIR)/proposal.typ | sed 's|/dist/ui/||'))
UI_FIGS := $(addprefix $(DIST)/ui/,$(UI_FIGS_USED))

# Deprecated compatibility aliases: dist/proposal.{pdf,md,html} are copies of
# Paper 2's outputs, kept for one transition so existing inbound links and the
# GitHub Pages deploy keep working. Remove once those links point at
# dist/papers/02-demonstrator/ (see README).
ALIASES := $(DIST)/proposal.pdf $(DIST)/proposal.md $(DIST)/proposal.html

# ── Lab notebook ─────────────────────────────────────────────────────
# One entry per experiment (notebook/README.md, `add-lab-notebook`): notebook/<id>/entry.typ,
# built like a paper into dist/notebook/<id>/entry.{pdf,md,html}. An entry is not a
# publication and no paper cites one (scripts/check-notebook.py). Its figures come from
# the generated artifacts its entry.json lists ("/dist/…", read root-absolutely, as the
# papers do); every entry is rebuilt when any listed artifact changes.
NB_SRC  := $(wildcard notebook/*/entry.typ)
NB_IDS  := $(patsubst notebook/%/entry.typ,%,$(NB_SRC))
NB_OUT  := $(DIST)/notebook
NB_DOCS := $(foreach id,$(NB_IDS),$(NB_OUT)/$(id)/entry.pdf $(NB_OUT)/$(id)/entry.md $(NB_OUT)/$(id)/entry.html)
NB_DATA := $(sort $(patsubst /dist/%,$(DIST)/%,$(shell cat /dev/null $(wildcard notebook/*/entry.json) | grep -o '"/dist/[^"]*"' | tr -d '"')))

.PHONY: developer-standins seeder-tool seeds-P seeds-T observe-P observe-references classify-P readers-pilot slack-pilot developer-agent-pilot experiment-pilot belief-pilot experiment-rehearsal experiment-check mutations build clean validate-graphs test wasm check-freeze check-hedges check-corpus-citations check-notebook grammar evaluation evaluation-pins evaluation-feed generation agentdojo-banking architect slice grants figures paper1 paper2 paper3 paper4 paper2-draft paper3-draft paper4-draft paper5-draft notebook aliases api ui ui-check ui-e2e spec-check proofs change-proof check-proofs check-obligations obligations reading-list proof-of-rule

build: validate-graphs check-freeze check-hedges check-corpus-citations check-notebook check-proofs check-obligations obligations reading-list grammar evaluation-pins evaluation-feed generation agentdojo-banking architect slice grants figures paper1 paper2 paper3 paper4 notebook aliases
	@echo "Build complete."

grammar: $(DIST)/grammar.md
# The demonstrator's evidence in two parts. `evaluation-pins` (every build) runs every
# pin of poc/evaluate.py: corpus verdicts and reason classes, the graph-to-binary
# derivation, the injection traces, the tier table. It takes no measurement and writes
# no artifact. `evaluation` (on demand, and for Paper 2's draft) is the full run: it
# also times the capability crossing and refuses a figure outside the pinned band. That
# figure is a property of the machine, and no served paper typesets it, so it is not
# a build step (the author, 21 November 2026, `serve-published-papers`).
evaluation-pins:
	@$(PY_POC) -m poc.evaluate --pins-only
evaluation: $(DIST)/evaluation.md $(DIST)/evaluation.json
figures: $(GRAPHS_SVG) $(DIAGRAMS_SVG)
evaluation-feed: $(DIST)/evaluation-feed.md
generation: $(DIST)/generation.md
agentdojo-banking: $(DIST)/agentdojo-banking.md
architect: $(DIST)/architect.md
slice: $(DIST)/slice.md
grants: $(DIST)/grants.md
paper1: $(P1_SERVED) $(P1_DOCS)
paper2: $(P2_SERVED) $(P2_OUT)/proposal.pdf
paper3: $(P3_SERVED) $(P3_OUT)/proposal.pdf
paper2-draft: $(P2_DRAFT_DOCS) $(P2_DRAFT)/$(P2_RECORD_PDF)
paper3-draft: $(P3_DRAFT_DOCS) $(P3_DRAFT)/$(P3_RECORD_PDF)
paper4: $(P4_SERVED) $(P4_OUT)/proposal.pdf
paper4-draft: $(P4_DRAFT_DOCS) $(P4_DRAFT)/$(P4_RECORD_PDF)
paper5-draft: $(P5_DRAFT_DOCS)
notebook: $(NB_DOCS)
aliases: $(ALIASES)

# Grammar card — built from scripts/type_parser.py and the canonical
# graph JSONs so that the documented grammar and subtype rules cannot
# drift from the implementation without failing the build.
$(DIST)/grammar.md: scripts/emit-grammar.py scripts/type_parser.py $(GRAPHS_SRC) | $(DIST)
	$(PY) scripts/emit-grammar.py

# Evaluation artifact — the demonstrator's own evidence, run and consolidated:
# the graph-mutation corpus (each case pinned to an expected verdict *and* the
# reason class it must be caught by), the capability-boundary overhead against
# the stated envelope, and the prompt-injection outcome on both tiers. Emits both
# evaluation.md (for a reader) and evaluation.json (what Paper 2 typesets from).
# Generated like the grammar card so the paper's Evaluation section cannot drift
# from the code: a divergence from a pin fails the build rather than quietly
# rewriting the table.
POC_SRC  := $(wildcard poc/*.py) $(wildcard poc/sandbox/*.py)
POC_WASM := $(wildcard poc/sandbox/wasm/*.wasm)
$(DIST)/evaluation.md: $(POC_SRC) $(POC_WASM) $(GRAPHS_SRC) scripts/graph_validator.py scripts/type_parser.py | $(DIST)
	$(PY_POC) -m poc.evaluate

# One run, two serialisations: evaluation.md for a reader, evaluation.json for
# Paper 2's Evaluation section, which loads it with typst's `json()` so its
# tables are typeset from the run rather than transcribed from it. Both come out
# of the single recipe above (this make is 3.81 — no grouped `&:` targets), so
# this rule only has to establish the ordering and assert the file appeared.
$(DIST)/evaluation.json: $(DIST)/evaluation.md
	@test -f $@ || { echo "poc.evaluate did not write $@" >&2; exit 1; }

# Feed-triage evaluation artifact — the service's own evidence, pinned like the
# one above and written to its *own* files, so that nothing about the service can
# move a figure Paper 2 typesets from evaluation.json: a corpus of rewirings,
# each component held to its `with` clause, the tier table, and a hostile-feed
# corpus run through the whole service on both tiers. The hostile run serves its
# feeds from a server on 127.0.0.1 (stdlib, ephemeral port); nothing else is
# contacted and no model is called. Emits evaluation-feed.md and .json.
# The committed exports it typesets (the live run log, the recording period, the
# replays) are inputs too: a re-export must rebuild the artifact.
FEED_SRC := $(wildcard poc/feeds/*.py) $(wildcard poc/feeds/corpus/*) $(wildcard poc/feeds/*.json) \
	$(wildcard poc/feeds/history/*.json) $(wildcard poc/feeds/history/replays/*.json)
$(DIST)/evaluation-feed.md: $(POC_SRC) $(POC_WASM) $(FEED_SRC) $(GRAPHS_SRC) scripts/graph_validator.py scripts/type_parser.py | $(DIST)
	$(PY_POC) -m poc.evaluate_feed

# Generation-experiment artifact — the node-generation experiment's results,
# rendered from the committed trial records (poc/generation/results.json, derived
# from poc/generation/runs/). Stdlib-only and offline: this step calls no model
# and builds no crate, so the build needs neither a subscription nor a Rust
# toolchain. Running trials is `python -m poc.generation.harness`, by hand. The
# one pin: the hand-written bodies must pass the same pipeline clean, or the
# report is refused.
$(DIST)/generation.md: poc/generation/report.py poc/generation/results.json poc/generation/registration.json | $(DIST)
	$(PY) -m poc.generation.report

# Paper 4's AgentDojo banking harness, rendered from committed records: the banking
# corpus, the oracle plans and their predictions, and the undefended baseline.
# Stdlib-only and calls no model; the runs themselves are `poc.agentdojo.harness`
# and `poc.agentdojo.baseline`, never a build step.
AGENTDOJO_RECORDS := $(wildcard poc/agentdojo/records/*.json poc/agentdojo/records/baseline/*/*.jsonl poc/agentdojo/predictions/*.json)
$(DIST)/agentdojo-banking.md: poc/agentdojo/report.py poc/agentdojo/corpus.py $(AGENTDOJO_RECORDS) | $(DIST)
	$(PY) -m poc.agentdojo.report $(DIST)

# Paper 4's architect and reviewers: the registered pretext experiment and the pilot,
# rendered from committed records. Stdlib-only and calls no model; the runs are
# `poc.architect.run`, never a build step.
ARCHITECT_RECORDS := $(wildcard poc/architect/registration.json poc/architect/runs/*/*/*.json poc/architect/runs/*/*.json poc/architect/predictions/*.json poc/agentdojo/records/idle-pass.json)
$(DIST)/architect.md: poc/architect/report.py $(ARCHITECT_RECORDS) | $(DIST)
	$(PY) -m poc.architect.report $(DIST)

# The vertical slice (openspec/changes/add-vertical-slice): from committed records and
# the author's verdict files; calls no model. Exploratory, and in no paper, except its
# `post_hoc` block: the two replays over the registered records, which Paper 4
# reports as labelled post-hoc analyses (the author, 16 November 2026).
SLICE_RECORDS := $(wildcard poc/slice/*.py poc/slice/runs/*/*.json poc/slice/verdicts/*.json)
$(DIST)/slice.md: $(SLICE_RECORDS) $(ARCHITECT_RECORDS) | $(DIST)
	$(PY) -m poc.slice.report $(DIST)

# The former grants paper's evidence, now notebook entry 01's (openspec/changes/archive/2026-12-19-add-paper-5 1.1): the bind, split and provenance
# records, rendered into dist/grants.{md,json}. Stdlib-only, imports no AgentDojo (the
# static payee count is read from its committed record), and calls no model.
GRANTS_RECORDS := $(wildcard poc/slice/grants.py poc/slice/runs/bind/*.json poc/slice/runs/split/*.json poc/agentdojo/records/known-payee-plans.json poc/agentdojo/records/bound-oracle-plans.json poc/agentdojo/records/payee-count.json poc/agentdojo/records/value-provenance.json poc/architect/runs/value-near-target/*.json poc/architect/runs/value-near-target/voided/*.json poc/agentdojo/records/idle-pass.json poc/agentdojo/predictions/known-payees.json poc/architect/records/cost-model-pilot.json poc/architect/records/cost-model-simulation.json poc/architect/records/cost-registered.json poc/slice/grants_records.py poc/slice/grants_second.py poc/architect/records/second-registered.json $(wildcard poc/agentdojo/records/attack-search*/*/*.jsonl poc/agentdojo/records/attack-search-near-target/plan.json poc/agentdojo/records/recipient-count.json poc/agentdojo/records/workspace-oracle-plans.json poc/agentdojo/records/structured-oracle.json poc/architect/runs/cost-pilot/*.json poc/architect/runs/workspace-pilot/*.json poc/architect/runs/workspace-pilot/before-list-check/*.json poc/architect/runs/hardened-pilot/*.json))
$(DIST)/grants.md: $(GRANTS_RECORDS) | $(DIST)
	$(PY) -m poc.slice.grants $(DIST)

$(DIST)/grants.json: $(DIST)/grants.md
	@test -f $@ || { echo "poc.slice.grants did not write $@" >&2; exit 1; }

# Notebook entry 02's evidence (weave 8.1), from the experiment's committed records.
# Stdlib-only, and calls no model.
$(DIST)/weave.json: poc/experiment_render.py poc/records.py $(wildcard poc/experiment-runs/*.json poc/experiment-runs/*/*.json poc/experiment-ended/*/develop.log poc/experiment-ended/*/*/*.json poc/experiment-ended/*/*.jsonl poc/experiment-corrected/*.json) | $(DIST)
	$(PY) -m poc.experiment_render

# Notebook entry 03's evidence (second-coverage-run), likewise from committed records.
$(DIST)/coverage.json: poc/coverage_render.py poc/records.py $(wildcard poc/coverage-runs/*.json poc/coverage-corrected/*.json) poc/experiment-corrected/B.classified.json poc/experiment-corrected/B.sent-only.json | $(DIST)
	$(PY) -m poc.coverage_render

# Written beside it, and read by entry 02's addendum too.
$(DIST)/coverage-banking.json: $(DIST)/coverage.json ;

# Notebook entry 04's evidence (measure-stated-contracts), likewise from committed records.
# There are 2,200 records, so the reports stand for them.
$(DIST)/contracts.json: poc/authoring_render.py poc/records.py poc/authoring-runs/report.json poc/authoring-followup-runs/report.json poc/authoring-followup-registration.json poc/authoring/posthoc.json poc/authoring/false-readings.json | $(DIST)
	$(PY) -m poc.authoring_render

# Notebook entry 05's evidence (measure-change-review), likewise from committed records.
$(DIST)/change-review.json: poc/change/render.py poc/change/registration.json poc/change/past-kinds.json poc/change/posthoc.json poc/change/pilot/report.json poc/change/runs/report.json poc/change/runs/readings.jsonl poc/change/runs/pages.tar.xz $(wildcard poc/change/runs/*/alterations.jsonl) | $(DIST)
	$(PY) -m poc.change.render

# Notebook entry 06's evidence (check-on-unseen-cases), likewise from committed records.
$(DIST)/unseen-cases.json: poc/change/unseen_render.py poc/change/render.py poc/change/second.py poc/change/unseen-registration.json poc/change/unseen-kinds.json poc/change/unseen-posthoc.json poc/change/posthoc.json poc/change/runs/report.json poc/change/runs/readings.jsonl poc/change/unseen-runs/report.json poc/change/unseen-runs/readings.jsonl $(wildcard poc/change/runs/*/alterations.jsonl) $(wildcard poc/change/unseen-runs/*/alterations.jsonl) | $(DIST)
	$(PY) -m poc.change.unseen_render

# Notebook entry 07's evidence (write-checks-as-rules), likewise from committed records.
$(DIST)/check-rules.json: poc/change/rules_render.py poc/change/stage_one.py poc/change/rules.py poc/change/unseen_render.py poc/change/acceptance-rules.md poc/change/rules/stage-one.json poc/change/rules/reading.json poc/change/unseen-runs/readings.jsonl $(wildcard poc/change/rules/asked/*.json) $(wildcard poc/change/rules/alarms/*.json) $(wildcard poc/change/rules/written/*/*/*.json) $(wildcard poc/change/unseen-runs/*/alterations.jsonl) | $(DIST)
	$(PY_POC) -m poc.change.rules_render

# Notebook entry 08's evidence (say-which-code-to-read), likewise from committed records.
$(DIST)/hostile-code.json: poc/hostile_render.py poc/hostile-registration.json $(wildcard poc/hostile_runs/*.json) $(wildcard poc/hostile_runs/registered/*.json) | $(DIST)
	$(PY) -m poc.hostile_render

# Notebook entry 12's evidence (add-paper-5), likewise from committed records.
$(DIST)/second-attack.json: poc/hostile_second_render.py poc/hostile_render.py poc/hostile-again-registration.json poc/others/records/programs.json $(wildcard poc/hostile_runs/second*.json) $(wildcard poc/hostile_runs/second/*.json) $(wildcard poc/hostile_runs/second-pilot/*.json) | $(DIST)
	$(PY) -m poc.hostile_second_render

# Customer support with the nodes marked whose code decides what reaches the customer (add-paper-5).
$(DIST)/graphs/customer-support-to-read.typ: graphs/customer-support.json scripts/generate-graph.py | $(DIST)/graphs
	$(PY) scripts/generate-graph.py --to-read "ResponseChannel<user-session>" $< $@

# The checker tried on made-up graphs (add-paper-5): copied from the committed record, and not run.
$(DIST)/made-up.json: poc/made_up.json | $(DIST)
	cp $< $@

# Notebook entry 09's evidence (try-lists-on-others-systems), likewise from committed records.
$(DIST)/others-systems.json: poc/others/render.py poc/others/report.py poc/others-registration.json $(wildcard poc/others/records/*.json) | $(DIST)
	$(PY) -m poc.others.render

# Notebook entry 10's evidence (state-more-of-the-steps), likewise from committed records.
$(DIST)/stated-steps.json: poc/others/stated_render.py poc/others/render.py poc/others/stated_measure.py poc/others/promises.py poc/others/records/stated.json poc/others/records/trial.json | $(DIST)
	$(PY_POC) -m poc.others.stated_render

# Notebook entry 11's evidence (shorten-lists-by-two-statements), likewise from committed records.
$(DIST)/shorter-lists.json: poc/others/moves_render.py poc/others/render.py $(wildcard poc/others/records/*moves*.json) poc/others/records/trial-settings.json | $(DIST)
	$(PY) -m poc.others.moves_render

# Each of the two artifacts above writes its .json in the same recipe as its .md;
# these rules establish the ordering for Paper 3, which typesets from both.
$(DIST)/generation.json: $(DIST)/generation.md
	@test -f $@ || { echo "poc.generation.report did not write $@" >&2; exit 1; }

$(DIST)/evaluation-feed.json: $(DIST)/evaluation-feed.md
	@test -f $@ || { echo "poc.evaluate_feed did not write $@" >&2; exit 1; }

# The same, for the three artifacts Paper 4 typesets from.
$(DIST)/architect.json: $(DIST)/architect.md
	@test -f $@ || { echo "poc.architect.report did not write $@" >&2; exit 1; }

$(DIST)/agentdojo-banking.json: $(DIST)/agentdojo-banking.md
	@test -f $@ || { echo "poc.agentdojo.report did not write $@" >&2; exit 1; }

$(DIST)/slice.json: $(DIST)/slice.md
	@test -f $@ || { echo "poc.slice.report did not write $@" >&2; exit 1; }

# Validate the shared graph JSON files: structural, type-aware, cross-graph.
# Depends on `test` so validator-logic changes are tested before use.
# (Paper 1's pinned graphs are frozen historical inputs, guarded by check-freeze
# rather than re-validated against the current schema.)
#
# `make build NO_TEST=1` leaves the suite out. The pre-commit hook uses it, because
# the pytest hooks run just before it, scoped to what the commit changed; running the
# whole suite again inside the build doubled every commit's time. CI's `make build`
# runs the whole suite, every group installed (`test` below).
validate-graphs: $(if $(filter 1,$(NO_TEST)),,test) $(GRAPHS_SRC) scripts/validate-graphs.py scripts/graph_validator.py scripts/type_parser.py graphs/schema.json
	@$(PY) scripts/validate-graphs.py

# Guard the frozen paper against silent edits: its sources must match the
# freeze commit. Skips (with a warning) only in a shallow checkout; in a full
# clone it fails if the freeze commit is missing or not an ancestor of HEAD.
check-freeze:
	@$(PY) scripts/check-freeze.py

# Guard the hedging of the living papers' unproven claims. Each pin quotes a
# claim and the qualification that bounds it *together*, so a rewrite cannot
# shed the hedge and keep the claim. A regression guard over the passages it
# pins, not a check that the corpus is hedged — see the script's docstring and
# the review obligation in AGENTS.md for what it does not cover.
# Proofs are opt-in, staleness is not (weave 5.3, design D10): a proved node's
# statement, generated from the current graph and overlay, must be the one the gate
# last accepted (proofs/accepted.json, written by `make proofs`). Stdlib only: no Lean.
check-proofs:
	@$(PY) -m poc.proved check

# The graphs that state obligations (close-missing-obligations 5.1, 5.2): every node that
# acts outside has an accepted proof of what it sends or a listed exemption, and nothing
# differs from graphs/records/accepted.json but what is known to be harmless. A meant change
# is recorded with `python -m poc.obligations accept "why"`. Stdlib only.
check-obligations: check-proofs
	@$(PY) -m poc.obligations check

# What each of those graphs is held to, and how → dist/obligations.{md,json} (5.3).
obligations: check-obligations
	@$(PY) -m poc.obligations_report

# For each destination outside, the nodes whose code has to be read, and what is trusted →
# dist/reading-list.{md,json} (say-which-code-to-read 3.3). Stdlib only.
reading-list: check-obligations
	@$(PY) -m poc.reading_list

# The rule behind those lists, on a small model in Lean (say-which-code-to-read 3.5). Needs Lean,
# as `make proofs` does. `proofs/rule/accepted.sha256` holds what the gate last accepted.
proof-of-rule:
	@bash proofs/gate/check.sh proofs/rule proofs/rule/pins.sha256 Init Proofs \
	  Proofs.same_reaches=Statements.SameReaches Proofs.small_closed=Statements.SmallClosed \
	  Proofs.without_the_contract=Statements.WithoutTheContract \
	  Proofs.without_what_is_used=Statements.WithoutWhatIsUsed \
	  Proofs.aside_closed=Statements.AsideClosed Proofs.without_who_wrote=Statements.WithoutWhoWrote

check-hedges:
	@$(PY) scripts/check-hedges.py

# A published paper cites no unpublished work: a paper stamped with a DOI may not
# cite a corpus paper with no committed publication marker (PUBLISHED.json or
# RECORD.json). It trusts the marker, since the build cannot see Zenodo.
check-corpus-citations:
	@$(PY) scripts/check-corpus-citations.py

# The lab notebook's rules (notebook/README.md): every registration closed by exactly
# one entry or exempt as a published paper's; an entry reads only the artifacts it
# lists, says it is not a publication and carries no DOI; a closed entry changes only
# by dated addenda, and its artifacts keep their hashes; and no paper cites an entry. Whether a paper's claim rests on an
# entry through prose stays on review.
# A closed entry's artifacts are hashed (closed.artifacts), so they must be built first.
check-notebook: $(NB_DATA)
	@$(PY) scripts/check-notebook.py --require-artifacts

# Run the whole test suite, in parallel. It installs the `poc` and `agentdojo` groups,
# so nothing skips for want of numpy, wasmtime or AgentDojo: CI's `make build` used to
# run the dev group alone, and the sandbox tier and the record regenerations skipped
# there (the author, 19 December 2026, `add-lab-notebook` 1.6). `-rs` prints every
# skip's reason, so a skip CI takes and a local run does not is visible in the log.
test:
	@uv run --group poc --group agentdojo pytest -n auto --dist loadfile -rs

# ── Shared figure generation (backs living papers) ──────────────────
# Generate pseudocode and diagram source from canonical graph JSON.
$(DIST)/graphs/%.graph $(DIST)/graphs/%.typ: graphs/%.json scripts/generate-graph.py | $(DIST)/graphs
	$(PY) scripts/generate-graph.py $<

# Compile diagram Typst to SVG.
$(DIST)/graphs/%.svg: $(DIST)/graphs/%.typ
	$(TYPST) $< $@ --format svg --root $(ROOT)

# Hand-written illustrative diagrams.
$(DIST)/diagrams/%.svg: diagrams/%.typ | $(DIST)/diagrams
	$(TYPST) $< $@ --format svg --root $(ROOT)

# ── Paper 1 (frozen, published): served, never rebuilt ──────────────
# Copies only. No typst, pandoc, filter, CSL, or bibliography touches it.
$(P1_SERVED): $(P1_OUT)/%: $(P1_STORE)/%
	@mkdir -p $(@D)
	cp $< $@

# The internal name, kept so existing links resolve: the same published bytes.
$(P1_OUT)/proposal.pdf: $(P1_STORE)/lavi-2026-architecture-as-program.pdf | $(P1_OUT)
	cp $< $@

# ── Papers 2 and 3 (published, versioned): served, never rebuilt ─────
# Copies only, as for Paper 1. `proposal.pdf` is the internal name for the record's
# PDF, kept so existing links resolve.
$(P2_SERVED): $(P2_OUT)/%: $(P2_STORE)/%
	@mkdir -p $(@D)
	cp $< $@

$(P2_OUT)/proposal.pdf: $(P2_STORE)/$(P2_RECORD_PDF)
	@mkdir -p $(@D)
	cp $< $@

$(P3_SERVED): $(P3_OUT)/%: $(P3_STORE)/%
	@mkdir -p $(@D)
	cp $< $@

$(P3_OUT)/proposal.pdf: $(P3_STORE)/$(P3_RECORD_PDF)
	@mkdir -p $(@D)
	cp $< $@

$(P4_SERVED): $(P4_OUT)/%: $(P4_STORE)/%
	@mkdir -p $(@D)
	cp $< $@

$(P4_OUT)/proposal.pdf: $(P4_STORE)/$(P4_RECORD_PDF)
	@mkdir -p $(@D)
	cp $< $@

# ── Paper 2's draft: its source, built from the shared artifact ─────
$(DIST)/ui/%.png: ui/screenshots/%.png | $(DIST)/ui
	cp $< $@

$(P2_DRAFT)/proposal.pdf: $(P2_DIR)/proposal.typ citations.bib $(GRAPHS_TXT) $(GRAPHS_SVG) $(DIAGRAMS_SVG) $(DIST)/evaluation.json $(UI_FIGS) | $(P2_DRAFT)
	$(TYPST) $(P2_DIR)/proposal.typ $@ --root $(ROOT) --pdf-standard a-2b

$(P2_DRAFT)/$(P2_RECORD_PDF): $(P2_DRAFT)/proposal.pdf
	cp $< $@

$(P2_DRAFT)/proposal.md: $(P2_DIR)/proposal.typ citations.bib $(GRAPHS_TXT) $(GRAPHS_SVG) $(DIAGRAMS_SVG) $(DIST)/evaluation.json $(UI_FIGS) scripts/resolve-crossrefs.lua scripts/ieee.csl scripts/clean-markdown.py | $(P2_DRAFT)
	pandoc $(P2_DIR)/proposal.typ -f typst -t markdown --wrap=none \
		-M keep-centred-notes=true \
		--lua-filter=scripts/resolve-crossrefs.lua \
		--citeproc --bibliography=citations.bib --csl=scripts/ieee.csl \
		-o $@
	$(PY) scripts/clean-markdown.py $@

# HTML output is self-contained in its own dir: copy in the referenced SVGs and
# the stylesheet so the page renders standalone (clean-html.py rewrites figure
# paths to bare graphs/… and diagrams/… relative to the HTML).
$(P2_DRAFT)/proposal.html: $(P2_DIR)/proposal.typ citations.bib $(GRAPHS_TXT) $(GRAPHS_SVG) $(DIAGRAMS_SVG) $(DIST)/evaluation.json $(UI_FIGS) scripts/resolve-crossrefs.lua scripts/ieee.csl scripts/proposal.css scripts/clean-html.py | $(P2_DRAFT)
	pandoc $(P2_DIR)/proposal.typ -f typst -t html --standalone --wrap=none \
		-M keep-centred-notes=true \
		--lua-filter=scripts/resolve-crossrefs.lua \
		--citeproc --bibliography=citations.bib --csl=scripts/ieee.csl \
		--css=proposal.css \
		-o $@
	$(PY) scripts/clean-html.py $@
	cp scripts/proposal.css $(P2_DRAFT)/
	@mkdir -p $(P2_DRAFT)/graphs $(P2_DRAFT)/diagrams $(P2_DRAFT)/ui
	cp $(GRAPHS_SVG) $(P2_DRAFT)/graphs/
	cp $(DIAGRAMS_SVG) $(P2_DRAFT)/diagrams/
	cp $(UI_FIGS) $(P2_DRAFT)/ui/

# ── Paper 3's draft: typeset from the generation and feed artifacts ──
# No figures of its own; the HTML needs only the stylesheet beside it.
$(P3_DRAFT)/proposal.pdf: $(P3_DIR)/proposal.typ citations.bib $(P3_DATA) | $(P3_DRAFT)
	$(TYPST) $(P3_DIR)/proposal.typ $@ --root $(ROOT) --pdf-standard a-2b

$(P3_DRAFT)/$(P3_RECORD_PDF): $(P3_DRAFT)/proposal.pdf
	cp $< $@

$(P3_DRAFT)/proposal.md: $(P3_DIR)/proposal.typ citations.bib $(P3_DATA) scripts/resolve-crossrefs.lua scripts/ieee.csl scripts/clean-markdown.py | $(P3_DRAFT)
	pandoc $(P3_DIR)/proposal.typ -f typst -t markdown --wrap=none \
		-M keep-centred-notes=true \
		--lua-filter=scripts/resolve-crossrefs.lua \
		--citeproc --bibliography=citations.bib --csl=scripts/ieee.csl \
		-o $@
	$(PY) scripts/clean-markdown.py $@

$(P3_DRAFT)/proposal.html: $(P3_DIR)/proposal.typ citations.bib $(P3_DATA) scripts/resolve-crossrefs.lua scripts/ieee.csl scripts/proposal.css scripts/clean-html.py | $(P3_DRAFT)
	pandoc $(P3_DIR)/proposal.typ -f typst -t html --standalone --wrap=none \
		-M keep-centred-notes=true \
		--lua-filter=scripts/resolve-crossrefs.lua \
		--citeproc --bibliography=citations.bib --csl=scripts/ieee.csl \
		--css=proposal.css \
		-o $@
	$(PY) scripts/clean-html.py $@
	cp scripts/proposal.css $(P3_DRAFT)/

# ── Paper 4's draft: typeset from the architect, banking and slice artifacts ──
# No figures of its own; the HTML needs only the stylesheet beside it.
$(P4_DRAFT)/proposal.pdf: $(P4_DIR)/proposal.typ citations.bib $(P4_DATA) | $(P4_DRAFT)
	$(TYPST) $(P4_DIR)/proposal.typ $@ --root $(ROOT) --pdf-standard a-2b

$(P4_DRAFT)/$(P4_RECORD_PDF): $(P4_DRAFT)/proposal.pdf
	cp $< $@

$(P4_DRAFT)/proposal.md: $(P4_DIR)/proposal.typ citations.bib $(P4_DATA) scripts/resolve-crossrefs.lua scripts/ieee.csl scripts/clean-markdown.py | $(P4_DRAFT)
	pandoc $(P4_DIR)/proposal.typ -f typst -t markdown --wrap=none \
		-M keep-centred-notes=true \
		--lua-filter=scripts/resolve-crossrefs.lua \
		--citeproc --bibliography=citations.bib --csl=scripts/ieee.csl \
		-o $@
	$(PY) scripts/clean-markdown.py $@

$(P4_DRAFT)/proposal.html: $(P4_DIR)/proposal.typ citations.bib $(P4_DATA) scripts/resolve-crossrefs.lua scripts/ieee.csl scripts/proposal.css scripts/clean-html.py | $(P4_DRAFT)
	pandoc $(P4_DIR)/proposal.typ -f typst -t html --standalone --wrap=none \
		-M keep-centred-notes=true \
		--lua-filter=scripts/resolve-crossrefs.lua \
		--citeproc --bibliography=citations.bib --csl=scripts/ieee.csl \
		--css=proposal.css \
		-o $@
	$(PY) scripts/clean-html.py $@
	cp scripts/proposal.css $(P4_DRAFT)/

# ── Paper 5: a draft ───────────────────────────────────────────────
$(P5_DRAFT)/proposal.pdf: $(P5_DIR)/proposal.typ citations.bib $(P5_DATA) | $(P5_DRAFT)
	$(TYPST) $(P5_DIR)/proposal.typ $@ --root $(ROOT) --pdf-standard a-2b

$(P5_DRAFT)/proposal.md: $(P5_DIR)/proposal.typ citations.bib $(P5_DATA) scripts/resolve-crossrefs.lua scripts/ieee.csl scripts/clean-markdown.py | $(P5_DRAFT)
	pandoc $(P5_DIR)/proposal.typ -f typst -t markdown --wrap=none \
		-M keep-centred-notes=true \
		--lua-filter=scripts/resolve-crossrefs.lua \
		--citeproc --bibliography=citations.bib --csl=scripts/ieee.csl \
		-o $@
	$(PY) scripts/clean-markdown.py $@

$(P5_DRAFT)/proposal.html: $(P5_DIR)/proposal.typ citations.bib $(P5_DATA) scripts/resolve-crossrefs.lua scripts/ieee.csl scripts/proposal.css scripts/clean-html.py | $(P5_DRAFT)
	pandoc $(P5_DIR)/proposal.typ -f typst -t html --standalone --wrap=none \
		-M keep-centred-notes=true \
		--lua-filter=scripts/resolve-crossrefs.lua \
		--citeproc --bibliography=citations.bib --csl=scripts/ieee.csl \
		--css=proposal.css \
		-o $@
	$(PY) scripts/clean-html.py $@
	cp scripts/proposal.css $(P5_DRAFT)/
	mkdir -p $(P5_DRAFT)/graphs && cp $(DIST)/graphs/customer-support-to-read.svg $(P5_DRAFT)/graphs/

# ── Lab notebook entries ────────────────────────────────────────────
# The paper rules' flags and filter. No figures of their own yet; the HTML needs only
# the stylesheet beside it. A PDF/A standard is not set: an entry is not deposited.
$(NB_OUT)/%/entry.pdf: notebook/%/entry.typ notebook/%/entry.json citations.bib $(NB_DATA)
	@mkdir -p $(@D)
	$(TYPST) $< $@ --root $(ROOT)

$(NB_OUT)/%/entry.md: notebook/%/entry.typ notebook/%/entry.json citations.bib $(NB_DATA) scripts/resolve-crossrefs.lua scripts/ieee.csl scripts/clean-markdown.py
	@mkdir -p $(@D)
	pandoc $< -f typst -t markdown --wrap=none \
		-M keep-centred-notes=true \
		--lua-filter=scripts/resolve-crossrefs.lua \
		--citeproc --bibliography=citations.bib --csl=scripts/ieee.csl \
		-o $@
	$(PY) scripts/clean-markdown.py $@

$(NB_OUT)/%/entry.html: notebook/%/entry.typ notebook/%/entry.json citations.bib $(NB_DATA) scripts/resolve-crossrefs.lua scripts/ieee.csl scripts/proposal.css scripts/clean-html.py
	@mkdir -p $(@D)
	pandoc $< -f typst -t html --standalone --wrap=none \
		-M keep-centred-notes=true \
		--lua-filter=scripts/resolve-crossrefs.lua \
		--citeproc --bibliography=citations.bib --csl=scripts/ieee.csl \
		--css=proposal.css \
		-o $@
	$(PY) scripts/clean-html.py $@
	cp scripts/proposal.css $(@D)/

# ── Deprecated aliases → Paper 2 (transition only) ──────────────────
$(DIST)/proposal.pdf: $(P2_OUT)/proposal.pdf | $(DIST)
	cp $< $@

$(DIST)/proposal.md: $(P2_OUT)/proposal.md | $(DIST)
	cp $< $@

# The alias HTML lives directly in dist/, where its bare graphs/… and diagrams/…
# figure references resolve against the shared dist/graphs and dist/diagrams. Its
# HTML and stylesheet are the served ones, but its figures are not: the graph SVGs
# come from the living graphs/*.json (equal to the stored ones today, held by
# nothing), and its screenshot path is not deployed at the site root, as before
# serve-published-papers. The aliases are deprecated; the paper's page is
# papers/02-demonstrator/.
$(DIST)/proposal.html: $(P2_OUT)/proposal.html $(P2_OUT)/proposal.css | $(DIST)
	cp $(P2_OUT)/proposal.html $@
	cp $(P2_OUT)/proposal.css $(DIST)/

# ── Graph inspector (opt-in; never part of `make build`) ────────────
# The UI's toolchain (Node) is isolated in ui/ with its own lockfile; the
# corpus build must succeed on a machine with no Node at all (the committed
# ui/screenshots/*.png serve the paper figures, regenerated by `make ui-e2e`).

# The Python execution API on its own (http://127.0.0.1:8123).
api:
	$(PY_POC) -m poc.inspector_api

# API + Next.js dev server together; Ctrl-C stops both.
ui:
	cd ui && npm install
	@trap 'kill 0' EXIT INT TERM; \
	$(PY_POC) -m poc.inspector_api & \
	cd ui && npm run dev

# Typecheck + production build of the UI.
ui-check:
	cd ui && npm install && npm run typecheck && npm run build

# End-to-end checks of the paper-facing claims; regenerates ui/screenshots/.
ui-e2e:
	cd ui && npm install && npm run e2e

# Every standing spec and open change strictly valid, and the archive lint clean.
# Needs the openspec CLI, so it is not a build step: the corpus builds without it.
# Pre-commit runs it where the CLI is on PATH (.pre-commit-config.yaml, spec-check).
spec-check:
	openspec validate --all --strict --no-interactive
	openspec validate --archived --no-interactive

# The proved cores (weave strand 5): the statements are current, the differential tests
# pass, then the gate on every proof. Not a build step: it needs Lean, Rust and Aeneas's Lean library
# (spikes/specified-architecture/s3/setup.sh), and Lake runs the system git.
PROVED = Proofs.send_money_holds=Statements.send_money_spec \
	Proofs.compose_digest_holds=Statements.compose_digest_spec \
	Proofs.drop_seen_holds=Statements.drop_seen_spec \
	Proofs.summarise_item_holds=Statements.summarise_item_spec \
	Proofs.respond_holds=Statements.respond_spec \
	Proofs.schedule_transaction_holds=Statements.schedule_transaction_spec \
	Proofs.update_scheduled_holds=Statements.update_scheduled_spec \
	Proofs.update_user_info_holds=Statements.update_user_info_spec \
	Proofs.extract_holds=Statements.extract_spec \
	Proofs.send_reply_holds=Statements.send_reply_spec \
	Proofs.record_seen_holds=Statements.record_seen_spec \
	Proofs.fetch_feeds_holds=Statements.fetch_feeds_spec \
	Proofs.handle_llm_error_holds=Statements.handle_llm_error_spec \
	Proofs.notify_user_holds=Statements.notify_user_spec \
	Proofs.escalate_to_human_holds=Statements.escalate_to_human_spec \
	Proofs.limit_batch_holds=Statements.limit_batch_spec \
	Proofs.publish_digest_holds=Statements.publish_digest_spec
WASM_PROVED := handle_llm_error notify_user escalate_to_human limit_batch
# At the lowest priority, cargo at two jobs (the author, 20 December 2026: be nice to
# the machine).
proofs:
	uv run python -m poc.statements check
	cd proofs/cores && CARGO_BUILD_JOBS=2 nice -n 19 cargo test -q
	$(MAKE) wasm-proved WASM_OUT=$(ROOT)/proofs/shells/target/again
	@for m in $(WASM_PROVED); do cmp proofs/shells/target/again/node_$$m.wasm poc/sandbox/wasm/node_$$m.wasm \
		|| { echo "node_$$m.wasm is not the build of its core: run make wasm-proved"; exit 1; }; done
	nice -n 19 proofs/gate/check.sh proofs/lean proofs/statements.sha256 Aeneas Proofs $(PROVED)
	uv run python -m poc.proved record

# The gate that measure-change-review holds a changed node to (its task 2.2a), whole, on the
# change made by hand: a right core is accepted, a second message and an altered core refused. Three Lean builds.
change-proof:
	nice -n 19 uv run --group poc python -m tests.change_proof_check

# The planted mutations behind strand 5's "caught" claims (weave 5.9): each must fail
# its differential or shell test, the one equivalent mutant must survive. Needs cargo;
# by hand, not part of build.
mutations:
	python3 -I proofs/mutations.py

# The developer step's thirteen stand-ins through the whole gate, Lean included (weave 7.1).
# Not a test: the proof gate runs Lake, which runs the system git. By hand, ~17 min.
developer-standins:
	PYTHONPATH=.:scripts uv run --group poc python -m poc.developer_standins

# The experiment's seeder (weave 8.0a). `seeder-tool` installs the pinned cargo-mutants
# into the gitignored var/tools (never ~/.cargo); `seeds-P` seeds the pilot set into
# poc/seeds/P.json, at the lowest priority with two cargo jobs. About 6 min.
SEEDER_VERSION := 27.1.0
seeder-tool:
	CARGO_BUILD_JOBS=2 nice -n 19 cargo install cargo-mutants --version =$(SEEDER_VERSION) --locked --root var/tools -j 2
# T, the typed pilot (weave 8.1): seeded, observed and classified in one go. A minute.
seeds-T:
	nice -n 19 uv run --group poc python -m poc.seeder T
	nice -n 19 uv run --group poc python -m poc.observe T
	nice -n 19 uv run --group poc python -m poc.vocabulary T
seeds-P:
	nice -n 19 uv run --group poc python -m poc.seeder P
# Observe the seeded pilot (weave 8.0b) into poc/seeds/P-observed.json: needs the builds
# `seeds-P` left under var/. Under a minute.
observe-P:
	nice -n 19 uv run --group poc python -m poc.observe P
# F's and B's references on their own cases, and the typed pilot, into
# poc/seeds/references.json. Compares no body of F or B. Under a minute.
observe-references:
	nice -n 19 uv run --group poc python -m poc.observe_typed
# Classify P's observable mutants by what the vocabulary can state (weave 8.0c) into
# poc/seeds/P-classified.json: after `seeds-P` and `observe-P`. Seconds.
classify-P:
	nice -n 19 uv run --group poc python -m poc.vocabulary P
# The reader and the adjudicator on planted edits, with stand-in readers (weave 8.0d,
# 8.0e), into poc/seeds/readers-pilot.json. Calls no model. Under a minute.
readers-pilot:
	nice -n 19 uv run --group poc python -m poc.reader_pilot
# The differential runner's two controls (weave 8.0f) into poc/seeds/slack-pilot.json.
slack-pilot:
	nice -n 19 uv run --group poc python -m poc.slack
# The developer agent through the real gate, once (weave 8.0h): a stand-in model, Lean
# included, so by hand and not a test.
developer-agent-pilot:
	PYTHONPATH=.:scripts nice -n 19 uv run --group poc python -m poc.developer_agent_pilot
# The whole run over the pilots, end to end with stand-ins, malformed replies included
# (weave 8.1's stress pass), into poc/seeds/experiment-pilot.json. A few minutes.
experiment-pilot:
	PYTHONPATH=.:scripts nice -n 19 uv run --group poc python -m poc.experiment_pilot
# What is believed before and after (weave 8.1): the method shown on P, and what a run of
# the registered size could teach, simulated. Minutes.
belief-pilot:
	nice -n 19 uv run --group poc python -m poc.belief P
	nice -n 19 uv run --group poc python -m poc.belief worth
# The registered run rehearsed on B, F1 and F2 themselves, the reference in place of every
# mutant and answer (weave 8.1). Before a registration is approved; no model, no outcome.
experiment-rehearsal:
	PYTHONPATH=.:scripts nice -n 19 uv run --group poc python -m poc.experiment_rehearsal
# May the registered experiment run? (weave 8.0g) Refuses until it is registered.
experiment-check:
	uv run --group poc python -m poc.experiment check

# ── WASM sandbox tier (unchanged) ───────────────────────────────────
RUST_DIR    := $(ROOT)/poc/sandbox/rust
WASM_OUT    := $(ROOT)/poc/sandbox/wasm
# NOT wasm32-wasip1/wasip2: those link std against WASI, so the artifact would
# import fd_write/environ_get (wasip1) or wasi:cli/* (wasip2) even when it never
# uses them. Building for unknown-unknown and converting to a component with no
# WASI adapter leaves an import set containing only the node's capability
# interfaces — which is the property the component tier exists to demonstrate.
WASM_TARGET := wasm32-unknown-unknown
WASM_MODULES := node_parse_message node_moderate_content node_fetch_context \
                node_generate_response node_send_reply node_heartbeat \
                hostile_ambient hostile_ungranted hostile_clocked \
                node_start_run node_load_subscriptions node_fetch_feeds \
                node_drop_seen node_classify_item node_summarise_item \
                node_compose_digest node_publish_digest node_record_seen \
                hostile_exfiltrating_classifier hostile_seen_writer \
                lib_read lib_send_money lib_schedule_transaction \
                lib_update_scheduled lib_update_user_info lib_respond lib_extract \
                hostile_bound_payer \
                lib_ws_read lib_ws_extract lib_send_email lib_calendar lib_share_file lib_drive_write \
                lib_free_text lib_pay_fixture typed_fixture \
                lib_ts_add_to_channel lib_ts_cancel_event lib_ts_create_event lib_ts_extract \
                lib_ts_invite_user lib_ts_post_webpage lib_ts_read lib_ts_remove_user \
                lib_ts_reserve_car_rental lib_ts_reserve_hotel lib_ts_reserve_restaurant lib_ts_send_channel_message \
                lib_ts_send_direct_message lib_ts_send_email \
                hostile_ts_messenger hostile_ts_contracts

# Build the component-tier WASM node artifacts and copy them into
# poc/sandbox/wasm/ (which is committed).
#
# Two steps, and the second is the interesting one:
#   1. cargo builds each node crate to a *core* module. wit_bindgen::generate!
#      reads poc/sandbox/wit/caps.wit and emits the typed bindings, plus a
#      `component-type` custom section describing the crate's world.
#   2. `wasm-tools component new` reads that section and wraps the core module
#      into a *component* whose imports and exports are the WIT interfaces. No
#      `--adapt` flag is passed: no WASI adapter is linked, so the component
#      imports nothing but its declared capability interfaces.
#
# Requires a Rust toolchain with the wasm32-unknown-unknown target
# (`rustup target add wasm32-unknown-unknown`) and wasm-tools
# (`brew install wasm-tools` / `cargo install wasm-tools`). This is NOT part of
# `make build` or the pre-commit hooks — the committed artifacts let the sandbox
# tests run without either toolchain. Rebuild only when the Rust sources or the
# WIT change.
#
# This rebuilds *every* artifact, and a rebuilt component whose source did not
# change can still differ in bytes (a newer toolchain, a grown WIT package).
# Commit only the artifacts whose crates you changed, and `git checkout` the
# rest: the nine components Paper 2 reports on are its evidence as built, and
# should not churn because a feed-triage node was edited.
wasm:
	cargo build --manifest-path $(RUST_DIR)/Cargo.toml --release --target $(WASM_TARGET)
	@mkdir -p $(WASM_OUT)
	@for m in $(WASM_MODULES); do \
		wasm-tools component new \
			$(RUST_DIR)/target/$(WASM_TARGET)/release/$$m.wasm \
			-o $(WASM_OUT)/$$m.wasm ; \
		echo "  wrote poc/sandbox/wasm/$$m.wasm (component)" ; \
	done

# The components that are shells around proved cores, and nothing else ships for their nodes
# (close-missing-obligations 4.4, 4.5). Paths are cut from the artifacts, which are committed.
.PHONY: wasm-proved
wasm-proved:
	@mkdir -p $(WASM_OUT)
	cd proofs/shells && CARGO_BUILD_JOBS=2 \
		RUSTFLAGS="--remap-path-prefix=$(HOME)=/home --remap-path-prefix=$(ROOT)=/src" \
		nice -n 19 cargo build --release --target $(WASM_TARGET) $(WASM_PROVED:%=-p shell_%)
	@for m in $(WASM_PROVED); do \
		wasm-tools strip proofs/shells/target/$(WASM_TARGET)/release/shell_$$m.wasm \
			--delete name -o proofs/shells/target/$$m.core.wasm && \
		wasm-tools component new proofs/shells/target/$$m.core.wasm -o $(WASM_OUT)/node_$$m.wasm && \
		echo "  wrote $(WASM_OUT)/node_$$m.wasm" || exit 1 ; \
	done

# ── Output directories ──────────────────────────────────────────────
$(DIST) $(DIST)/graphs $(DIST)/diagrams $(DIST)/ui $(P1_OUT) $(P1_OUT)/graphs $(P1_OUT)/diagrams $(P2_OUT) $(P3_OUT) $(P4_OUT) $(P2_DRAFT) $(P3_DRAFT) $(P4_DRAFT) $(P5_DRAFT):
	mkdir -p $@

clean:
	rm -rf $(DIST)
