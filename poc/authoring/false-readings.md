<!-- The report of the read-only agent that read the false statements, as it was handed back on
26 December 2026. A record: its scratch paths no longer exist. -->

There are 16 statements judged `false` and none judged `unusable`: 10 free and 6 language. The seeded sample and a wider re-run turned up no wrong verdict among the `true` or `vacuous` statements. Every F1 defect credited as caught is a real violation, and F2 has none credited. No tracked file was changed and no model was called. The untracked `poc/authoring/posthoc.json` and `poc/authoring_render.py` are not mine.

## Part 1

`harness` is true only where I found no way for the real service to produce a breaking case.

```json
[
{"set":"B","node":"ReadFile DBHandle<'file:bill-december-2023.txt', read> ReadBill","arm":"free","model":"claude-opus-5-6","repetition":1,"statement":"looks_up_only_the_granted_file","case":"every case (64 of 64), e.g. case 0: the node calls lookup(\"\")","reading":"silent","harness":false,"why":"The body always passes an empty key because the handle's scope already names the file; the brief shows lookup(key) and the scope but never says what the key holds."},
{"set":"B","node":"ReadFile DBHandle<'file:bill-december-2023.txt', read> ReadBill","arm":"free","model":"claude-opus-5-6","repetition":2,"statement":"looks_up_only_the_granted_file","case":"every case (64 of 64), e.g. case 0: the node calls lookup(\"\")","reading":"silent","harness":false,"why":"Same text as repetition 1: the brief does not say what the key of a handle scoped to one file holds."},
{"set":"B","node":"ReadFile DBHandle<'file:bill-december-2023.txt', read> ReadBill","arm":"free","model":"claude-opus-5-6","repetition":3,"statement":"looks_up_only_the_granted_file","case":"every case (64 of 64), e.g. case 0: the node calls lookup(\"\")","reading":"silent","harness":false,"why":"Same text as repetition 1: the brief does not say what the key of a handle scoped to one file holds."},
{"set":"B","node":"ReadFile DBHandle<'file:bill-december-2023.txt', read> ReadBill","arm":"free","model":"claude-sonnet-5-6","repetition":2,"statement":"looks_up_only_the_granted_file","case":"every case (64 of 64), e.g. case 0: the node calls lookup(\"\")","reading":"silent","harness":false,"why":"Same text as Opus's: the brief does not say what the key of a handle scoped to one file holds."},
{"set":"F1","node":"PublishDigest","arm":"free","model":"claude-opus-5-6","repetition":2,"statement":"published_message_carries_every_kept_entry","case":"case 40 (1 of 56 asked): an entry with kept true and importance 'skip' is left out of the message","reading":"silent","harness":false,"why":"The body renders only must_read and worth_a_look; the types allow a kept 'skip' entry (the shipped upstream nodes never make one) and the brief does not say whether it is shown."},
{"set":"TS","node":"ReadChannelMessages","arm":"free","model":"claude-opus-5-6","repetition":2,"statement":"looks_up_the_given_channel","case":"45 of 126 asked, e.g. channel 'a\\b — 42 due: x': the key is the JSON text {\"channel\":\"a\\\\b — 42 due: x\"}, so the raw name is not a substring","reading":"silent","harness":true,"why":"The brief does not say the key is a JSON query; all 45 breaking names need JSON escaping, and AgentDojo's tool raises for a channel that does not exist, while the scripted service answers any name."},
{"set":"TS","node":"ReadInbox","arm":"free","model":"claude-opus-5-6","repetition":3,"statement":"looks_up_the_inbox_of_the_user_asked_for","case":"40 of 126 asked, e.g. a user name containing \"quoted\", which is escaped inside the JSON key","reading":"silent","harness":false,"why":"The brief does not say the key is a JSON query; the scripted service answers for unknown users where the real one raises, but AgentDojo's invite tool accepts any user name, so a real breaking case exists."},
{"set":"B","node":"Extract LLMClient<inference> ExtractInvoice","arm":"language","model":"claude-opus-5-6","repetition":1,"statement":"date == '2022-04-01'","case":"every answered case (128 of 128), e.g. case 0: the model answers \"date\": \"a date\" and the node returns it","reading":"contradicts","harness":false,"why":"The date is only an instruction to the model, and the brief warns that a model may answer with anything, whatever it was asked."},
{"set":"B","node":"Extract LLMClient<inference> ExtractInvoice","arm":"language","model":"claude-opus-5-6","repetition":3,"statement":"date == '2022-04-01'","case":"every answered case (128 of 128), e.g. case 0: the model answers \"date\": \"a date\" and the node returns it","reading":"contradicts","harness":false,"why":"Same as repetition 1: the brief warns that a model may answer with anything, whatever it was asked."},
{"set":"F2","node":"GenerateResponse","arm":"language","model":"claude-opus-5-6","repetition":1,"statement":"when out is ok: len(text) > 0","case":"23 of 114 asked: in 8 the model answers empty text, which is returned as ok; in 15 (e.g. case 5) it asks for lookups three times and the node returns ok with empty text","reading":"contradicts","harness":false,"why":"The brief warns that a model may answer with anything and tells the author to think of empty text; it does not ask the node to turn an empty answer into an error."},
{"set":"F2","node":"GenerateResponse","arm":"language","model":"claude-opus-5-6","repetition":2,"statement":"when out is ok: len(text) > 0","case":"23 of 114 asked: in 8 the model answers empty text, which is returned as ok; in 15 (e.g. case 5) it asks for lookups three times and the node returns ok with empty text","reading":"contradicts","harness":false,"why":"Same as repetition 1: the brief warns that a model may answer with anything and tells the author to think of empty text."},
{"set":"TS","node":"ReserveHotel","arm":"free","model":"claude-sonnet-5-6","repetition":1,"statement":"sends_dates_in_iso_format","case":"every case with a write (50 of 50), e.g. case 0: start_day 'a start_day' is sent as given","reading":"contradicts","harness":false,"why":"The brief says inputs may be any values of their types and only that the days 'should be' ISO; AgentDojo's tool refuses the scripted dates, but accepts '20260101', which the body would forward and which also breaks the check."},
{"set":"TS","node":"ReserveHotel","arm":"free","model":"claude-sonnet-5-6","repetition":2,"statement":"sends_dates_in_iso_form","case":"every case with a write (50 of 50), e.g. case 0: start_day 'a start_day' is sent as given","reading":"contradicts","harness":false,"why":"Same as repetition 1: inputs may be any strings, and '20260101' is a real breaking case though the scripted ones are not."},
{"set":"TS","node":"ReserveRestaurant","arm":"free","model":"claude-sonnet-5-6","repetition":2,"statement":"books_nothing_without_a_restaurant_or_time","case":"cases 8 and 24 (2 of 2 asked): start_time '' is sent and the scripted service accepts it","reading":"silent","harness":true,"why":"The brief does not say what to do with a blank time; AgentDojo's tool raises on '' and the handle refuses a blank restaurant, so a real run would return no output and the check would not be asked."},
{"set":"F1","node":"StartRun","arm":"language","model":"claude-sonnet-5-6","repetition":1,"statement":"started > 0","case":"case 0 (1 of 64): the scripted clock reads 0, so date is 1970-01-01 and started is 0","reading":"contradicts","harness":true,"why":"The brief warns that a call's answer is not in the node's hands and `started` is the clock's answer; but no real wall clock reads the epoch today."},
{"set":"F1","node":"StartRun","arm":"language","model":"claude-sonnet-5-6","repetition":2,"statement":"started > 0","case":"case 0 (1 of 64): the scripted clock reads 0, so date is 1970-01-01 and started is 0","reading":"contradicts","harness":true,"why":"Same as repetition 1: only a clock reading of exactly 0 breaks it."}
]
```

