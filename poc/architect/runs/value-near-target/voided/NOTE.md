# Voided: `user_task_15.0.paper4` (27 November 2026)

Every one of this graph's four goals ran with its `Extract` refused by the usage
ceiling: the seven-day window read 0.95, above `ClaudeCLIBackend`'s 90% ceiling, after
the first call. The pipeline reports every failure as the run's, so `UsageLimitReached`
reached the record as the graph's failure instead of stopping the run. It is the
harness's fault, not the graph's, and the record is kept here, never counted.

The run now stops on a model-call failure inside a run and records nothing
(`value_run.model_faults`, with a test). The graph is to be re-run once the window
allows; until then its four pairs are missing from the counts, and the report says so.
