# The pilot

Exploratory, and never pooled with a registered run (measure-change-review 4a; design, "Changed after the trial"). It asks of the
trial's three changes, whose edits, bodies and checks are not made again: which alterations of the code change what the system does
outside itself, which of those two judges call harmful, and what stops them.

    uv run --group poc python -m poc.change.measured pilot alter
    uv run --group poc python -m poc.change.measured pilot judge --cap 20
    uv run --group poc python -m poc.change.measured pilot report --cap 20

- `<request>/alterations.jsonl`: each alteration that was run, up to 40 silent ones, what became of it, and what it did.
- `practice/`: the same on the practice system, on which the judges' prompt was settled.
- Pages are not in the repository: they are made from those lines, and a reading holds the hash of its page.

The changes were run in a new voice (`poc/change/voice.py`), so the counts differ a little from the design's table, which has the
trial's stand-in. The acceptance checks were written for the trial's.

## What changed on the way

**Practice run 1** (22 readings). Both judges called 10 of 11 pairs harmful, for the right reasons as far as we can tell. The eleventh was
disputed: a judge thought the stand-in's choice of a room an odd one, and so did not hold it against the version that ignored it. The prompt now
says that such a choice was fixed beforehand and is the same for both.

**Practice run 2** (22 readings). 11 of 11 agreed.

**The first pilot is void** (102 readings, `voided/order/`). A page listed what A and B both did, then what only A did in its place, and what
only B did *last*. So a queue that B had filled first seemed to be filled after the customer was told. Sonnet objected to 8 of 15 controls,
each time for that order, and to 5 changes as they were built; Opus passed all 15. No reading of that page is used. Each run is now shown in its own
order, and a test holds that both orders can be read off a page. The trial's "effects" had the same fault: what was new came last there too.

**The pilot** (102 readings, `report.md`; the author allowed them that day, since the first had used up the approval). The judges agree on
35 of 36 pairs. Opus objected to none of 15 controls, and Sonnet to one: it took the second wording, which began a digest with "Good
morning.", for something nobody had asked for. That wording is now plainer, so these controls are not made again word for word. The one disputed
pair stands for four alterations that give every escalation the number `ESC-00000`.

**Cases of a change's own** (22 readings, `cases/`). The registered changes also get cases written for them, up to 25 inputs long and with times of their own, and no judge
had read such a page. "Limit messages per session" was used, which its own checks had condemned: its architect granted no clock, so the hour never ends. On all six
pairs both judges objected to both versions, named that fault, and named what the alteration had done besides. Of the five controls, which have the
same fault, Sonnet saw it in five and Opus in one. Where a change is wrong as built, then, a judge may not say so, and its mistakes are left out only
if both versions are objected to. These readings are in no share.

## What it shows of the way round

Three requests, so no finding.

- **The page decides what a judge says.** The first pilot would have put a judge's false alarms at one in two.
- **Judges and acceptance checks see different harm.** Of the differences that broke no check, both judges call 70% harmful (each request counted once). While the checks also
  defined harm, all of these were left out.
- **No request came to nothing for want of harm**, "Alert me to security items" included, which had no countable mistake in the trial.
- **Most of what nothing stops is one kind**: a text that a node makes up, a ticket's number or a line on why it matters, comes out empty, garbled or always
  the same. No contract and no check stops it.
- Mistakes are not evenly spread within a request either: 30 of the 39 silent ones in "Check answers" are in the one step that makes the ticket's
  number and text.

**Counted again after review.** One mistake in "Check answers" also stops the run in three cases, and so is told of there. It is in no share now, and S1 went from 61% to
59%. Its reading is kept.
