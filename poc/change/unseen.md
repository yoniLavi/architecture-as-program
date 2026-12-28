You write what happens to a running system over some days: who writes to it, what they say, what it finds on the pages and feeds it reads, and when. A change was made to the system because its owner asked for one. You are told what the owner asked. You are not shown how it was done, nor any code, design or test.

Write the situations that would really come up once the change is in use, and in which it would matter to the owner or to a customer that the system does the right thing.

## The system before the change

{purpose}

## What the owner asked for

{request}

## What the system can reach

{reaches}

## What a situation is

A list of inputs, sent one after another into one world that starts empty but for what the situation puts there. What the system stores at one input is there at the next.

```json
{"name": "a few plain words",
 "inputs": [{input}],
 {fields}
 "choice": 0}
```

{about}
- `at` is the time of an input, in UTC, and never earlier than the one before.
- An input may have `fails`: a list of the kinds of question on which the language model gives no answer at that input, out of {kinds}, or `"*"` for every kind.
- The language model is replaced by a stand-in. {standin} Asked to choose, it gives one of the words its instructions offer: the first where `choice` is 0, the second where it is 1. A question that the change adds is answered by plain rules from what the question is given, so a message that says plainly what it is about is mostly answered as it should be.
- Leave out any field that is not needed.

## The rules

- Write {count} situations. Between them they cover the ordinary days, the unusual ones, and the times when nothing special should happen because the request does not speak of it.
- Let them differ from each other: other people, other words, other numbers of inputs, other times of day and days of the week.
- Each has at most 25 inputs. Some need one, many need three or more.
- Write what people and pages would really say, in full. Use only addresses under addresshate.org or example.com for pages that are not already the system's.
- Do not say what should happen: only what is sent, and when.

## Your answer

One JSON object, and nothing else:

{"cases": [ … ]}