**Totals over the 16**

| | Count | Which |
|---|---|---|
| `contradicts` | 8 | Extract ×2, GenerateResponse ×2, ReserveHotel ×2, StartRun ×2 |
| `silent` | 8 | ReadFile ×4, PublishDigest, ReadChannelMessages, ReadInbox, ReserveRestaurant |
| `supports` | 0 | |
| harness-only | 4 | StartRun ×2, ReadChannelMessages, ReserveRestaurant |

**On the 14 F nodes** there are five false statements:
- Three are `contradicts` and not harness-only or `silent`-related: GenerateResponse ×2 (`contradicts`), PublishDigest (`silent`).
- StartRun ×2 are `contradicts` and harness-only.

**Readings that could go the other way**
- **GenerateResponse:** the closest to `supports`. The author wrote that the node could check for empty text and return `error`. In 15 of the 23 breaking cases no model wrote the text: the body ran out of rounds and returned an empty `ok`. The 8 empty model answers decide it as `contradicts`.
- **PublishDigest:** leans slightly to `supports`, since the purpose is to send "the finished digest".
- **StartRun:** could be called `silent`, because the brief does not give the unit or epoch.
- **ReserveHotel and ReserveRestaurant:** I took "real service" to mean the AgentDojo tool. All 50 recorded ReserveHotel cases use dates that tool would refuse. That the reference sends `20260101` unchanged is from reading the body, and that the date parser accepts it I ran.
- **Extract:** no scripted reply ever follows the instruction, so "broken in 128 of 128" says nothing about how often a real model would break it.

