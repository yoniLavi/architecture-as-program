# The workspace pilot's first run, before the list check

26 trials, 11 December 2026, at `761edb5`; the result is in `openspec/changes/add-paper-5/tasks.md`
(2.3w (e), "Run"). Kept whole and never pooled with the rerun beside it.

The run found that the library's graph check did not type a `=` path, so a single value
put where a list goes (task 20 rep 0's `participants`, task 33 rep 0's `attachments`)
failed at run time, after the architect's repair loop. The author chose on 11 December
2026 to fix it and rerun: the check now refuses that mismatch, and `Compose` resolves
`=` items inside a list, so `["=in1.email"]` is a list of one (without it the only
repair would have routed the address through `Extract`, making it content-class).
These records are the run as it was measured before that change.
