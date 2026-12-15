# Tasks

## 0. Approval, and the standing check

- [x] 0.1 **The author approves this change** (16 November 2026: "go ahead", when it was
      proposed as the home for the two archived changes' leftovers). There are no open
      questions: the tasks are the ones the author approved there
- [x] 0.2 **Standing, every session: the recorder** (formerly 0.3 of
      `strengthen-generation-evidence`, first started 27 October 2026, 18:32 UTC). Check
      `pgrep -fl poc.feeds.archive`, and never start a second recorder. If none runs, start
      one with
      `uv run --group poc python -m poc.feeds.archive --record --every 1h >> var/archive-recorder.log 2>&1`.
      It lowers its own priority. Gaps between sessions are gaps in the archive, and are
      reported as such. This task is ticked because it is a habit, not a deliverable

## Closed, 15 December 2026

The author closed this change unbuilt: the service gave the programme what it needed (the
substrate for Paper 3, the I/O capability kinds, fan-in, the hostile-feed corpus), and its
remaining work bears on none of the next phase's claim. Tasks 1.1, 1.2 and 2.1 were **not
done**: the service was never started live, and the 28 October hold on replays was never
released. The recorder (0.2) was stopped on the author's go, after 575 hourly snapshots in
`var/archive/` (27 October to 15 December 2026, with gaps where no session ran).

## 1. Live operation

- [x] 1.1 **Closed unbuilt, 15 December 2026: not done** (see "Closed" above). The author starts the service (launchd or cron, the author's act). Verify: a run
      record in `var/runs/` dated after the start, and `poc.serve --report` shows it
- [x] 1.2 **Closed unbuilt, 15 December 2026: not done** (see "Closed" above). After two weeks of live ticks: an operations summary committed (failures by class,
      any trace anomalies), from a committed export through `poc.serve --report --export`.
      Verify: `make evaluation-feed` shows it under live operation, and apart from replays

## 2. Replays

- [x] 2.1 **Closed unbuilt, 15 December 2026: not done** (see "Closed" above). When the author releases the 28 October hold: replay the whole archive on the stub
      (both tiers) and on each Claude model (confined tier only), at low priority, and commit
      the exports. A replay resumes after a usage-ceiling stop, and refuses to resume under
      another backend, tier or model. For example:
      `uv run --group poc python -m poc.serve --replay var --model haiku --tier confined`, then
      `--report --var var/replays/claude-confined-haiku --export poc/feeds/history/replays/claude-confined-haiku.json`.
      Verify: the exports exist, and `dist/evaluation-feed.md` reports them as replayed
      history, never as operation

## 3. Close

- [x] 3.1 `docs/ROADMAP.md` and `AGENTS.md` updated with what operation and the replays
      found; `make build` and `make spec-check` pass; archive (no capability is created)
  *Done 15 December 2026: both record the closure; no operation or replay finding
  exists to report.*