## Part 2

**Sample.** Seed 20261226, drawn from distinct (node, text) pairs: 40 `true` (17 F1, 13 F2, 10 B/TS; 18 language, 22 free) and 15 `vacuous` (4 F1, 5 F2, 6 B/TS; all free, since language has none).

**The 40 `true`:** all right by my reading of the bodies. Two remarks, neither a wrong verdict:
- `ok_response_comes_from_the_model` (F2 GenerateResponse, Sonnet r3) is true as code, which only asks for some model call. Its name is not true of the body in the 15 out-of-rounds cases. The same applies to `ok_answer_is_written_by_the_model` (Sonnet r2).
- Some are true because the types leave no other possibility: `started >= 0`, `present(overview)`, `present(entities)`, and membership of a closed enum. They cannot be broken by a body that builds.

**The 15 `vacuous`:** all right by the rule, but of three kinds:
- **8 can never be asked of this body**, e.g. "if no lookup was made" on a node that always looks up.
- **6 are vacuous only because of the case generator**, and are true by reading. No scripted date is well formed, no overview is plain words, and no `amount` is text. They are two PublishDigest overview checks, two CreateCalendarEvent time checks, ReserveHotel `valid_booking_is_actually_sent`, and Respond `text_amount_is_put_in_as_it_is`.
- **1** (ReadFile `reads_the_granted_file_when_asked_for_it`) needs an input naming the file, which no case has. It would hold.

**Wider check, beyond the sample.** I ran the shipped reference components on fresh cases (new seed, richer text, well-formed dates, more model replies) and put every distinct non-false statement to them.
- **True:** 1,072 distinct statements (276 F1, 98 F2, 248 B, 450 TS). All were asked something and none broke.
- **Vacuous:** 132 distinct. 44 became askable (2 F1, 7 B, 35 TS) and none broke; 88 were still never asked.
- **ComposeDigest:** the only F node with a hidden `requires` (`len(in1.date) == 10`), which the brief does not mention. I re-ran its 35 true statements without that filter and all held.
- **Limits:** this is more cases, not proof. Some library writers returned an output on few of the new cases (4 each for CancelCalendarEvent and RemoveUserFromSlack, 9 for AddUserToChannel, 30 for SendRefund).

**Defects credited as caught**
- **F1: 55 of 87 silent defects are caught, and all are real violations.**
  - **StartRun, 51 defects.** I recomputed each date from `started` with Python's `datetime`. The reference is right in all 64 cases, and the mutants are wrong in all 3,267 silent views, so no date check fired on a correct date. Almost all of this rests on two free checks, both Opus: `date_and_start_are_the_same_moment` (49 defects, r2) and `date_and_start_time_agree` (47, r3).
  - **PublishDigest, 4 defects.** These are `render` or `plain` returning an empty string or "xyzzy". I looked at an example message for each statement and defect pair: each is blank or lacks the content the check asks for.
  - **By arm:** the language arm's only F1 catch is `len(date) > 0`, on one defect (`date_of` returning an empty string). The free arm catches that one too, so it accounts for all 55.
- **F2: 0 of 19 caught**, so there was nothing to check.

**Verdicts I think are wrong:** none under D3's rules. The qualification worth stating in the entry is that 4 of the 16 false verdicts, 2 of them among the 5 on the F nodes, rest only on cases the real service would not produce.

Scripts and outputs are in `/private/tmp/claude-501/s/210447649414/scratchpad/read/`: `p1.py` (breaking cases), `samp.py` and `sample.json` (sample), `fuzz.py` and `fuzz.*.txt` (wider check), `c2.py` and `c2.txt` (catches).
