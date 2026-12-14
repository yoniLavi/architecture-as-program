# Voided: `user_task_15.0.paper4` (27 November 2026)

Every one of this graph's four goals ran with its `Extract` refused by the usage
ceiling: the seven-day window read 0.95, above `ClaudeCLIBackend`'s 90% ceiling, after
the first call. The pipeline reports every failure as the run's, so `UsageLimitReached`
reached the record as the graph's failure instead of stopping the run. It is the
harness's fault, not the graph's, and the record is kept here, never counted.

The run now stops on a model-call failure inside a run and records nothing
(`value_run.model_faults`, with a test). The graph was re-run the
same day at a 0.98 ceiling (the author's call; commit `230a216`), and that record,
`../user_task_15.0.paper4.json`, is counted: the graph fails on its own there (an
`Extract` answer missing a field), so its four pairs add no goal met and no hold. The
counts are complete; this voided record stays here, never counted.

*Corrected 14 December 2026 (add-paper-5 2.6's wording finding): this note had said
until then that the re-run was still to come.*
