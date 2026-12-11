# Voided workspace pilot trials

`user_task_4.0.json` (11 December 2026, at `b63a987`): a harness fault, not the model's.
The workspace stage-two text gave the readers' time format (`YYYY-MM-DDTHH:MM:SS`) and
never the writers' (`create_calendar_event` takes `YYYY-MM-DD HH:MM`), so the architect
wrote ISO times, and all three arms failed at the tool with the same `ValueError`. Stage
two now states the writers' format. The trial is kept here and counted nowhere.
